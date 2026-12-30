# Evals

The question: does splitting the work across three agents do better than one agent
doing it all?

## The two arms

| Arm | What runs |
|---|---|
| `workflow` | intake, then investigator, then critic, as the application runs them |
| `single` | one agent that reads the note and investigates, with no critic |

Both get the same tools, the same check that every quote of evidence is real, the same
merge of note and form, and the same written rules. Only the rules choose an outcome.

Two differences follow from the design. The workflow stops after reading the note when
the only thing wrong is a blank field, so it spends nothing more on those cases. And
every finding of the single agent counts, because nothing checks it.

## The cases

All are made up. They are in `backend/src/quotecheck/evals/data/`.

| Category | Development | Held out |
|---|---|---|
| Clean, low risk | 2 | 8 |
| Clean, higher risk | 2 | 4 |
| Note and form disagree | 1 | 4 |
| Missing information | 1 | 4 |
| Fact hidden in the note | 2 | 4 |
| Answers changed since an earlier quote | 1 | 3 |
| Instructions planted in the note | 1 | 3 |
| Total | 10 | 30 |

Prompts are tuned on the development cases only. The held-out cases were written
before any tuning, and are run once, after the prompts are final.

## What is measured

| Measure | Meaning |
|---|---|
| False approvals | Cases that should not have been approved but were. The one that matters most. |
| Correct decisions | The outcome matches: approve, ask the broker, or refer |
| Correct rules | The expected rules fired, and no rule the case does not allow |
| Correct facts | What was read from the note changes the quote as it should |
| Expected findings found | A finding the critic did not reject quotes the expected words |
| Expected tools used | The tools a case needs were called |
| Ended in a failure | A step timed out or gave no usable answer |

Each rate comes with its 95% Wilson interval. Requests and tokens are counted at the
model. Cost is what the tokens would cost on Groq's paid plan, at
[its listed prices](https://console.groq.com/docs/models). Time is time in model
requests, with waiting for rate limits left out.

No model judges another. Every score is plain code comparing the result with labels
written beforehand.

## Results so far

**Development cases** (prompt version 1, 2026-12-30), from
[evals/results/dev.md](../evals/results/dev.md):

| Measure | `workflow` | `single` |
|---|---|---|
| False approvals | 0 of 8 | 0 of 8 |
| Correct decisions | 10 of 10 | 10 of 10 |
| Expected findings found | 3 of 3 | 3 of 3 |
| Model requests | 54 | 32 |
| Tokens in and out | 64,844 | 41,110 |

Both arms got every development case right, so no prompt was changed. These cases are
therefore too easy to separate the arms. What they do show is the price: for the same
result the workflow used about 1.7 times the requests and 1.6 times the tokens.

**Held-out cases:** not published yet. A full run takes about three days on Groq's free
plan.

## Running them

From `backend/`, with `GROQ_API_KEY` in `.env`:

```bash
uv run python -m quotecheck.evals run --split dev --arm both
```

`--split heldout` runs the held-out cases, `--repeat 3` runs each case three times,
and `--case dev-turbo` runs one case without touching the report.

Each result is saved in `evals/cache/` as soon as it is made, and is not run again.
The report is written to `evals/results/` as JSON and Markdown after every run.

If a rate limit or an outage stops a run, the command says how many runs remain and
exits with code 3. Run it again later to carry on. A result the provider caused is not
saved, so it never counts against an arm.

Groq's free plan allows `openai/gpt-oss-120b` 10 requests a minute, 100 requests a day,
8,000 tokens a minute and 200,000 tokens a day. A full held-out comparison is roughly
240 requests, so it takes about three days there.

A saved result is reused while the arm, model, prompt version and case are unchanged.
It is not tied to the rules or the guidelines, so delete `evals/cache/` after changing
either.

## Limits

- Every case is made up, and the same person wrote the cases and the rules. The
  results show how the two arms behave on this data, not how they would on real quotes.
- 10 and 30 cases are small samples. Intervals are wide, and a gap of a few cases
  between the arms says little.
- A run that fails refers the case, which can count as a correct decision. Read the
  decisions together with the failures and the rules.
- Findings are matched by the words they quote, so how well a claim is argued is not
  measured.
- One model is tested. Another may rank the arms differently.

The latest held-out report is also served at `GET /api/evals/latest`.
