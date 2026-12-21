# Running JobFinder Global on macOS

Open the project root in VS Code, or start it from Terminal.

```bash
cd /Users/amar/Downloads/JobFinder
./start.sh
```

Open [JobFinder Global](http://localhost:3000/), [local admin](http://localhost:3000/admin) or the [API documentation](http://127.0.0.1:8000/docs). The services run in the background. To shut down both services, run `./stop.sh` from the same directory.

The backend owns one private scan worker. Starting services resumes saved running schedules after cooldown. Stopping services shuts down that worker. Use [Admin → Automation](http://localhost:3000/admin/automation) to pause or stop scanning while keeping the website available. Check `/health` for `scheduler_running` and `private_scanning`. The general automation flag is independent.

## VS Code

- **F5** with **JobFinder Global** selected starts both services and opens Chrome.
- **Cmd+Shift+B** starts both services without opening a browser.
- **Terminal → Run Task** includes **JobFinder: Open website**, **JobFinder: Check website**, **JobFinder: Restart** and **JobFinder: Stop**.

Closing a browser tab or ending the debugger leaves the services running. Use the Stop task or `./stop.sh` to release the ports.

## Environment and data

Use Node.js 22 or newer, npm and Python 3.12. The launcher uses the project virtual environment and the Next.js installation inside `frontend/`. It installs missing dependencies, runs Alembic migrations and checks the API, proxy and rendered homepage before reporting readiness.

The defaults work without an environment file. To override them, copy `.env.example` to `.env` at the project root and restart both services. `JOBFINDER_DB` defaults to `data/jobfinder.sqlite3`. Relative paths start at the project root. `JOBFINDER_API` defaults to `http://127.0.0.1:8000` and supplies the port for both Uvicorn and Next.js rewrites. Browser requests use the same origin as the website.

A fresh database has a settings row and no listings. Only eligible, published jobs appear in search. The launcher leaves existing records in place.

## Troubleshooting

The first inspection found an empty Next.js page route table. A layout and empty directories alone do not register pages. The root layout also imported a missing stylesheet. Check `frontend/src/app/page.tsx`, `layout.tsx` and `globals.css` together if this recurs. A successful API health response alone cannot confirm that Next.js rendered the homepage.

If a port is occupied outside the launcher, inspect it with `lsof -nP -iTCP:3000 -iTCP:8000 -sTCP:LISTEN`. For a manually started JobFinder process, use Ctrl+C in its original terminal before starting via the launcher. The launcher only stops the services it started. Logs are in `logs/frontend.log` and `logs/backend.log`.

Run the read-only route and proxy checks while the site is running.

```bash
.venv/bin/python scripts/check_site.py
```

Run backend tests, frontend lint, TypeScript checks and the production build with `./scripts/test.sh`.
