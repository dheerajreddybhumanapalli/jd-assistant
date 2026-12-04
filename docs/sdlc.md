# SDLC

Every feature follows the same loop. No exceptions, no direct pushes to `main`.

1. **Issue** — `gh issue create` with goal + acceptance criteria. The issue number names the branch.
2. **Branch** — `feat/<issue>-slug` off an up-to-date `main`.
3. **TDD slices** — red test, green implementation, commit. One commit per slice.
4. **PR** — `gh pr create` with body linking `Closes #<issue>` and listing verification commands.
5. **Review** — human reads the diff in the browser (`gh pr view --web`) and the CI run.
6. **Merge** — squash merge, delete branch, pull `main`.

Quality gates that must be green before review is requested: `uv run pytest`,
`uv run ruff check .`, `uv run ruff format --check .`, `npm run build`.