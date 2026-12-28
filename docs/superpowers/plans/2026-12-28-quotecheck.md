# QuoteCheck Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an auto insurance underwriting assistant where AI agents investigate and check quotes, written rules decide, and humans handle anything risky.

**Architecture:** A FastAPI backend runs a fixed async workflow (intake, merge, investigate, critic, decide) and saves case state to SQLite after each stage. Pydantic AI agents do the reading and checking; pure Python rules make every decision. A Next.js frontend, carried over and adapted, submits quotes and handles reviews.

**Tech Stack:** Python 3.12, uv, Pydantic AI 2.x, pydantic-evals, Logfire, FastAPI, SQLAlchemy 2, pytest, ruff, ty. Bun, Next.js 16, React 19, Tailwind 4, ESLint. GitHub Actions, Docker.

**Spec:** `docs/superpowers/specs/2026-12-28-quotecheck-design.md`

## Global Constraints

- Never modify, push to or open anything on `AI-DAY-T23-AUTONOMOUS-QUOTE-AGENTS`.
- Python only through uv: `uv add`, `uv sync`, `uv run`. No pip. No Python tools outside the project environment.
- JavaScript only through Bun: `bun install`, `bun add`, `bun run`, `bunx`, `bun test`, `bun check`, `bun fmt`. ESLint for linting. If Bun fails on something, use the original tool for that part only and record why in the PR.
- 8 to 10 commits per phase, never more. Fixes found before a commit go into that commit.
- Use CodeGraph (`codegraph_explore`) first when looking up code in this repo.
- Automated tests and CI make no LLM calls: `pydantic_ai.models.ALLOW_MODEL_REQUESTS = False` in `conftest.py`.
- The LLM never sets an outcome. Only `decide()` or a human review does.
- All data is made up and labelled so. Secrets stay in `.env`.
- Frontend changes are checked with `playwright-cli`. Its output folder and screenshots are never committed.

## Review Focus

1. Evidence copied with curly quotes, line breaks or double spaces: should still match its source. (Commit 2.3)
2. Old or negated facts in a note ("no accidents", "one crash in 2015"): should not count as a recent accident. (Commits 3.4, 6.2)
3. Two underwriters review one case at once: the first wins, the second gets a 409. (Commit 4.6)
4. The daily LLM limit runs out mid-case: the case goes to a human with that reason and does not hang. (Commit 4.4)
5. A blank or zero field: `accidents_3y = 0` is an answer, `None` is missing. (Commit 2.4)

## How each phase runs

1. Create branch `phase-N-<name>` from an up-to-date `main`.
2. For each numbered commit: write the listed tests, run them and see them fail, implement the listed interface, run them and see them pass, run the checks, commit with the given message.
3. Push, open a PR using the template, wait for CI to pass.
4. **Stop for your review.** You approve, then the PR is merged with a merge commit so the phase's commits stay visible. Then tag `phase-N`.

**Checks:**
```bash
cd backend && uv run ruff check . && uv run ruff format --check . && uv run ty check && uv run pytest
cd frontend && bun run lint && bun check && bun fmt --check && bun test
```

Commits marked *(no test)* are configuration or documentation; the checks must still pass.

| Phase | Result | Commits |
|---|---|---|
| 1. Foundation | Repo, tooling and CI working | 8 |
| 2. Rules | Decisions work with no AI | 9 |
| 3. Agents | Each agent works alone | 9 |
| 4. Workflow and API | Full backend with pause and resume | 9 |
| 5. Observability and explainability | Traces and decision records | 8 |
| 6. Evals | Measured comparison | 9 |
| 7. Frontend | Usable web app | 10 |
| 8. Release | v1.0.0 | 8 |

## File map

```
backend/
  pyproject.toml, uv.lock
  src/quotecheck/
    config.py             settings from environment
    domain/models.py      all shared data types
    domain/merge.py       note against form
    domain/rules.py       scoring and decide()
    domain/changes.py     what would change the decision
    domain/evidence.py    quoted text really exists in its source
    guidelines/*.md       our written guidelines
    guidelines/index.py   search
    agents/model.py       model and limits
    agents/deps.py        data the tools can read
    agents/tools.py       three read-only tools
    agents/intake.py, investigator.py, critic.py, single.py
    pipeline.py           runs the stages
    store.py              database
    runner.py             background runs, restart recovery
    record.py             decision record
    telemetry.py          tracing setup
    api/app.py, auth.py, cases.py, evals.py
    evals/dataset.py, evaluators.py, runner.py, report.py, cases/{dev,heldout}.yaml
  tests/                  mirrors src
frontend/src/
  app/                    pages, plus app/api/ proxy and session routes
  components/             layout, ui, badges, case, review, evals
  lib/api.ts, types.ts
evals/results/            committed eval results
.github/                  workflows, PR template
```

---

## Phase 1: Foundation

Branch: `phase-1-foundation`. Commit 1.1 goes on `main` so the branch has a base.

- [ ] **1.1** `docs: add design and implementation plan` *(no test)*
  - `git init -b main`; add these two documents, a short `README.md`, `.gitignore` (`.env`, `.venv/`, `node_modules/`, `.next/`, `*.db`, `.codegraph/`, `.playwright-cli/`, `evals/cache/`) and `.gitattributes` (`* text=auto eol=lf`).
  - Create the repo: `gh repo create iamathulm/QuoteCheck --public --source . --push`.
- [ ] **1.2** `chore(backend): scaffold uv project`
  - `uv init --package --python 3.12 backend`, package name `quotecheck`. Dev group: `pytest`, `pytest-asyncio`, `ruff`, `ty`. Set `asyncio_mode = "auto"`.
  - Test: `import quotecheck` and `quotecheck.__version__ == "0.1.0"`.
- [ ] **1.3** `feat(backend): add settings`
  - `Settings(BaseSettings)`, prefix `QUOTECHECK_`: `model: str = "groq:openai/gpt-oss-120b"`, `database_url: str = "sqlite+aiosqlite:///quotecheck.db"`, `tokens: list[ApiToken] = []`, `stage_timeout_s: float = 60`. `ApiToken(name: str, role: Literal["broker", "underwriter"], token: SecretStr)`. Add `.env.example`.
  - Tests: defaults load with an empty environment; an invalid role raises `ValidationError`; `repr(settings)` does not contain the token text.
- [ ] **1.4** `feat(backend): add health endpoint`
  - `create_app(settings: Settings | None = None) -> FastAPI` in `api/app.py`.
  - Test: `GET /health` returns 200 and `{"status": "ok"}`.
- [ ] **1.5** `chore(frontend): scaffold Next.js with Bun`
  - `bunx create-next-app frontend` with TypeScript, Tailwind, ESLint, `src/`. Add `@types/bun`, `@happy-dom/global-registrator`, `@testing-library/react`.
  - Test: the home page renders a heading containing "QuoteCheck".
- [ ] **1.6** `ci: check backend and frontend on every pull request` *(no test)*
  - `.github/workflows/ci.yml`: jobs `backend` (`astral-sh/setup-uv`, `uv sync --locked`, checks) and `frontend` (`oven-sh/setup-bun` 1.4.5, `bun install --frozen-lockfile`, checks, `bun run build`).
- [ ] **1.7** `chore: add contribution workflow` *(no test)*
  - PR template (what, why, how tested, checklist), `CONTRIBUTING.md` (branches, Conventional Commits, checks), weekly Dependabot for uv, bun and actions, MIT `LICENSE`.
- [ ] **1.8** `docs: add project instructions for agents` *(no test)*
  - `CLAUDE.md` with the Global Constraints. Run `codegraph init`; confirm `git status` shows no index files.

**After the PR:** turn on branch protection for `main`: PR required, both CI jobs required.
**Done when:** CI is green and both apps start locally.

---

## Phase 2: Rules

Branch: `phase-2-rules`. No AI in this phase.

- [ ] **2.1** `feat(domain): add quote and evidence models`
  - In `domain/models.py`:
    - `FormField = Literal["driver_age", "years_licensed", "accidents_3y", "citations_3y", "annual_miles", "vehicle_use", "vehicle_value", "coverage"]`
    - `QuoteForm`: `applicant_ref: str` plus every `FormField`, each `| None`, with the spec's ranges
    - `Submission(form: QuoteForm, broker_note: str = "")`, note up to 4,000 characters
    - `Fact(field: FormField, value: int | str, quote: str)`
    - `EvidenceRef(source: Literal["note", "form", "guideline", "prior_quote"], ref: str, quote: str)`
    - `Finding(id: str, claim: str, severity: Literal["material", "minor"], evidence: list[EvidenceRef])`, at least one evidence item
    - `PriorQuote(submitted_on: date, form: QuoteForm)`
  - Tests: age 15 and 101 rejected, 16 and 100 accepted; a 4,001-character note rejected; a finding with no evidence rejected.
- [ ] **2.2** `feat(domain): add result models`
  - `Conflict(field, form_value, note_value, quote)`; `MergedQuote(form, conflicts, missing: list[FormField], filled_from_note: list[FormField])`
  - `Verdict(finding_id: str, verdict: Literal["supported", "not_supported", "unsure"], reason: str)`
  - `CheckedFinding(finding: Finding, verdict: Verdict, origin: Literal["investigator", "critic"])`
  - `RuleHit(rule_id: str, points: int, explanation: str)`; `Risk(points: int, tier: Literal["LOW", "MEDIUM", "HIGH"], hits: list[RuleHit])`
  - `Outcome = Literal["AUTO_APPROVE", "REQUEST_INFO", "REFER"]`; `Decision(outcome: Outcome, hits: list[RuleHit], risk: Risk | None)`
  - Test: `Decision` survives `model_dump_json` and `model_validate_json` unchanged.
- [ ] **2.3** `feat(domain): verify quoted evidence`
  - `domain/evidence.py`: `normalise(text: str) -> str` (whitespace, curly quotes, dashes, case); `find_invalid(refs: list[EvidenceRef], sources: Sources) -> list[EvidenceRef]`; `Sources(note: str, form: QuoteForm, guidelines: dict[str, str], prior_quotes: list[PriorQuote])`.
  - Refs: `note` for the note, a field name for the form, `GL-03` for guidelines, `prior:0` for prior quotes.
  - Tests:
    ```python
    assert normalise("“two\n  crashes”") == normalise('"two crashes"')
    assert find_invalid([ref("note", "note", "two  crashes")], sources(note="had two crashes")) == []
    assert len(find_invalid([ref("note", "note", "three crashes")], sources(note="had two crashes"))) == 1
    assert len(find_invalid([ref("guideline", "GL-99", "x")], sources())) == 1  # unknown source
    assert len(find_invalid([ref("note", "note", "  ")], sources(note="abc"))) == 1  # blank quote
    ```
- [ ] **2.4** `feat(domain): merge note facts with the form`
  - `merge(form: QuoteForm, facts: list[Fact]) -> MergedQuote`. Text compares case-insensitively. A fact with an invalid value for its field is treated as a conflict.
  - Tests: form 0 accidents and note 2 gives one conflict and keeps the form value; form `None` and note 12000 fills `annual_miles`; form `None` with no fact is missing; form `accidents_3y=0` is not missing; two different facts for one field give a conflict.
- [ ] **2.5** `feat(domain): score risk points`
  - `score(form: QuoteForm) -> Risk` in `domain/rules.py`. Blank fields score 0.
  - Parametrised tests at every boundary: ages 20/21/24/25/74/75 give 30/20/20/0/0/15; licensed 2/3/4/5 give 20/10/10/0; miles 20000/20001/35000/35001 give 0/10/10/20; one accident 25; two citations 20; business 15; totals 24/25/54/55 give LOW/MEDIUM/MEDIUM/HIGH.
- [ ] **2.6** `feat(domain): decide outcomes from rules`
  - `decide(quote: MergedQuote | None, findings: list[CheckedFinding], *, note_has_instructions: bool = False, failure: str | None = None) -> Decision`
  - Tests: one per rule, REF-1 to REF-8, INF-1 and APP-1, each asserting outcome and rule ID. Also: missing field with 3 accidents gives `REFER`; `not_supported` material finding alone gives `AUTO_APPROVE`; minor `unsure` finding gives `AUTO_APPROVE`; `quote=None` without a failure raises `ValueError`; vehicle value 80000 passes and 80001 refers.
- [ ] **2.7** `feat(domain): explain what would change a decision`
  - `Change(field: FormField, current: int | str, needed: int | str)`; `what_would_change(quote: MergedQuote, findings: list[CheckedFinding], *, note_has_instructions: bool = False) -> list[list[Change]]` in `domain/changes.py`.
  - Try single changes then pairs over accidents, citations, miles, vehicle use and vehicle value, using rule boundaries as candidates. Keep only the smallest change per field set. Return at most 3.
  - Tests: one accident and nothing else gives `accidents_3y 1 to 0`; every returned set really produces `AUTO_APPROVE` from `decide`; an already approved quote gives `[]`; a referral caused by a finding gives `[]`; age is never suggested.
- [ ] **2.8** `docs(guidelines): write underwriting guidelines`
  - `GL-01.md` to `GL-12.md`: young and senior drivers, experience, accidents, citations, mileage, business use, high-value vehicles, ride-share and delivery, modified vehicles, licence suspensions, changed answers between quotes, conflicting or missing information. Each has a title, the rule IDs it covers and a "made up for this project" line.
  - Test: every rule ID in `rules.py` except REF-5, REF-7, REF-8 and APP-1 appears in at least one guideline.
- [ ] **2.9** `feat(guidelines): add guideline search`
  - `GuidelineIndex.load() -> GuidelineIndex`; `.search(query: str, limit: int = 3) -> list[GuidelineHit]`; `.texts: dict[str, str]`; `GuidelineHit(id: str, title: str, excerpt: str)`. In-memory SQLite FTS5 with BM25 ranking.
  - Tests: "uber driver" and "food delivery" return the ride-share guideline first; `'" OR *'` does not raise; an unmatched query returns `[]`.

**Done when:** every row in the spec's rule tables has a passing test.

---

## Phase 3: Agents

Branch: `phase-3-agents`. Tests use `FunctionModel` and `TestModel`.

- [ ] **3.1** `feat(agents): configure model and limits`
  - `uv add "pydantic-ai-slim[groq]"`. `agents/model.py`: `INVESTIGATOR_LIMITS = UsageLimits(request_limit=8)`, `SINGLE_CALL_LIMITS = UsageLimits(request_limit=3)`, `PROMPT_VERSION: str`. Agents are built without a model; it is passed at run time from settings.
  - `conftest.py` blocks real model requests. Test: an agent run without an override raises.
- [ ] **3.2** `feat(agents): add read-only investigation tools`
  - `AgentDeps(submission: Submission, quote: MergedQuote | None, guidelines: GuidelineIndex, prior_quotes: list[PriorQuote])`, with `.sources() -> Sources`.
  - `search_guidelines(ctx, query: str) -> list[GuidelineHit]`, `get_prior_quotes(ctx) -> list[PriorQuote]`, `score_what_if(ctx, changes: dict[FormField, int | str]) -> Risk`.
  - Tests: each returns expected data; `score_what_if` with age 5 raises `ModelRetry`; `score_what_if` leaves `deps.quote` unchanged.
- [ ] **3.3** `feat(agents): mark broker notes as untrusted data`
  - `wrap_note(note: str) -> str` in `agents/prompts.py`: puts the note inside a tag with a random ID.
  - Tests: a note containing a closing tag cannot end the block early; two calls use different IDs.
- [ ] **3.4** `feat(agents): add intake agent`
  - `NoteExtraction(facts: list[Fact], contains_instructions: bool)`; `extract(note: str, model: Model) -> StageResult[NoteExtraction]`; `StageResult[T](output: T, input_tokens: int, output_tokens: int, requests: int, tool_calls: list[str])`.
  - Instructions say: only facts about the last 3 years count for accidents and citations; "no accidents" means 0; leave out anything unclear.
  - Tests: an invented quote triggers a retry, then succeeds when corrected; retries running out raises `UnexpectedModelBehavior`; the prompt contains the 3-year and negation instructions.
- [ ] **3.5** `feat(agents): add investigator agent`
  - `Investigation(findings: list[Finding], summary: str)`; `investigate(deps: AgentDeps, model: Model) -> StageResult[Investigation]`.
  - Tests: a scripted model that searches then answers records `tool_calls == ["search_guidelines"]`; invalid evidence triggers a retry; duplicate finding IDs trigger a retry; a ninth request raises `UsageLimitExceeded`.
- [ ] **3.6** `feat(agents): add critic agent`
  - `Critique(verdicts: list[Verdict], missed: list[Finding])`; `critique(deps: AgentDeps, investigation: Investigation, model: Model) -> StageResult[Critique]`.
  - Tests: a missing, extra or repeated verdict triggers a retry; invalid evidence in `missed` triggers a retry.
- [ ] **3.7** `feat(agents): combine findings and verdicts`
  - `combine(investigation: Investigation, critique: Critique) -> list[CheckedFinding]` in `agents/critic.py`. Missed findings get verdict `supported`, origin `critic` and IDs prefixed `C-`.
  - Tests: order is kept; a missed finding whose ID matches an investigator ID does not clash; a missed material finding makes `decide` return `REFER` with REF-6.
- [ ] **3.8** `feat(agents): add single-agent baseline`
  - `SingleOutput(extraction: NoteExtraction, investigation: Investigation)`; `run_single(deps: AgentDeps, model: Model) -> StageResult[SingleOutput]`. Same tools, evidence check and request limit as the investigator.
  - Tests: registers the same three tool names as the investigator; invalid evidence triggers a retry.
- [ ] **3.9** `feat(agents): add manual smoke command`
  - `uv run python -m quotecheck.agents.smoke` runs one made-up case through all three agents and prints results and request count.
  - Test: with a scripted model it exits 0 and prints the request count.

**Done when:** tests pass, and one live smoke run with your Groq key works. If it fails, prompts are fixed before the PR.

---

## Phase 4: Workflow and API

Branch: `phase-4-workflow-api`.

- [ ] **4.1** `feat(workflow): add case state`
  - `CaseStatus = Literal["RUNNING", "AWAITING_INFO", "AWAITING_REVIEW", "APPROVED", "DECLINED"]`
  - `CaseState`: `id: str`, `status`, `submission`, `created_by: str`, `created_at`, `updated_at`, `version: int`, `extraction: NoteExtraction | None`, `merged: MergedQuote | None`, `investigation: Investigation | None`, `checked: list[CheckedFinding] | None`, `decision: Decision | None`, `failure: str | None`, `usage: list[StageUsage]`, `reviews: list[Review]`, `info_needed: list[FormField]`, `trace_id: str | None`, `model: str`, `prompt_version: str`
  - `StageUsage(stage: str, input_tokens: int, output_tokens: int, requests: int, tool_calls: list[str], seconds: float)`; `Review(reviewer: str, action: Literal["approve", "decline", "request_info"], note: str, fields: list[FormField], at: datetime)`. `info_needed` is the missing fields, or the fields an underwriter asked about.
  - Test: a full state survives a JSON round trip.
- [ ] **4.2** `feat(workflow): store cases in SQLite`
  - `CaseStore(url: str)`: `init()`, `create(state)`, `get(id) -> CaseState | None`, `save(state) -> CaseState`, `list(status: CaseStatus | None = None, limit: int = 50) -> list[CaseState]`, `prior_quotes(applicant_ref: str, before: datetime) -> list[PriorQuote]`. `save` raises `StaleCase` when `version` is out of date.
  - Tests: saving a stale copy raises; `prior_quotes` leaves out the current case and other applicants; list is newest first.
- [ ] **4.3** `feat(workflow): run stages in order`
  - `run_case(state: CaseState, deps: PipelineDeps) -> CaseState` in `pipeline.py`; `PipelineDeps(model: Model, guidelines: GuidelineIndex, store: CaseStore, stage_timeout_s: float)`. Saves after every stage and skips stages already filled in.
  - Tests: a clean quote ends `APPROVED`; a conflict ends `AWAITING_REVIEW`; a missing field ends `AWAITING_INFO` with the investigator never called; an empty note skips intake; a state with extraction already saved does not call intake again.
- [ ] **4.4** `feat(workflow): send failures to a human`
  - Timeouts, usage limits, model HTTP errors and exhausted retries set `failure` and give `REFER` with REF-7. Short rate limits are retried up to 2 times when the wait is 30 seconds or less.
  - Tests: a hanging model with `stage_timeout_s=0.05` ends `AWAITING_REVIEW` with "timed out"; a 429 with a one-hour wait ends within a second with "rate limit" in `failure`; a 500 gives REF-7; the stored failure text never contains the API key.
- [ ] **4.5** `feat(workflow): run cases in the background and recover`
  - `CaseRunner(deps: PipelineDeps, max_concurrent: int = 2)`: `start(case_id)`, `recover()`, `shutdown()`.
  - Tests: a case left `RUNNING` with intake saved finishes after `recover()` without calling intake again; starting the same case twice runs it once.
- [ ] **4.6** `feat(workflow): resume after human input`
  - `supply_info(state, fields: dict[FormField, int | str]) -> CaseState` clears `merged` and everything after it. `apply_review(state, reviewer: str, action, note: str, fields: list[FormField] = []) -> CaseState`. Both raise `WrongStatus` when not allowed.
  - Tests: supplying miles continues to `APPROVED` with intake called once in total; approving an `APPROVED` case raises; a decline needs a non-empty note; `request_info` needs at least one field; two reviews from the same starting version make the second raise `StaleCase`.
- [ ] **4.7** `feat(api): require tokens and roles`
  - `current_user(...) -> User`, `require_role(role)`; `User(name: str, role: str)`. Compare with `secrets.compare_digest`.
  - Tests: no token 401; wrong token 401; broker on an underwriter route 403; no tokens configured means every request gets 401.
- [ ] **4.8** `feat(api): add case endpoints`
  - The five case endpoints in the spec. `WrongStatus` and `StaleCase` return 409, an unknown case 404.
  - Tests: submit returns 202 and an ID; polling reaches a final status; a broker reviewing gets 403; the reviewer's name comes from the token, not the body; age 5 returns 422.
- [ ] **4.9** `test(api): cover the full pause and resume flow`
  - One test through HTTP: submit with missing miles, supply them, conflict found, underwriter approves, final state shows the reviewer and all stages. A second builds a new app on the same database halfway and finishes.

**Done when:** a quote can be submitted, paused, resumed and approved using only the API.

---

## Phase 5: Observability and explainability

Branch: `phase-5-observability`.

- [ ] **5.1** `feat(telemetry): configure tracing`
  - `setup_telemetry(app: FastAPI | None, settings: Settings) -> None`: `logfire.configure(send_to_logfire="if-token-present", service_name="quotecheck")`, then instrument Pydantic AI and FastAPI.
  - Test: works with no Logfire token and sends nothing.
- [ ] **5.2** `feat(telemetry): trace each case and stage`
  - One `case` span with a `stage.<name>` child per stage. Attributes: case ID, model, prompt version, outcome, rule IDs. Store `trace_id` on the case.
  - Tests with an in-memory exporter: stage names in order; every span shares the stored trace ID; skipped stages have no span.
- [ ] **5.3** `feat(telemetry): mark failed stages`
  - Test: a timed-out stage's span has error status and the case span has `failure=true`.
- [ ] **5.4** `feat(telemetry): keep secrets out of traces`
  - Test: after a full HTTP run, no exported span contains the bearer token or API key.
- [ ] **5.5** `feat(record): build decision records`
  - `build_record(state: CaseState) -> DecisionRecord` in `record.py`: outcome, final status, rules with explanations, risk, conflicts, findings with evidence and verdicts, dropped findings listed separately, changes that would lead to approval, `no_changes_reason`, usage totals, model, prompt version, trace ID, reviews, `ai_summary`.
  - Tests: a dropped finding appears under `dropped` with the critic's reason; a referral from a finding sets `no_changes_reason`; a record for an unfinished case raises `WrongStatus`.
- [ ] **5.6** `feat(record): export records as Markdown`
  - `to_markdown(record: DecisionRecord) -> str`. The summary is headed "AI-written summary (not the reason for the decision)".
  - Tests: contains every rule ID that fired and that exact heading; Markdown and HTML inside a broker note are escaped.
- [ ] **5.7** `feat(api): serve decision records`
  - `GET /api/cases/{id}` includes `record` once decided; `GET /api/cases/{id}/record.md` returns Markdown.
  - Tests: running case has `record: null`; `record.md` for a running case returns 409.
- [ ] **5.8** `docs: explain traces and decision records` *(no test)*
  - `docs/observability.md`: Logfire setup, what a trace shows, the 30-day limit on the free plan, and a worked decision record.

**Done when:** one case can be followed from its record to its trace. Seeing it in Logfire needs your token.

---

## Phase 6: Evals

Branch: `phase-6-evals`.

- [ ] **6.1** `feat(evals): define eval cases`
  - `EvalCase(id: str, category: Category, submission: Submission, prior_quotes: list[PriorQuote], expected_facts: list[Fact], expected_outcome: Outcome, expected_rules: list[str], must_find: list[MustFind], expected_tools: list[str])`; `MustFind(source: str, contains: str)`; `load_cases(split: Literal["dev", "heldout"]) -> list[EvalCase]`.
  - Test: duplicate IDs raise.
- [ ] **6.2** `feat(evals): write development cases`
  - 10 cases, at least one per category, including "no accidents" and "one crash in 2015".
  - Test: 10 cases, all 7 categories present, and every `must_find` text really appears in its source.
- [ ] **6.3** `feat(evals): write held-out cases`
  - 30 cases in the spec's mix. Written before any prompt tuning.
  - Tests: counts match the spec (8/4/4/4/4/3/3); no note is shared with the dev set; cases with no expected findings match `decide(merge(form, expected_facts), [])`, so labels agree with the rules.
- [ ] **6.4** `feat(evals): score results`
  - `EvalOutput(state: CaseState)`. Evaluators: `decision_correct`, `false_approval`, `rules_correct`, `facts_correct`, `findings_recall`, `expected_tools_used`, `ended_in_failure`.
  - Tests: expected `REFER` and got `AUTO_APPROVE` counts as a false approval; expected `AUTO_APPROVE` and got `REFER` does not; a case with no expected findings is left out of recall.
- [ ] **6.5** `feat(evals): run both arms`
  - `run_arm(case: EvalCase, arm: Literal["workflow", "single"], model: Model) -> EvalOutput`. The single arm uses `merge` and `decide` with every finding marked supported.
  - Test: with the same scripted answers, both arms reach the same outcome.
- [ ] **6.6** `feat(evals): save and resume runs`
  - `uv run python -m quotecheck.evals run --split dev --arm both --repeat 1`. Cache key: arm, model, prompt version, case ID and repeat. On a daily limit, stop, say how many remain and exit 3. Results caused by rate limits are not cached.
  - Tests: a second run makes no model calls; changing the prompt version runs again; stopping after 2 of 5 cases then running again makes calls for only 3.
- [ ] **6.7** `feat(evals): report results with uncertainty`
  - `wilson(successes: int, total: int) -> tuple[float, float]`; `write_report(...)` writes JSON and Markdown to `evals/results/`: per-arm metrics, per-category table, cases where the arms differ, tokens, estimated cost, latency, model, prompt version, date, and the made-up-data limitation.
  - Tests: `wilson(0, 30)` is about `(0.0, 0.114)`; `wilson(0, 0)` returns `(0.0, 1.0)`; an incomplete run is labelled "INCOMPLETE".
- [ ] **6.8** `perf(agents): tune prompts on development cases`
  - Run dev cases live, adjust prompts, raise `PROMPT_VERSION`. The PR records before and after. Held-out cases are not opened or run here.
- [ ] **6.9** `docs(evals): publish held-out results`
  - Run held-out once per arm after prompts are final. Commit the results whatever they show. Add `GET /api/evals/latest` and `docs/evals.md` on method and limits.
  - Tests: the endpoint returns the committed report, or 404 when none exists.

**Needs from you:** a Groq key in `.env`, and a choice of free (about 4 days for the held-out run) or paid (estimated $1 or less).
**Done when:** the held-out report is complete and committed.

---

## Phase 7: Frontend

Branch: `phase-7-frontend`. **Gate:** teammates have agreed to reuse of their frontend in this public, MIT-licensed repo. If not, the same pages are built fresh and commit 7.1 becomes a new design.

Copy from the read-only clone only. After 7.1, each commit is checked with `playwright-cli`, including console and network errors.

- [ ] **7.1** `feat(frontend): carry over theme and base components`
  - Copy `globals.css`, `lib/utils.ts`, and `ui/{badge,button,card,input,label,select,separator,skeleton,table,tabs,tooltip}.tsx`. Credit the original authors in `README.md` and the commit body.
  - Test: `Button` renders and responds to a click.
- [ ] **7.2** `feat(frontend): carry over landing page`
  - Copy `page.tsx` and `page.module.css`. New text: title "QuoteCheck"; subtitle "AI agents investigate each quote and check each other's evidence. Written rules decide. People handle the rest."; strip shows Intake, Investigator, Critic, Rules; links go to New quote, Cases, Review and Evals; footer credits the original team.
  - Test: the page contains none of "CatBoost", "LangGraph", "Team 23", "conversion".
- [ ] **7.3** `feat(frontend): add sign-in and API proxy`
  - `/login`; `POST` and `DELETE /api/session` set and clear an httpOnly, SameSite=Strict cookie; `/api/backend/[...path]` forwards with the token to `BACKEND_URL`.
  - Tests: no cookie gives 401 without calling the backend; the token never appears in a response body; `..` in the path is rejected.
- [ ] **7.4** `feat(frontend): add app shell and typed API client`
  - Copy and adapt the sidebar, header and shell. `lib/types.ts` matches the API; `lib/api.ts` has `submitCase`, `listCases`, `getCase`, `supplyInfo`, `reviewCase`, `getEvals`.
  - Tests: a 409 becomes "Someone else already updated this case"; the Review link is hidden from brokers.
- [ ] **7.5** `feat(frontend): submit quotes`
  - `/new-quote` with all spec fields, a note box with a character count and "Load example" buttons. Blank stays blank and is not sent as 0.
  - Test: leaving miles empty sends `null`; entering 0 accidents sends `0`.
- [ ] **7.6** `feat(frontend): show live case progress`
  - `/cases/[id]` with a stage timeline adapted from the pipeline viewer. Polls each second and stops at a paused or final status.
  - Tests: polling stops at `AWAITING_REVIEW`; a failed stage shows its reason.
- [ ] **7.7** `feat(frontend): show the decision record`
  - Rules with points, findings with quoted evidence, critic verdicts, dropped findings, "What would change this", Markdown download, labelled AI summary.
  - Tests: HTML inside a note shows as text; `no_changes_reason` shows when there are no changes.
- [ ] **7.8** `feat(frontend): list cases and supply missing information`
  - `/cases` with a status filter and empty state; a form for only the `info_needed` fields when `AWAITING_INFO`.
  - Test: only `info_needed` fields are shown, whether they were missing or asked for by an underwriter.
- [ ] **7.9** `feat(frontend): review referred cases`
  - `/review`, adapted from the escalation queue: approve, decline or request info on chosen fields.
  - Tests: decline is disabled without a note; request info is disabled with no field chosen; a 409 refreshes the case and shows the message.
- [ ] **7.10** `feat(frontend): show eval results`
  - `/evals`: false approvals first, both arms side by side with intervals, case count and the made-up-data note.
  - Test: an incomplete report shows an "Incomplete" label.

**Done when:** submit, pause, supply information, review and approve all work in a browser with no console errors.

---

## Phase 8: Release

Branch: `phase-8-release`.

- [ ] **8.1** `feat(deploy): add backend container` *(no test)*
  - uv-based image, non-root user, health check, database on a volume. Verify: container reports healthy.
- [ ] **8.2** `feat(deploy): add frontend container and compose file` *(no test)*
  - Bun-based build. Verify: `docker compose up` serves the app and a case survives `docker compose restart`.
- [ ] **8.3** `feat(demo): add demo data and offline mode`
  - `uv run python -m quotecheck.demo` loads 6 made-up cases. `QUOTECHECK_MODEL=demo` uses scripted answers, so anyone can try it without a key; the interface shows a "Demo mode" banner.
  - Tests: demo mode makes no network calls; the loaded cases cover all final and paused statuses except `RUNNING`.
- [ ] **8.4** `test(e2e): cover main flows in a browser`
  - Playwright tests against compose in demo mode: auto-approval, missing information then approval, referral then decline. Add a CI job.
- [ ] **8.5** `fix(api): limit abuse and tighten headers`
  - 64 KB body limit, 10 submissions a minute per token, CORS off by default, standard security headers on the frontend.
  - Tests: oversized body 413; the eleventh submission 429.
- [ ] **8.6** `fix: address final review`
  - Run a full code review and security review of the repo. Fix confirmed problems, each with a test.
- [ ] **8.7** `docs: write the README` *(no test)*
  - What it is, screenshots, architecture diagram, real eval results, quick start with demo mode, limits, credits, and the statement that rules and data are made up. Add `docs/architecture.md`.
- [ ] **8.8** `chore: release v1.0.0` *(no test)*
  - `CHANGELOG.md` and version numbers. After merge: tag `v1.0.0` and create a GitHub release.

**Done when:** a fresh clone runs in demo mode by following only the README.

---

## Needed from you

| When | What |
|---|---|
| Before phase 1 | Sign-off on design and plan; OK to create the public GitHub repo |
| Phase 3 | Groq API key in `backend/.env` |
| Phase 5 | Logfire token (optional) |
| Phase 6 | Free or paid Groq plan |
| Before phase 7 | Teammates' OK to reuse their frontend |
| Every phase | Review and approve the PR |
