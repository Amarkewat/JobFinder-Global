# Configuration

Copy the root `.env.example` to `.env` only for overrides. Paths are relative to the repository root. The backend reads JOBFINDER_DB via Pydantic Settings and the shell scripts normalize JOBFINDER_API to an IPv4 loopback URL. Use the default ports for browser testing. Rebuild Next.js after changing the API origin for production builds.

Public page size and the publication switch live in the singleton SQLite settings row. Neither setting enables a scanner. Secrets, local paths and real company datasets do not belong here.
