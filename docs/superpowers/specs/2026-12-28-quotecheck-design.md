# QuoteCheck design

Status: approved.

## Intent

QuoteCheck is an underwriting assistant for auto insurance quotes. A broker submits a form and a free-text note. AI agents read the note, investigate the quote and check each other's claims. Written rules make the decision. Uncertain or risky cases stop and wait for a human underwriter.

It is a solo rebuild, from scratch, of a team hackathon project (Autonomous Quote Agents). Its purpose is a portfolio project for AI engineer roles, so the parts that matter most are agents, tools, evals, observability and explainability, with results that hold up to questioning.

## Goals

- Every AI claim cites evidence that code can verify.
- The LLM can never approve a quote. Only rules or a named human can.
- Failures are visible and send the case to a human. No silent fallback.
- A published comparison of the workflow against a single agent, whichever wins.
- A reviewer can clone it, run it and understand it quickly.

## Non-goals

- No ML models, conversion prediction or pricing.
- No real customer data. Everything is made up and labelled as such.
- No automatic declines. Only a human can decline.
- No multi-tenant accounts, billing or email.

## Anti-goals

- Claiming accuracy that was not measured, or tuning prompts on the test cases.
- Agents added for show. Each one must have a job that the evals can measure.

## Constraints

- The existing `AI-DAY-T23-AUTONOMOUS-QUOTE-AGENTS` repo is never modified. Files are copied from a separate read-only clone.
- New repo: `iamathulm/QuoteCheck`.
- Python: uv only. No pip, and no Python tools run outside the project environment.
- JavaScript: Bun (`bun install`, `bun run`, `bunx`, `bun test`, `bun check`, `bun fmt`). ESLint for linting. Next.js remains the framework.
- 8 phases, 8 to 10 commits each, one pull request per phase.
- CodeGraph for code lookup. Superpowers for the process.
- Frontend changes are checked in a real browser with `playwright-cli`.

## Approaches considered

| Approach | Trade-off |
|---|---|
| **Fixed workflow, agents where judgement is needed** (picked) | Predictable, testable and cheap to trace. Less free-form than a full agent team. |
| Supervisor agent picks who runs next | Looks more autonomous, but costs more calls and is harder to test and explain. |
| One agent with all tools | Smallest build. Kept as the baseline the workflow is measured against. |

**Orchestration:** plain async Python, not `pydantic-graph`. The order is fixed with one early exit, so a graph library adds little. The `pydantic-graph` page I read describes no saved-state feature, and we need saved state for pause and resume. Case state is saved to the database after every stage.

## How a quote moves through

```
Broker form + note
   |
1. Intake (LLM)          facts from the note, each with an exact quote
   |
2. Merge (code)          compare note to form: conflicts, missing fields
   |-- required field missing, nothing else wrong --> AWAITING_INFO --(broker replies)--> back to 2
   |
3. Investigator (agent)  picks tools, returns findings with evidence
   |
4. Critic (agent)        supported / not supported / unsure, plus anything missed
   |
5. Decide (rules)        AUTO_APPROVE --> APPROVED
                         REFER -------> AWAITING_REVIEW --(underwriter)--> APPROVED / DECLINED / AWAITING_INFO
```

Any stage that fails or times out ends in `REFER` with the reason shown.

### Inputs

| Field | Type |
|---|---|
| `applicant_ref` | text, required |
| `driver_age` | 16 to 100 |
| `years_licensed` | 0 to 84 |
| `accidents_3y`, `citations_3y` | 0 to 20 |
| `annual_miles` | 0 to 200,000 |
| `vehicle_use` | `personal`, `commute`, `business` |
| `vehicle_value` | whole US dollars, above 0 |
| `coverage` | `basic`, `balanced`, `enhanced` |
| `broker_note` | up to 4,000 characters, may be empty |

All fields except `applicant_ref` and `broker_note` may be blank on submission. Blank fields can be filled from the note; any still blank are "missing".

### Agents

**Intake.** One LLM call. Returns facts as `field`, `value`, `quote`, and says whether the note contains instructions aimed at the system. Skipped when the note is empty.

**Investigator.** Chooses among three read-only tools:
- `search_guidelines(query)`: full-text search over our written guidelines.
- `get_prior_quotes()`: earlier submissions for this applicant, which can reveal changed answers.
- `score_what_if(changes)`: runs the rules on a changed form.

Returns findings and a short summary. Each finding is `material` or `minor` and needs at least one piece of evidence. Limit: 8 model requests.

**Critic.** One LLM call. Sees the note, form, findings and cited evidence. Returns a verdict per finding and any material fact the investigator missed.

**Evidence check (code).** Every quoted passage must appear in its named source after normalising whitespace and quote marks. If not, the agent is told and must retry. When retries run out, the stage fails and the case is referred.

### Rules

Risk points:

| Rule | Condition | Points |
|---|---|---|
| AGE-1 | under 21 / 21 to 24 / 75 and over | 30 / 20 / 15 |
| EXP-1 | licensed under 3 years / 3 to 4 years | 20 / 10 |
| ACC-1 | each accident in 3 years | 25 |
| CIT-1 | each citation in 3 years | 10 |
| MIL-1 | over 20,000 miles / over 35,000 miles | 10 / 20 |
| USE-1 | business use | 15 |

Tiers: LOW 0 to 24, MEDIUM 25 to 54, HIGH 55 and over.

Routing:

| Rule | Sends to a human when |
|---|---|
| REF-1 | 3 or more accidents |
| REF-2 | vehicle value over $80,000 |
| REF-3 | tier is MEDIUM or HIGH |
| REF-4 | note and form disagree |
| REF-5 | critic is unsure about a material finding |
| REF-6 | a material finding is supported, or the critic found a missed one |
| REF-7 | a stage failed or timed out |
| REF-8 | the note contains instructions aimed at the system |
| REF-9 | an underwriter has asked for information, so the answer goes back to a person |

- INF-1: a required field is missing. Applies only when no REF rule fires.
- APP-1: no REF or INF rule fires. The quote is auto-approved.

These numbers are invented for the project and are not real underwriting guidance. The README will say so.

**Known risk:** a finding the critic marks "not supported" is dropped, so a wrong critic could let a bad quote through. That is why false approvals are the headline eval metric. Dropped findings stay in the record.

## Explainability

Each case has a decision record: rules that fired, points, each finding with its evidence and critic verdict, conflicts, model and prompt versions, who approved it and when.

It also answers "what would change this?" by re-running the rules with one or two changed fields and listing up to three changes that lead to auto-approval. Age and years licensed are never suggested. If findings or conflicts caused the referral, it says so instead.

The LLM summary is labelled as AI-written and is never presented as the reason for the decision.

## Observability

OpenTelemetry through Logfire: one trace per case, a span per stage, tool call and model request, with tokens, time and errors. The case stores its trace ID. The app runs normally without a Logfire token.

## Evals

- 10 development cases for tuning prompts, and 30 held-out cases that prompts are never tuned on.
- Held-out mix: 8 clean low risk, 4 clean higher risk, 4 conflicts, 4 missing information, 4 hidden facts, 3 changed prior quotes, 3 prompt injections.
- Two arms with the same tools, evidence check and rules: the workflow, and one agent doing intake and investigation with no critic.
- Metrics: false approvals (headline), correct decisions, expected findings found, expected tools used, tokens, cost, latency. Rates carry 95% intervals, because 30 cases is a small sample.
- We write both the cases and the rules, so results show behaviour on made-up data only. The report says this.

**Model limits.** Default model is `groq:openai/gpt-oss-120b`, set by an environment variable. [Groq's published free tier](https://console.groq.com/docs/rate-limits) is 100 requests and 200,000 tokens a day. A full comparison needs roughly 300 requests, so about 4 days free, or an estimated $1 or less on the paid plan at [listed prices](https://console.groq.com/docs/models). The runner saves each result and resumes where it stopped, so both work.

**CI** uses scripted fake models and makes no network calls. Live evals run by hand.

## Storage, API and access

SQLite through SQLAlchemy. Pausing is a saved status, so it survives restarts. On startup, unfinished cases continue from their last saved stage.

| Endpoint | Who | Purpose |
|---|---|---|
| `POST /api/cases` | broker, underwriter | submit, returns 202 |
| `GET /api/cases`, `GET /api/cases/{id}` | both | list, detail with decision record |
| `POST /api/cases/{id}/info` | both | supply missing fields and continue |
| `POST /api/cases/{id}/review` | underwriter | approve, decline or request info |
| `GET /api/evals/latest` | both | latest eval report |
| `GET /health` | anyone | health check |

Access uses bearer tokens from the environment, each tied to a name and role. The web app keeps the token in an httpOnly cookie. The browser polls once a second while a case runs.

## Frontend

Carried over from the old project: landing page, styles, app shell, basic UI components, risk and decision badges, and the review queue and pipeline viewer as starting points.

Changed: all wording about CatBoost, LangGraph, four agents, conversion and Team 23. Removed: mock data, SHAP/LIME/Anchors, regional and analytics pages, unused animation components.

Pages: `/`, `/login`, `/new-quote`, `/cases`, `/cases/[id]`, `/review`, `/evals`.

**Permission gate:** the old frontend was mostly written by teammates and I found no licence file. Their OK is needed before those files go into the new repo. The README credits them.

## Safety

- Notes are untrusted. They are passed as marked data, and no agent has a tool that writes, approves or sends anything.
- A successful injection could still hide a finding. REF-8, the critic and the injection eval cases exist for that.
- Secrets live in `.env`, which is never committed.

## Left to the builder

Prompt wording, internal helper names, visual detail within the carried-over style, guideline prose beyond the rules above.

## Calls made here, open to change

1. MEDIUM tier goes to a human; only LOW is auto-approved.
2. SQLite, not Postgres or Supabase.
3. Polling, not live streaming.
4. CI does not call the LLM. This replaces the earlier idea of a small live eval on every change, because of the 100-a-day limit.
5. Docker setup is included; public hosting is not.
