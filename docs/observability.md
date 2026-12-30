# Traces and decision records

Two things explain what happened to a case:

- the **decision record** says what was decided and on what grounds;
- the **trace** says how it was produced, step by step, with timings and tokens.

The record carries the trace ID, so you can go from one to the other.

## Turning traces on

Traces are made with OpenTelemetry through [Logfire](https://logfire.pydantic.dev).
They are only sent when a token is set. Without one the application runs the same and
sends nothing.

1. Create a free project at <https://logfire.pydantic.dev>.
2. Create a write token for it.
3. Put it in `backend/.env` as `LOGFIRE_TOKEN=...` and restart the server.

At the time of writing the free Personal plan allows 10 million records a month and
keeps them for 30 days. A record keeps its trace ID for good, but the trace behind it
is gone after those 30 days. The decision record itself is in the database and stays.

## What a trace shows

Each case is one trace. This is a real run of a made-up case, on
`groq:openai/gpt-oss-120b`:

```
POST /api/cases
└─ case                          5.3s   outcome REFER, rules REF-4 and REF-6
   ├─ stage.intake               1.5s   1 request
   │  └─ invoke_agent intake
   │     └─ chat openai/gpt-oss-120b
   ├─ stage.investigator         2.6s   3 requests
   │  └─ invoke_agent investigator
   │     ├─ chat openai/gpt-oss-120b
   │     ├─ execute_tool search_guidelines
   │     ├─ chat openai/gpt-oss-120b
   │     ├─ execute_tool search_guidelines
   │     └─ chat openai/gpt-oss-120b
   └─ stage.critic               1.2s   1 request
      └─ invoke_agent critic
         └─ chat openai/gpt-oss-120b
```

- A stage that already ran, or had nothing to do, has no span.
- A case that paused and resumed stays in one trace, with a `case` span for each run.
- A failed stage is marked as an error with a short reason, and its `case` span has
  `failure = true`.
- Other requests to the API, such as reading a case while it runs, are traced on their
  own and count towards the monthly limit.

## What is left out

Tokens from `QUOTECHECK_TOKENS`, the provider and Logfire keys, and anything shaped
like a key are replaced with `[redacted]` in every text on a span, error messages
included. Request headers and endpoint arguments are not recorded.

Prompts, broker notes and model replies are not recorded either. Set
`QUOTECHECK_TRACE_CONTENT=true` to include them, which helps when working out why a
model answered the way it did. All data in this project is made up. With real data,
leave it off.

## The decision record

`GET /api/cases/{id}` includes it as `record` once the case is decided, and
`GET /api/cases/{id}/record.md` returns it as Markdown. A running case has no record.

It holds the rules that fired, the risk points, disagreements between the note and
the form, every finding with its evidence and the critic's verdict, rejected findings
listed apart, what the broker changed after submitting, what would have led to
approval, who reviewed the case, and the model, prompt version, usage and trace ID.

### A worked example

The form says the car is used for commuting. The note says otherwise. This is the
record from the run shown above, shortened:

```markdown
# Decision record for DEMO-7

- Outcome of the rules: REFER
- Status: AWAITING_REVIEW
- Closed by: not closed yet

## Rules that fired

- REF-4: The note disagrees on: vehicle_use
- REF-6: Supported by the evidence: Vehicle use is actually business (food delivery)
  despite form stating commute.; Licence was suspended for a month last year, which
  is a material finding.

## Risk

LOW, 0 points

## Broker's note

> Made-up example. Drives about 18,000 miles a year and delivers food for an app at
  weekends. Licence was suspended for a month last year.

## Disagreements between note and form

- vehicle_use: form says commute, note says business ("delivers food for an app at weekends")

## Findings

- **Licence was suspended for a month last year, which is a material finding.** (material, raised by the investigator)
  - Critic: supported. The broker's note explicitly says the licence was suspended for
    a month last year, and GL-10 defines any licence suspension within the last 5
    years as a material finding.
  - note: "Licence was suspended for a month last year"
  - guideline GL-10: "A suspended, revoked or disqualified licence in the last 5 years
    is a material finding, even if it has since been restored."

## What would have led to approval

It was referred because of what was found in the broker's note, so changing the form
would not approve it.

## AI-written summary (not the reason for the decision)

The broker's note reveals business use (food delivery) and a recent licence
suspension, both material risk factors not reflected in the form.

## How it was produced

- Model: groq:openai/gpt-oss-120b, prompt version 1
- 5 model requests, 2 tool calls, 6250 tokens in, 2510 out, 5.268 seconds
- Trace: 01a2c4f4972cb11cba771cd0d8579009
```

Read it from the top. The outcome comes from the two rules, not from the model. REF-4
is plain code comparing the note with the form. REF-6 needs a finding that both cites
evidence found word for word in its source and was upheld by the critic. The summary
at the bottom is there to help a reader and decides nothing.

For a referral that comes from the form alone, the same section lists changes instead,
for example `accidents_3y from 3 to 0`. Age and years licensed are never suggested.

## Following a record to its trace

Copy the ID on the `Trace:` line and search Logfire for `trace_id = '<that ID>'`.
