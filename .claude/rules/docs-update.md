# Documentation Update

- When documentation updates are discovered during coding, defer updates to end of session.
- When updating documentation validate all locations are included and are consistent. 
- If a doc update requires significant rewriting, flag it and ask rather than rewriting independently.
- If documentation updates are deferred, create or update `.claude/plan.md` with task .

## Locations and when to update:
- `README.md` - when setup, usage, env vars, feature descriptions or other changes that effect user implementation
- `docs/REQUIREMENTS.md` - when functional requirements, status, or priority changes
- `docs/DESIGN.md` - when design related details have changes
- `docs/ARCHITECTURE.md` - when implemented architecture changes
- `.claude/CLAUDE.md` - when the project's technical landscape changes, or when Claude makes mistakes due to outdated context. 
- `.claude/plan.md` - when task status or session notes change (when exists)
