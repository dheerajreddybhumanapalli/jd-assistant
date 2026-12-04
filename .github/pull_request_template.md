## What changed

-

## Why

Closes #

## How to verify

```bash
# exact commands a reviewer runs
```

## Checklist

- [ ] Tests written first and failing before implementation
- [ ] `uv run pytest` green
- [ ] `uv run ruff check .` green
- [ ] `npm run build` green (if frontend touched)
- [ ] No secrets or `.env` files committed