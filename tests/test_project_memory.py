"""The handover helpers must keep private data and other writers' edits local."""
import sqlite3
from contextlib import closing

import pytest

from scripts import project_memory as memory


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    monkeypatch.setattr(memory, "ROOT", root)
    monkeypatch.setattr(memory, "git", lambda *args: "123456abcdef" if args[0] == "rev-parse" else "other")
    monkeypatch.setattr(memory, "inspect_db", lambda: "123456abcdef")
    for key, (name, _) in memory.FIELDS.items():
        path = root / name
        path.parent.mkdir(exist_ok=True)
        with path.open("a") as dest:
            dest.write(f"<!-- ai:{key} -->\nApproved public summary.\n")
    with (root / "HANDOVER.md").open("a") as dest:
        dest.write(f"Internal notes\n{memory.BEGIN}\n{memory.END}\nOperator only\n")
    return root


def test_summary_uses_only_marked_text_and_reviewed_paths(workspace):
    changed = {"README.md": ["modified"], "unreviewed.md": ["untracked"]}
    body = memory.context({"README.md"}, changed)
    assert "README.md" in body and "1 changed paths withheld" in body
    assert all(value not in body for value in ("unreviewed.md", "Internal notes", "Operator only"))


def test_preserves_manual_sections_and_converges(workspace):
    handover = workspace / "HANDOVER.md"
    export = workspace / "AI_CONTEXT.md"
    paths = {handover.name, export.name}
    export.write_text(memory.EXPORT + "\n")
    memory.refresh(paths, {}, True)
    assert "Internal notes" in handover.read_text() and handover.read_text().endswith("Operator only\n")
    before = (handover.read_bytes(), export.read_bytes())
    memory.refresh(paths, {name: ["modified"] for name in paths}, True)
    assert before == (handover.read_bytes(), export.read_bytes())


def test_fail_closed_on_unsafe_or_ambiguous_summary(workspace):
    for content in ("name@example.invalid", "https://example.invalid", "/local/file", "token",
                    "one\n<!-- ai:task -->\ntwo"):
        (workspace / "HANDOVER.md").write_text("<!-- ai:task -->\n" + content + "\n")
        with pytest.raises(SystemExit, match="unsafe"):
            memory.approved_line("task")


def test_does_not_overwrite_manual_edits_or_broken_markers(workspace):
    export = workspace / "AI_CONTEXT.md"
    handover = workspace / "HANDOVER.md"
    export.write_text("Manual file")
    with pytest.raises(SystemExit, match="hand-written"):
        memory.refresh(set(), {}, False)
    with pytest.raises(SystemExit, match="changed while generating"):
        memory.replace(export.name, "Previous content", "Generated")
    assert export.read_text() == "Manual file"
    export.write_text(memory.EXPORT + "\n")
    handover.write_text(handover.read_text().replace(memory.END, ""))
    with pytest.raises(SystemExit, match="markers"):
        memory.refresh(set(), {}, True)
    assert export.read_text() == memory.EXPORT + "\n"


def test_rejects_sensitive_paths_and_links(workspace):
    manifest = workspace / memory.MANIFEST
    (workspace / "normal.md").symlink_to(workspace / "TASKS.md")
    for name in ("normal.md", ".env.local", "foo.db", "service_account.json", "../TASKS.md"):
        if name != "normal.md" and ".." not in name:
            (workspace / name).touch()
        manifest.write_text(name + "\n")
        with pytest.raises(SystemExit, match="sensitive path"):
            memory.approved_paths()


def test_read_only_database_never_initializes_missing_file(workspace, monkeypatch):
    path = workspace / "isolated.sqlite3"
    monkeypatch.setenv("JOBFINDER_DB", str(path))
    with pytest.raises(SystemExit, match="unavailable"):
        memory.database()
    assert not path.exists()
    with closing(sqlite3.connect(path)) as db:
        db.execute("CREATE TABLE sample(id INTEGER)")
    with closing(memory.database()) as db:
        assert db.execute("SELECT count(*) FROM sample").fetchone()[0] == 0
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            db.execute("INSERT INTO sample VALUES(1)")
