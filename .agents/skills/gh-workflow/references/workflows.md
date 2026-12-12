# GitHub Workflows Reference

Conventions: `.agents/rules/git-conventions.md`.

## Table of Contents

1. [Repo Settings](#repo-settings)
2. [Feature Development](#feature-development)
3. [Experiment Workflow](#experiment-workflow)
4. [Meeting Minutes](#meeting-minutes)
5. [Code Review](#code-review)
6. [Conflict Resolution](#conflict-resolution)
7. [Parallel Work with Worktrees](#parallel-work-with-worktrees)
8. [Release](#release)
9. [Hotfix](#hotfix)
10. [Daily Operations](#daily-operations)
11. [Maintenance](#maintenance)

---

## Repo Settings

Maintainer-only. `Closes #N` only auto-closes issues when the PR merges into the
**default branch**, so the default branch must be `main`:

```bash
gh repo view --json defaultBranchRef -q .defaultBranchRef.name
gh repo edit --default-branch main
```

Squash-only merges with auto-deleted branches:

```bash
gh api repos/{owner}/{repo} -X PATCH \
  -F allow_squash_merge=true \
  -F allow_merge_commit=false \
  -F allow_rebase_merge=false \
  -F delete_branch_on_merge=true \
  -f squash_merge_commit_title=PR_TITLE \
  -f squash_merge_commit_message=PR_BODY
```

### Label bootstrap

Idempotent (`--force` updates existing labels). Run once per repo and again after
changing the scope list:

```bash
while IFS='|' read -r name color desc; do
  gh label create "$name" --color "$color" --description "$desc" --force
done <<'EOF'
type:feat|a2eeef|New feature
type:fix|d73a4a|Bug fix
type:docs|0075ca|Documentation
type:style|fef2c0|Formatting, no logic change
type:refactor|d4c5f9|Code restructuring, no behavior change
type:test|bfd4f2|Tests
type:chore|ededed|Tooling, config, maintenance
type:ci|bfdadc|CI pipelines
type:perf|f9d0c4|Performance
type:revert|e99695|Revert a previous change
type:experiment|5319e7|Exploratory work, outcome is a decision
priority:critical|b60205|Blocks others, fix immediately
priority:high|d93f0b|Next up
priority:medium|fbca04|Normal
priority:low|0e8a16|Nice to have
scope:agent|c5def5|Module: agent
scope:api|c5def5|Module: api
scope:web|c5def5|Module: web
scope:llm|c5def5|Module: llm
scope:retrieval|c5def5|Module: retrieval
scope:db|c5def5|Module: db
scope:infra|c5def5|Module: infra
scope:deploy|c5def5|Module: deploy
scope:progress|c5def5|Meeting minutes and progress reports
scope:claude|c5def5|Claude Code config
status:in-progress|1d76db|Being worked on
status:blocked|b60205|Waiting on something else
status:needs-repro|e4e669|Cannot reproduce yet
EOF
```

---

## Feature Development

Works for `feat`, `fix`, `refactor`, `chore`, etc.

### Step 1: Create Issue

```bash
gh issue create \
  --title "[Feat] Agent tool registry" \
  --body "## Motivation
Agents need a single place to discover the tools they may call.

## Proposed Approach
- Registry with name, description and input schema per tool
- Agents receive the tool list at start-up

## Acceptance Criteria
- [ ] Tools can be registered and listed
- [ ] Unknown tool names raise a clear error" \
  --label "type:feat,priority:medium,scope:agent"

gh issue create \
  --title "[Bug] Login redirects to blank page" \
  --body "## Environment
- Local dev, Chrome

## Steps to Reproduce
1. Open the app logged out
2. Log in

## Expected vs Actual
Expected: dashboard. Actual: blank page." \
  --label "type:fix,priority:high,scope:web"
```

### Step 2: Create Branch

```bash
git switch main && git pull origin main
git switch -c feat/12-agent-tool-registry
```

### Step 3: Develop and Commit

```bash
git add <source files>
git commit -m "feat(agent): add tool registry" -m "Refs #12"

git add <test files>
git commit -m "test(agent): cover unknown tool lookup" -m "Refs #12"

git add <wiring>
git commit -m "feat(agent): pass registered tools to agents" -m "Closes #12"

git fetch origin && git rebase origin/main
```

### Step 4: Quality Gates, Push, PR

Run the gates listed in `AGENTS.md` for every component touched, then:

```bash
git push -u origin feat/12-agent-tool-registry

gh pr create \
  --base main \
  --title "feat(agent)[#12]: add tool registry" \
  --body "## What
Central registry for agent tools.

## Why
Agents need a single place to discover callable tools (see #12).

## Changes
- Tool registry with schema validation
- Agents receive registered tools at start-up

## Testing
- [x] Unit tests for registration and lookup
- [x] Manual run of a sample agent

Closes #12" \
  --label "type:feat,scope:agent" \
  --assignee @me \
  --reviewer <teammate>
```

### Step 5: Merge

After approval by another team member:

```bash
gh pr merge --squash --delete-branch
git switch main && git pull
git branch -d feat/12-agent-tool-registry
```

---

## Experiment Workflow

For exploratory work whose outcome is a decision rather than shipped code.

```bash
gh issue create \
  --title "[Experiment] Compare embedding models for document search" \
  --body "## Hypothesis
A multilingual embedding model improves recall on German documents.

## Protocol
- Fixed query set, same chunking and top-k
- Metrics: recall@10, latency

## Success Criteria
Recall@10 +5 pts at comparable latency." \
  --label "type:experiment,priority:medium,scope:retrieval"

git switch main && git pull
git switch -c experiment/20-embedding-comparison
git commit -m "experiment(retrieval): add embedding comparison script" -m "Refs #20"
git commit -m "experiment(retrieval): add comparison results" -m "Closes #20"
git push -u origin HEAD

gh pr create --base main \
  --title "experiment(retrieval)[#20]: embedding model comparison" \
  --body "## Results
| Model | Recall@10 | Latency |
|-------|-----------|---------|
| A | ... | ... |
| B | ... | ... |

**Conclusion**: ...

Closes #20" \
  --label "type:experiment,scope:retrieval"
```
---

## Code Review

```bash
gh pr list --search "review-requested:@me"
gh pr view 12
gh pr diff 12
gh pr checkout 12      # then run the quality gates

gh pr review 12 --approve --body "Tested locally, looks good"
gh pr review 12 --request-changes --body "1. ...
2. ..."
gh pr review 12 --comment --body "Suggestion: ..."
```

Checklist:

- PR does one thing and matches its issue's acceptance criteria
- Tests cover at least the happy path; quality gates pass
- No secrets, hardcoded URLs or machine-specific paths
- No large files (datasets, dumps, model weights)
- Docs or README updated when behavior or setup changes

---

## Conflict Resolution

```bash
git fetch origin
git rebase origin/main
# fix conflicts → git add <files> → git rebase --continue
git push --force-with-lease
```

`--force-with-lease` fails if someone else pushed to the branch in the meantime.

---

## Parallel Work with Worktrees

Use a worktree when the current branch has uncommitted work and you need another
branch at the same time: reviewing a PR locally, an urgent fix, a long-running
experiment, or parallel sessions on independent issues. For one issue
at a time, `git switch` is enough.

### Directory convention

Worktrees live in a sibling directory outside the repo, one per task:

```text
~/Projects/
├── gym-telegram-bot/        # main working tree
└── wt-gym-telegram-bot/
    ├── review-4/               # PR review: review-<pr#>
    └── fix-5/                  # issue work: <type>-<issue#>
```

### Review a PR

```bash
git fetch origin
BRANCH=$(gh pr view 4 --json headRefName -q .headRefName)
git worktree add ../wt-gym-telegram-bot/review-4 "$BRANCH"
# if the branch does not exist locally:
# git worktree add -b "$BRANCH" ../wt-gym-telegram-bot/review-4 "origin/$BRANCH"

cd ../wt-gym-telegram-bot/review-4
# install dependencies and copy .env here, run the quality gates
gh pr review 4 --approve --body "Tested locally, looks good"
```

### Start new work next to unfinished work

```bash
git fetch origin
git worktree add -b fix/5-login-redirect ../wt-gym-telegram-bot/fix-5 origin/main
cd ../wt-gym-telegram-bot
# commit, push and open the PR as in Feature Development
```

### Clean up

After the review is submitted or the PR is merged:

```bash
cd ~/Projects/gym-telegram-bot
git worktree list
git worktree remove ../wt-gym-telegram-bot/fix-5     # refuses if there are uncommitted changes
git branch -d fix/5-login-redirect             # only for merged work branches
git worktree prune                             # drop entries of manually deleted dirs
```

Notes:

- A branch can be checked out in only one worktree at a time (`main` included)
- Untracked files are not shared: `.venv`, `node_modules` and `.env` are set up per worktree
- Commits, branches and stashes are shared across all worktrees

---

## Release

```bash
git switch main && git pull

gh api repos/{owner}/{repo}/milestones \
  --jq '.[] | select(.title=="v0.1") | "Open: \(.open_issues), Closed: \(.closed_issues)"'

git tag -a v0.1.0 -m "Release v0.1.0"
git push origin v0.1.0
gh release create v0.1.0 --title "v0.1.0" --generate-notes

MILESTONE_NUM=$(gh api repos/{owner}/{repo}/milestones \
  --jq '.[] | select(.title=="v0.1") | .number')
gh api repos/{owner}/{repo}/milestones/$MILESTONE_NUM -X PATCH -f state=closed
```

SemVer: PATCH = bug fix; MINOR = backward-compatible feature; MAJOR = breaking
API/config/schema change. Releases carry no labels.

---

## Hotfix

```bash
git switch main && git pull
git switch -c fix/30-env-var-typo
git commit -m "fix(infra): correct database url variable name" -m "Closes #30"
git push -u origin HEAD

gh pr create --base main \
  --title "fix(infra)[#30]: correct database url variable name" \
  --body "Fixes the misspelled env variable that broke start-up.

Closes #30" \
  --label "type:fix,scope:infra" \
  --reviewer <teammate>

gh pr merge --squash --delete-branch
```

Hotfixes still need one approval.

---

## Daily Operations

```bash
gh issue list --assignee @me --state open
gh pr list --search "review-requested:@me"
gh pr status
gh run list --limit 5

gh issue list --state open --label "priority:critical"
gh issue list --state open --label "priority:high"

gh api repos/{owner}/{repo}/milestones \
  --jq '.[] | select(.state=="open") | "\(.title): \(.closed_issues)/\(.closed_issues + .open_issues) done"'

gh search issues "login" --repo LopushanD/gym-telegram-bot
```

---

## Maintenance

### Labels

```bash
gh label list --limit 100
gh label create "scope:<name>" --color c5def5 --description "Module: <name>"
```

When adding a scope, update the label, the label bootstrap list above, and the
scope lists in `.agents/rules/git-conventions.md` and `SKILL.md`.

### Stale branches

```bash
git branch -r --merged origin/main | grep -v main | sed 's/origin\///'
```

Review the list before deleting with `git push origin --delete <branch>`.
