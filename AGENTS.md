# AGENTS.md

Guidance for code agents in this repository.

## Project

This Python Telegram bot manages gym keys in the WoSchi student dorm. It tracks
key holders, mailbox locations, pending handovers, and responsibility history in
SQLite. The Docker runtime uses Python 3.12 and python-telegram-bot 21.x.

## Repository layout

- `src/`: Telegram handlers, key services, SQLite access, models, and messages.
- `tests/`: unittest tests, including async handlers and temporary SQLite databases.
- `assets/`: user tutorials and admin command documentation served by the bot.
- `main.py`: bot entry point.
- `Dockerfile` and `docker-compose.yml`: container build and runtime configuration.
- `.github/workflows/`: container build and publication to GitHub Container Registry.
- `.agents/rules/git-conventions.md`: Git conventions, read as directed below.
- `.agents/skills/gh-workflow/`: GitHub workflow skill and command reference.

## Workflow

- Before any Git or GitHub work, read and follow `.agents/rules/git-conventions.md`.
  Use the `gh-workflow` skill for the procedure.
- Start new implementation work with an issue and a branch from current `main`,
  unless the user or issue specifies an existing branch or another base. Reviews and
  investigations do not require a new issue or branch.
- Never commit directly to `main`. Honor requests to leave work uncommitted.
- Obtain approval before squash merging a PR.

## Engineering

- Make the smallest coherent change. Preserve unrelated behavior and avoid
  speculative abstractions, broad rewrites, and new dependencies without a reason.
- Keep Telegram interaction in handlers, key operations in services, and SQL in
  `src/database.py`. Follow the existing structure of the touched code.
- Preserve consistency between key responsibility, mailbox state, and history.
  Database changes to those values must succeed or roll back together.
- Preserve handover authorization, confirmation, cancellation, and timeout checks.
  Test stale or repeated callbacks when changing a handover flow.
- Preserve existing data when changing database initialization or migrations.
  Cover migration behavior with a temporary database.
- Add meaningful behavioral tests for changed logic and regression tests for fixes.
  Mock Telegram/network interactions; use temporary databases for SQL behavior.
- Update relevant `assets/` documentation when commands or user flows change.
- Keep bot credentials and the live database out of tests and review worktrees.

## Setup and verification

The following commands use PowerShell. Use Python 3.12 to match the Docker image.
For a new local environment:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install "python-telegram-bot>=21.0,<22.0"
```

Run relevant tests during development, then the full suite before submitting
code changes:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On other platforms, use the equivalent virtual-environment Python executable.
No lint or formatter command is currently configured in the repository. Do not
invent a required gate or install a new tool solely for a generic checklist.
For documentation-only changes, check referenced paths, examples, and
`git diff --check`. Report which checks ran, their results, and any checks blocked
by the environment. Do not claim unrun checks passed.

Running `main.py` starts the bot and requires runtime environment variables,
including `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CONTACT_NAME`. It is not a test command.

## Writing

- Code, comments, commits, issues, PRs, and docs are in English.
- Do not add AI signatures, attribution trailers, or session metadata.
