# Documentation Update

- When documentation updates are discovered during during coding, defer updates to end of session.
- When updating documentation validate all locations are included and are consistent. 
- If a doc update requires significant rewriting, flag it and ask rather than rewriting independently.
- If documentation updates are deferred, update `.claude/plan.md` with task.

## Locations:
- `README.md` — setup, usage, env vars, feature descriptions
- `docs/REQUIREMENTS.md` — if scope or behavior changed
- `docs/ARCHITECTURE.md` — if architectural related details have changed
- `docs/DESIGN.md` — if design related details have changed
- `docs/specs/<feature>.md` — if feature behavior changed; create if new feature added
- `CLAUDE.md` — commands, gotchas, conventions, directory structure
- `.claude/plan.md` — append session note: what changed, what remains
