---
name: update-docs
description: Updates project documentation to reflect current code state. Use when asked to update docs, refresh documentation, sync docs, or at the end of a session. Triggered by phrases like "update the docs", "sync documentation", "refresh docs", or "/update-docs".
---

# Update Documentation

## Goal
Bring all project documentation in sync with the current state of the codebase.

## Step 1 — Assess What Changed
Run the following to understand scope:
```
git diff --name-only HEAD~1  # files changed in last commit
git status                   # uncommitted changes
git log --oneline -5         # recent commit history
```
If `$ARGUMENTS` is provided, treat it as a description of what changed and use it to focus the update. Otherwise infer from git output.

## Step 2 — Read Before Writing
Before editing any doc, read its current contents. Never overwrite — only update the sections affected by recent changes.

Read in this order:
1. `CLAUDE.md` — commands, gotchas, directory structure, conventions
2. `README.md` — setup, usage, features, env vars
3. `docs/DESIGN.md` — design related details
4. `docs/ARCHITECTURE.md` — architectural related details
5. `docs/REQUIREMENTS.md` — functional scope and behavior
6. `docs/specs/<feature>.md` — any spec matching changed files

## Step 3 — Update Each Doc

### CLAUDE.md
Update if any of the following changed:
- Build, test, lint, or deploy commands
- Directory structure or key file locations
- Project conventions or coding patterns
- Known gotchas or workarounds

### README.md
Update if any of the following changed:
- Setup or installation steps
- Environment variables or config options
- Usage instructions or examples
- Feature descriptions visible to users or contributors

### docs/
- `DESIGN.md` — update if design related details have changed
- `ARCHITECTURE.md` — update if architectural related details have changed
- `REQUIREMENTS.md` — update if feature scope or behavior changed
- `specs/<feature>.md` — update the relevant spec file; create one if a new significant feature was added and no spec exists

## Step 4 — Report
After completing updates, output a summary:
- Which files were updated and what changed
- Which files were reviewed but needed no changes
- Any gaps found (missing docs, undocumented features, stale sections) — list as recommendations, do not auto-fix without confirmation

## Rules
- Do not rewrite docs wholesale — make targeted updates to affected sections only
- If a section requires significant restructuring, flag it and ask before proceeding
- If git history is unavailable or if changes are not detectable, ask the user if full repository evaluation should be done to define updates
