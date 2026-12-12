# Git conventions

These rules apply to all git and GitHub work in this repository. Procedures are in
the `gh-workflow` skill.

## Identity (highest priority)

- Never include AI signatures: no `Co-Authored-By: Claude`, no `Claude-Session:`
  trailers, no "Generated with Claude Code", no "Sent via Claude"
- No AI-related metadata or disclaimers in issues, PRs, commits, code comments or docs
- Write as a human developer: concise, professional, English

## Branches

- Format: `<type>/<issue-number>-<short-description>`
- Type: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `ci`, `perf`, `revert`, `experiment`
- Description: lowercase, words joined by `-`, 2–4 words
- Always branch from latest `main`: `git switch main && git pull` first
- Examples: `feat/12-agent-tool-registry`, `fix/15-login-redirect`, `docs/3-kickoff-minutes`

## Commits

- Format: `<type>(<scope>): <imperative subject>`
- Scope: `agent`, `api`, `web`, `llm`, `retrieval`, `db`, `infra`, `deploy`,
  `progress`, `claude` (a sub-scope like `web/admin` or `agent/tools` is allowed;
  scope may be omitted for repo-wide changes such as the README)
- Subject: imperative ("add", not "added"), lowercase start, no period, ≤72 chars
- Body (optional): explain why, not what
- Footer: `Refs #N` on intermediate commits, `Closes #N` on the final commit before the PR

## When to commit

- One commit = one atomic change describable in a single sentence
- Do commit when a logical unit is complete: a function, a config addition, a test, a focused fix
- Do not commit half-finished code, mixed unrelated changes, or debug residue
  (`print`, `breakpoint()`, `console.log`)
- Do not bundle: "fix bug + rename variables + update README" is three commits
- Prefer finer granularity on feature branches; squash merge cleans up `main`

## Issues

- Title: `[Type] description`, Type capitalized — `[Feat] ...`, `[Bug] ...`, `[Chore] ...`
- Required labels: `type:` × 1 + `priority:` × 1
- Recommended labels: `scope:` × 1–2
- `status:` labels are dynamic (`status:in-progress`, `status:blocked`, `status:needs-repro`)

## Pull Requests

- Title: `<type>(<scope>)[#<issue-number>]: <subject>`; omit `[#N]` when there is no issue
- Body must include `Closes #N`
- Base branch is `main`
- Required labels: `type:` × 1; recommended `scope:` × 1–2; never `priority:`
- Use a draft PR for work in progress
- At least one other team member reviews and approves before merge; do not
  merge your own PR without approval

## Merging

- Squash merge only: `gh pr merge --squash --delete-branch`
- Afterwards: `git switch main && git pull && git branch -d <branch>`

## Quality gates before push

- Run the lint, format and test commands of every component you touched
- Report failures honestly
- No hardcoded secrets, credentials or machine-specific paths