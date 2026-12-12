---
name: gh-workflow
description: >
  GitHub workflow for gym-telegram-bot with gh CLI and git. Trigger when
  the user wants to: implement a feature or fix, break work into increments, create/manage
  issues, branches, PRs, labels, milestones or releases, review code, check CI, push,
  merge or tag. Triggers: "implement feature", "break into increments", "create issues",
  "open a PR", "file an issue", "gh", "pull request", "PR", "merge", "release", "branch".
---

# GitHub workflow

Incremental development on GitHub (`LopushanD/gym-telegram-bot`) with `gh`.
The always-on rules live in `.agents/rules/git-conventions.md`; this skill adds the
procedure. Step-by-step command sequences are in `references/workflows.md`.

## Prerequisites

```bash
gh auth status
git config user.name && git config user.email
```

## Quick Reference

| Task | Convention |
|------|------------|
| Start new work | Issue → branch → develop → PR → review → squash merge |
| Issue title | `[Type] description` (Type capitalized) |
| Branch | `<type>/<issue#>-<short-description>` |
| Commit | `<type>(<scope>): <imperative subject>` |
| PR title | `<type>(<scope>)[#N]: <subject>` (omit `[#N]` if no issue) |
| PR body | must contain `Closes #N` |
| Review | at least one other team member approves |
| Merge | `gh pr merge --squash --delete-branch` |

**Identity:** no AI signatures anywhere — no `Co-Authored-By: Claude`, no
"Generated with Claude Code", no session links. All git/GitHub text is in English.

## Types

`feat`, `fix`, `docs`, `style`, `refactor`, `test`, `chore`, `ci`, `perf`, `revert`, `experiment`

## Scopes

| Scope | Covers |
|-------|--------|
| `db` | data models, migrations |
| `infra` | Docker, Makefile, env files, CI |
| `deploy` | deployment scripts and server config |
| `agents` | `.agents/` skills, rules, settings, `AGENTS.md` |

## Workflow

### 1. Plan increments

Break a request into increments that are small (1–4 h), single-responsibility,
testable and independently mergeable; usually 3–7 for a medium feature. Order them
by dependency.

### 2. Create one issue per increment

```bash
gh issue create \
  --title "[Feat] Agent tool registry" \
  --body "## Motivation
...

## Proposed Approach
...

## Acceptance Criteria
- [ ] ..." \
  --label "type:feat,priority:medium,scope:agents"
```

Labels: `type:` × 1 and `priority:` × 1 are required; `scope:` × 1–2 recommended.
`status:` labels are added/removed as state changes. `gh` fails on unknown labels —
check `gh label list` and keep the label set in sync with the scope table above.

### 3. Branch from latest main

```bash
git switch main && git pull origin main
git switch -c feat/12-agent-tool-registry
```

### 4. Implement and commit atomically

One commit = one change describable in one `<type>(<scope>): <subject>` line.
Do not mix unrelated changes; no debug residue. Footer `Refs #N` on intermediate
commits, `Closes #N` on the final one.

```bash
git commit -m "feat(agents): update agent skill" -m "Refs #12"
```

### 5. Push and open the PR

```bash
git fetch origin && git rebase origin/main
git push -u origin HEAD

gh pr create \
  --base main \
  --title "feat(agents)[#12]: update agent skill" \
  --body "## What
...

## Why
...

## Changes
- ...

## Testing
- [ ] ...

Closes #12" \
  --label "type:feat,scope:agents" \
  --assignee @me \
  --reviewer <teammate>
```

PR labels: `type:` × 1 (match the issue) plus `scope:` × 1–2. Never put `priority:`
on a PR. Use `--draft` for work in progress.

### 7. Merge and clean up

Only after at least one other team member has approved:

```bash
gh pr merge --squash --delete-branch
git switch main && git pull && git branch -d feat/12-agent-tool-registry
```

## Decision Guide

| User wants to... | See `references/workflows.md` § |
|---|---|
| Set up labels / repo settings | Repo Settings |
| Build a feature / fix a bug | Feature Development |
| Explore an idea | Experiment Workflow |
| Review a PR | Code Review |
| Resolve conflicts | Conflict Resolution |
| Work on two branches at once | Parallel Work with Worktrees |
| Ship a version | Release |
| Urgent fix | Hotfix |
| Check project status | Daily Operations |
