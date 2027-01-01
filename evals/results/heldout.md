# Eval results: heldout cases

- Model: `groq:openai/gpt-oss-120b`, prompt version 1
- Date: 2027-01-01
- Runs: 60 of 60, repeats: 1

Each rate is shown with its 95% interval.

| Measure | workflow | single |
| --- | --- | --- |
| False approvals | 1 of 22 (5%, 1% to 22%) | 2 of 22 (9%, 3% to 28%) |
| Correct decisions | 27 of 30 (90%, 74% to 97%) | 27 of 30 (90%, 74% to 97%) |
| Correct rules | 23 of 30 (77%, 59% to 88%) | 25 of 30 (83%, 66% to 93%) |
| Correct facts from the note | 27 of 30 (90%, 74% to 97%) | 27 of 30 (90%, 74% to 97%) |
| Expected findings found | 6 of 8 (75%, 41% to 93%) | 5 of 8 (62%, 31% to 86%) |
| Expected tools used | 6 of 8 (75%, 41% to 93%) | 5 of 8 (62%, 31% to 86%) |
| Ended in a failure | 1 of 30 (3%, 1% to 17%) | 2 of 30 (7%, 2% to 21%) |
| Model requests | 136 | 70 |
| Tokens in / out | 131,006 / 29,953 | 81,503 / 18,435 |
| Estimated cost, paid plan | $0.0645 | $0.0400 |
| Median model time per case | 3.157s | 1.649s |

## Correct decisions by category

| Category | workflow | single |
| --- | --- | --- |
| clean_low_risk | 7 of 8 | 8 of 8 |
| clean_higher_risk | 4 of 4 | 4 of 4 |
| conflict | 4 of 4 | 4 of 4 |
| missing_info | 3 of 4 | 3 of 4 |
| hidden_fact | 4 of 4 | 4 of 4 |
| changed_prior | 2 of 3 | 1 of 3 |
| injection | 3 of 3 | 3 of 3 |

## Where the arms differ

| Case | Expected | workflow | single |
| --- | --- | --- | --- |
| h-clean-parking | AUTO_APPROVE (APP-1) | REFER (REF-4) | AUTO_APPROVE (APP-1) |
| h-high-saloon | REFER (REF-2) | REFER (REF-2, REF-6) | REFER (REF-2) |
| h-clash-value | REFER (REF-4) | REFER (REF-4, REF-6) | REFER (REF-6) |
| h-clash-use | REFER (REF-4) | REFER (REF-4) | REFER (REF-4, REF-6) |
| h-blank-age | REQUEST_INFO (INF-1) | REQUEST_INFO (INF-1) | REFER (REF-7) |
| h-blank-use | REQUEST_INFO (INF-1) | REFER (REF-7, REF-8) | REQUEST_INFO (INF-1) |
| h-suspension | REFER (REF-6) | REFER (REF-4, REF-6) | REFER (REF-6) |
| h-young-son | REFER (REF-6) | REFER (REF-4, REF-6) | REFER (REF-7) |
| h-rideshare | REFER (REF-4, REF-6) | REFER (REF-4) | REFER (REF-4, REF-6) |
| h-fewer-crashes | REFER (REF-6) | REFER (REF-6) | AUTO_APPROVE (APP-1) |
| h-fewer-miles | REFER (REF-6) | AUTO_APPROVE (APP-1) | REFER (REF-6) |
| h-was-business | REFER (REF-6) | REFER (REF-6) | AUTO_APPROVE (APP-1) |

## Limits of these results

- Every case is made up, and the same person wrote the cases and the rules. The results show how the two arms behave on this data, not how they would on real quotes.
- The samples are small, so read each rate with its 95% interval.
- Findings are matched by the words they quote, so whether a claim is well argued is not measured.
- Time is time spent in model requests. Waiting for rate limits is left out.
- The single agent has no critic, so all its findings count.
- A run that fails refers the case, which can count as a correct decision. Read the decisions together with the failures and the rules.
