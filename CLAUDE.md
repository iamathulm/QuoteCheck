# QuoteCheck

Design: `docs/superpowers/specs/2026-12-28-quotecheck-design.md`
Plan: `docs/superpowers/plans/2026-12-28-quotecheck.md`

## Rules

- Never modify, push to or open anything on `AI-DAY-T23-AUTONOMOUS-QUOTE-AGENTS`.
- Python only through uv: `uv add`, `uv sync`, `uv run`. No pip. No Python tools outside the project environment.
- JavaScript only through Bun: `bun install`, `bun add`, `bun run`, `bunx`, `bun test`, `bun check`, `bun fmt`. ESLint for linting. If Bun fails on something, use the original tool for that part only and record why in the PR.
- 8 phases, 8 to 10 commits each, never more. Fixes found before a commit go into that commit.
- One branch and pull request per phase. Stop for review before merging.
- Use CodeGraph (`codegraph_explore`) first when looking up code in this repo.
- Use the Superpowers skills for brainstorming, planning and executing.
- Automated tests and CI make no LLM calls.
- The LLM never sets an outcome. Only written rules or a human review do.
- All data is made up and labelled so. Secrets stay in `.env`.
- Frontend changes are checked in a browser with `playwright-cli`. Its output folder and screenshots are never committed.

## Commands

```bash
cd backend && uv run ruff check . && uv run ruff format --check . && uv run ty check && uv run pytest
cd frontend && bun run lint && bun check && bun fmt --check && bun test
```
