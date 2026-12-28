# Contributing

## Branches and pull requests

- `main` is protected. All work goes through a pull request, and CI must pass.
- One branch per phase of the [plan](docs/superpowers/plans/2026-12-28-quotecheck.md): `phase-N-<name>`.
- Pull requests are merged with a merge commit, so individual commits stay visible.

## Commits

[Conventional Commits](https://www.conventionalcommits.org): `type(scope): summary`, for example `feat(domain): score risk points`.

## Tooling

Python uses [uv](https://docs.astral.sh/uv/) only. JavaScript uses [Bun](https://bun.com) only.

## Checks

Backend, from `backend/`:

```bash
uv run ruff check . && uv run ruff format --check . && uv run ty check && uv run pytest
```

Frontend, from `frontend/`:

```bash
bun run lint && bun check && bun fmt --check && bun test
```

## Tests

Write the test first. Tests and CI never call a real LLM.
