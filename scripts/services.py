"""Start and stop this checkout's local JobFinder services on macOS."""
import fcntl
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "logs"
WEB = "http://localhost:3000"
HTTP = build_opener(ProxyHandler({}))


def identity(pid, name):
    # A stale PID may now belong to another program. Check the session leader,
    # process start time and checkout before sending any signal.
    try:
        if pid <= 1 or os.getsid(pid) != pid:
            return None
        cwd = ROOT if name == "backend" else ROOT / "frontend"
        command = subprocess.check_output(["ps", "-ww", "-p", str(pid), "-o", "command="], text=True)
        expected = " -m uvicorn backend.app.main:app " if name == "backend" else "node_modules/next/dist/bin/next dev "
        if expected not in command:
            return None
        started = subprocess.check_output(["ps", "-p", str(pid), "-o", "lstart="], text=True).strip()
        files = subprocess.check_output(
            ["lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn"], text=True
        ).splitlines()
        if started and f"n{cwd}" in files:
            return {"pid": pid, "started": started}
    except (ProcessLookupError, PermissionError, subprocess.CalledProcessError):
        pass
    return None


def managed(name):
    state = LOGS / f"{name}.json"
    if state.exists():
        record = json.loads(state.read_text())
        if record and record == identity(record["pid"], name):
            return record["pid"]
    return None


def stop(name):
    pid = managed(name)
    if not pid:
        return
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    for _ in range(100):
        time.sleep(0.1)
        if not managed(name):
            (LOGS / f"{name}.json").write_text("{}")
            print(f"Stopped {name} (PID {pid}).")
            return
    raise SystemExit(f"{name} is still stopping. Check logs/{name}.log.")


def launch(name):
    env = os.environ.copy()
    if name == "frontend":
        for key in ("USAJOBS_API_KEY", "USAJOBS_USER_AGENT"):
            env.pop(key, None)
    with (LOGS / f"{name}.log").open("ab") as log:
        proc = subprocess.Popen([ROOT / "scripts" / f"{name}.sh"], cwd=ROOT, start_new_session=True,
                                env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
    # The frontend script changes into frontend/ before replacing itself with Next.
    for _ in range(30):
        record = identity(proc.pid, name)
        if record:
            break
        if proc.poll() is not None:
            raise SystemExit(f"{name} exited. See logs/{name}.log.")
        time.sleep(0.1)
    else:
        proc.terminate()
        raise SystemExit(f"Could not start {name}. See logs/{name}.log.")
    (LOGS / f"{name}.json").write_text(json.dumps(record))
    print(f"Started {name} (PID {proc.pid}).", flush=True)


def ready(name, url, check):
    deadline = time.monotonic() + 60
    error = "process exited"
    while time.monotonic() < deadline and managed(name):
        try:
            with HTTP.open(url, timeout=5) as response:
                if response.status == 200 and response.geturl() == url and check(response.read()):
                    return
                error = "unexpected response"
        except HTTPError as exc:
            error = str(exc)
            if exc.code == 404:
                break
        except (URLError, OSError, ValueError) as exc:
            error = str(exc)
        time.sleep(0.4)
    raise SystemExit(f"{url} failed ({error}). See logs/{name}.log.")


def healthy(body):
    data = json.loads(body)
    return isinstance(data, dict) and data.get("status") == "ok" and data.get("database") == "connected" and data.get("scheduler_running") is True


def homepage(body):
    return b"JobFinder Global" in body and b'role="search"' in body and b'role="alert"' not in body


def start():
    api = os.environ["JOBFINDER_API"]
    for name, port in [("backend", os.environ["JOBFINDER_PORT"]), ("frontend", "3000")]:
        if not managed(name) and subprocess.run(
            ["lsof", "-nP", "-iTCP:" + str(port), "-sTCP:LISTEN"], stdout=subprocess.DEVNULL
        ).returncode == 0:
            raise SystemExit(f"Port {port} is occupied outside this launcher. Left it untouched. "
                             f"Inspect with lsof -nP -iTCP:{port} -sTCP:LISTEN")

    started = []
    try:
        if not managed("backend"):
            subprocess.run([ROOT / "scripts/init-db.sh"], cwd=ROOT, check=True)
            launch("backend")
            started.append("backend")
        ready("backend", api + "/health", healthy)
        if not managed("frontend"):
            launch("frontend")
            started.append("frontend")
        ready("frontend", WEB + "/api/health", healthy)
        ready("frontend", WEB + "/", homepage)
    except BaseException:
        for name in reversed(started):
            stop(name)
        raise
    print(f"JobFinder Global is ready at {WEB}/\nAPI docs at {api}/docs\nPrivate scheduler at {WEB}/admin/automation")


if __name__ == "__main__":
    LOGS.mkdir(exist_ok=True)
    with (LOGS / "services.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if sys.argv[1:] == ["start"]:
            start()
        elif sys.argv[1:] == ["stop"]:
            stop("frontend")
            stop("backend")
        else:
            raise SystemExit("Use ./start.sh or ./stop.sh")
