# Switching AI tools without losing work

Open the same local JobFinder directory. Stop the previous editor's writing and confirm no checks are still modifying build outputs. Do not copy the database into a chat, move the checkout or reconstruct a phase from a Git clone. Untracked files matter. No agent automatically inherits an approval just because it can read a roadmap.

## Before the first edit

1. Read [AGENTS.md](../AGENTS.md), [PROJECT_MASTER.md](../PROJECT_MASTER.md), [PROJECT_STATUS.md](../PROJECT_STATUS.md), [HANDOVER.md](../HANDOVER.md), [TASKS.md](../TASKS.md) and [KNOWN_ISSUES.md](../KNOWN_ISSUES.md), in that order.
2. Inspect Git locally. Check status, recent commits, the working and staged diffs and relevant untracked files. Keep private contents inside the checkout.

```bash
cd "$HOME/Downloads/JobFinder"
git status -sb -uall
git log -5 --oneline
git diff --stat
git diff --cached --stat
git diff
git diff --cached
git ls-files --others --exclude-standard
```

3. Compare the actual implementation and tests with the last checkpoint. Inspect the migration scripts, local head and drift. On this existing workstation use the following checks before any launcher.

```bash
./scripts/project-status.sh
./scripts/check-project.sh
./scripts/migrate.sh check
```

4. For a missing or mismatched database, stop and follow [database recovery](DATABASE.md). A fresh setup cannot recover local records. Back up before an authorized upgrade. Do not downgrade live data.
5. Find the first incomplete item that has explicit approval. If interrupted, reconcile changed files after the last checkpoint with that task before resuming. Confirm one writer. If no approved work remains, report the proposed next step and wait. Never re-run imports, publication or external checks as part of orientation.

## Start and verify when needed

Use the existing installation. The launcher can install missing dependencies and apply pending migrations. Reuse running services and never kill an unrelated listener.

```bash
./start.sh
.venv/bin/python scripts/check_site.py
```

Check the [homepage](http://localhost:3000/), [admin](http://localhost:3000/admin), [company directory](http://localhost:3000/companies), [website queue](http://localhost:3000/admin/website-review), [health](http://127.0.0.1:8000/health) and [API explorer](http://127.0.0.1:8000/docs). Run `./stop.sh` only when intentionally shutting down this launcher's services. See [VS Code and startup](STARTUP.md).

```bash
./scripts/test.sh
.venv/bin/python tests/browser_smoke.py
```

Alternatively, `./scripts/check-project.sh --full` runs the memory checks, migration drift, Python tests, lint, TypeScript, production build, isolated Chrome workflow and live loopback HTTP checks sequentially. It needs running local services for the last step. It does not run external probes, a search benchmark or the separate live visual sweep. Use [development](DEVELOPMENT.md) for prerequisites. Keep one build at a time.

## Save after each significant step

Update these files while working, including before a usage limit. Do the same for a failed or interrupted check.

| File | Record |
|---|---|
| PROJECT_STATUS.md | Date, actual implemented scope, schema revision, activation state and any evidence gaps. |
| HANDOVER.md | Current task and authorization, last completed step, unfinished edits, running commands, what to check first and where to stop. Keep the marked snapshot region. |
| TASKS.md | Completed item, outstanding work, blockers, exact first approved action or a proposal awaiting approval. |
| PROGRESS.md | Incremental sequence, changed paths, observations, commands and results. Distinguish prior and new work. |
| CHANGELOG.md | User-visible changes, compatibility, migrations or an explicit no-change record. |
| KNOWN_ISSUES.md | New, remaining and resolved limitations, risks and review needs. |

Update [the test report](TEST_REPORT.md) with exact results and skipped checks. Record relevant choices in [decisions](DECISIONS.md). Update affected guides, inventory, source evidence, migration notes and roadmap. Never overwrite historical results with guessed success. Keep local contact data and private evidence out of Markdown.

Review the one plain-text line immediately after each `<!-- ai:… -->` marker. Keep it short, factual and safe to share. Use no URLs, usernames, contact details, source payloads, record contents, identifiers from private data, credentials or local absolute paths. The helper rejects several sensitive patterns and requires one line per field. Human review is still necessary.

Review new filenames locally. The [checkpoint path list](CHECKPOINT_FILES.txt) is one exact repository-relative ordinary file per line. Add only reviewed shareable source, test, configuration and documentation paths. Remove stale entries after a rename or deletion. Unlisted changes are counted but their names are withheld. A deletion needs separate manual review. Avoid broad staging and keep private material outside this list.

```bash
./scripts/update-handover.sh
./scripts/check-project.sh
```

The first command refreshes the bounded Git and migration snapshot in HANDOVER.md plus [AI_CONTEXT.md](../AI_CONTEXT.md). It preserves manual prose outside the markers. `./scripts/export-ai-context.sh` refreshes only the portable summary, without reading SQLite. It exports the marked lines, reviewed changed paths, Git counts, short revision and startup instructions. Neither script guesses test results or sends data. A Git snapshot reflects the point of capture. Subsequent edits, staging or a commit can make it stale. Review the output and rerun after intervening changes. Stop the writer before switching tools.

## Antigravity, Gemini, Claude Code and VS Code

Antigravity App 2.42.0 on this Mac advertises workspace rules and project skills. Its bundled guidance deprecates the older workflow files in favor of skills. See Google's [rules](https://antigravity.google/docs/rules/), [skills](https://antigravity.google/docs/skills/) and [legacy workflow guide](https://antigravity.google/docs/ide/workflows/). This checkout uses [one always-on rule](../.agents/rules/jobfinder.md) and seven `.agents/skills/<name>/SKILL.md` definitions. No global settings were changed.

Open the root folder in Antigravity and start a new conversation. Type `/` and choose the relevant skill. If discovery differs, open the linked instructions directly and use the universal prompt. The commands describe workflows for the editor. They are not shell programs.

| Skill | Use |
|---|---|
| [`/jf-context`](../.agents/skills/jf-context/SKILL.md) | Read the project and report state without edits. |
| [`/jf-resume`](../.agents/skills/jf-resume/SKILL.md) | Locate the first approved incomplete task. |
| [`/jf-memory`](../.agents/skills/jf-memory/SKILL.md) | Record an incremental checkpoint. |
| [`/jf-test`](../.agents/skills/jf-test/SKILL.md) | Run the appropriate local checks. |
| [`/jf-finish`](../.agents/skills/jf-finish/SKILL.md) | Compare results against the approved scope. |
| [`/jf-handover`](../.agents/skills/jf-handover/SKILL.md) | Prepare and inspect the next handover. |
| [`/jf-checkpoint`](../.agents/skills/jf-checkpoint/SKILL.md) | Prepare a Git dry run. |

Gemini and Claude Code have [GEMINI.md](../GEMINI.md) and [CLAUDE.md](../CLAUDE.md) entry points. In Codex, VS Code or any other editor, open the whole directory, follow AGENTS.md and HANDOVER.md and use the prompt below. Opening files in an editor does not guarantee that its AI reads them.

## Prepare a Git checkpoint

Review the diff and every untracked file in the manifest locally. Check for changes after review. Include the dependent Phase 2 and 3 modules, both migrations, UI, scripts, tests, updated instructions and documentation together. A documentation-only commit from the original Phase 1 base cannot reproduce the current product. Keep credentials, private source material, logs, runtime data, SQLite files, backups, dependencies, build outputs and overrides excluded.

```bash
git ls-files -ci --exclude-standard
git diff --check
git diff --cached --check
./scripts/check-project.sh --checkpoint
```

The checkpoint command rejects unreviewed paths, pre-staged work, linked files and several credential patterns. It uses a temporary Git index to dry-run literal paths, including the Next.js brackets. It does not stage, commit or push. Review the paths and contents manually. Keep the working directory intact until a durable commit exists. After the founder specifically requests a local commit and the dry run still passes, the reviewing operator can stage exactly the list with `git --literal-pathspecs add --pathspec-from-file=docs/CHECKPOINT_FILES.txt` and inspect `git diff --cached --stat`, `git diff --cached --check` and `git diff --cached` before committing. A remote push or destructive action needs separate approval.

## Universal continuation prompt

> Open this existing JobFinder Global checkout. Read AGENTS.md, PROJECT_MASTER.md, PROJECT_STATUS.md, HANDOVER.md, TASKS.md and KNOWN_ISSUES.md in order. Inspect Git status, recent commits, staged, unstaged and untracked work, actual code, tests and migration state. Confirm one writer. Preserve all local work. Report the latest verified state and resume only the first incomplete task I explicitly approved. If none is approved, state the next proposal and wait. Update the six checkpoint documents after every significant step, record actual checks and refresh the reviewed handover. Do not initiate external collection, automated release, cloud work, payments, billing, destructive Git operations or a push without separate approval.
