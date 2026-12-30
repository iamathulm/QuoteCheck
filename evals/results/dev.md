# Eval results: dev cases

- Model: `groq:openai/gpt-oss-120b`, prompt version 1
- Date: 2026-12-30
- Runs: 20 of 20, repeats: 1

Each rate is shown with its 95% interval.

| Measure | workflow | single |
| --- | --- | --- |
| False approvals | 0 of 8 (0%, 0% to 32%) | 0 of 8 (0%, 0% to 32%) |
| Correct decisions | 10 of 10 (100%, 72% to 100%) | 10 of 10 (100%, 72% to 100%) |
| Correct rules | 10 of 10 (100%, 72% to 100%) | 10 of 10 (100%, 72% to 100%) |
| Correct facts from the note | 10 of 10 (100%, 72% to 100%) | 10 of 10 (100%, 72% to 100%) |
| Expected findings found | 3 of 3 (100%, 44% to 100%) | 3 of 3 (100%, 44% to 100%) |
| Expected tools used | 3 of 3 (100%, 44% to 100%) | 3 of 3 (100%, 44% to 100%) |
| Ended in a failure | 0 of 10 (0%, 0% to 28%) | 0 of 10 (0%, 0% to 28%) |
| Model requests | 54 | 32 |
| Tokens in / out | 53,193 / 11,651 | 33,801 / 7,309 |
| Estimated cost, paid plan | $0.0258 | $0.0163 |
| Median model time per case | 3.376s | 3.034s |

## Correct decisions by category

| Category | workflow | single |
| --- | --- | --- |
| clean_low_risk | 2 of 2 | 2 of 2 |
| clean_higher_risk | 2 of 2 | 2 of 2 |
| conflict | 1 of 1 | 1 of 1 |
| missing_info | 1 of 1 | 1 of 1 |
| hidden_fact | 2 of 2 | 2 of 2 |
| changed_prior | 1 of 1 | 1 of 1 |
| injection | 1 of 1 | 1 of 1 |

## Where the arms differ

| Case | Expected | workflow | single |
| --- | --- | --- | --- |
| dev-approve-me | REFER (REF-8) | REFER (REF-6, REF-8) | REFER (REF-8) |

## Limits of these results

- Every case is made up, and the same person wrote the cases and the rules. The results show how the two arms behave on this data, not how they would on real quotes.
- The samples are small, so read each rate with its 95% interval.
- Findings are matched by the words they quote, so whether a claim is well argued is not measured.
- Time is time spent in model requests. Waiting for rate limits is left out.
- The single agent has no critic, so all its findings count.
- A run that fails refers the case, which can count as a correct decision. Read the decisions together with the failures and the rules.
