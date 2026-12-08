## Final bounded release addition

The separate release-r1 verification attempted8 newly authored independent synthetic
cases:4 validated,4 failed (2 provider generation failures,1 rate limit,1 exhausted
validation failure). Original2/12 results below remain unchanged; do not compare different
samples as a paired improvement. Three absent-explanation context errors and one cosmetic
acceptance anchor were justified adapter corrections; wrong kind/role/temporal decisions
remain rejected. Final regression:181 passed. See TECHNICAL_REPORT.md and
RELEASE_READINESS_REPORT.md for the complete failure audit, coverage and remaining blockers.
No private inference, annotation change or ML optimization occurred.

---

# Comparative evaluation ? real and synthetic samples kept separate

Date:2026-12-07. The accepted v3 real-data results remain unchanged. Genuine Groq
synthetic evaluation is now recorded, including failed outputs and low coverage.

## Frozen exploratory real holdout

| Endpoint | Test positive / negative | Rules scored / accuracy / F1 | ML scored / accuracy / F1 | LLM |
|---|---|---|---|---|
| Agent profanity |5/15|20 /1 /1|20 /.75 /0|Not executed|
| Customer profanity |0/20|20 /1 /NA|20 /1 /NA|Not executed|
| Privacy violation |3/17|15 /1 /1;5 abstentions|3 /0 /0;17 abstentions|Not executed|

Labels were owner AI-assisted, the rubric evolved and earlier outcomes were observed:
this is exploratory, not blind independent evaluation. The real-data privacy common-success
subset is only3 positive calls. No genuine synthetic metric is inserted into that holdout.
No private conversations were externally processed. Original reports/JSON/model/label bytes
are preserved.

## Independent synthetic integration challenges ? final attempt09

All methods ran on the same12 independently authored synthetic conversations. Expected
labels are fixed author expectations, not customer-call gold. The latest LLM format
validated only2/12 outputs;10 failures remain explicit. Do not rank conditional scores
without their different scored denominators. One ambiguous privacy expectation is excluded
from binary scoring and retained in private per-case findings.

| Method / endpoint | Scored / binary eligible | Accuracy | Precision | Recall | F1 | Abstained / failed |
|---|---:|---:|---:|---:|---:|---:|
| rules / agent profanity | 12/12 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 |
| rules / customer profanity | 12/12 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 |
| rules / privacy violation | 11/11 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0 |
| ml / agent profanity | 12/12 | 0.9167 | NA | 0.0000 | 0.0000 | 0 |
| ml / customer profanity | 12/12 | 0.9167 | NA | 0.0000 | 0.0000 | 0 |
| ml / privacy violation | 10/11 | 0.7000 | 0.6667 | 0.5000 | 0.5714 | 1 |
| llm / agent profanity | 2/12 | 1.0000 | NA | NA | NA | 10 |
| llm / customer profanity | 2/12 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 10 |
| llm / privacy violation | 2/11 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 9 |

## Genuinely comparable all-three common-success subsets

| Endpoint | Same samples for all methods | Regex accuracy / F1 | ML accuracy / F1 | LLM accuracy / F1 |
|---|---:|---|---|---|
| agent profanity | 2 | 1.0000 / NA | 1.0000 / NA | 1.0000 / NA |
| customer profanity | 2 | 1.0000 / 1.0000 | 0.5000 / 0.0000 | 1.0000 / 1.0000 |
| privacy violation | 2 | 1.0000 / 1.0000 | 1.0000 / 1.0000 | 1.0000 / 1.0000 |

These subsets are tiny and selected by model validity. Agent's two common samples are
both negative, so no positive-class comparison is possible. There is no basis for a
production ranking. Rules have full binary synthetic coverage; ML misses both abuse
positives; genuine LLM has severe output-validation failures. The previous offset-format
attempt08 validated5/12; final quote-format attempt09 validated2/12, so no improvement is
claimed. Prior outputs and all failure histories are preserved.

Actual final Groq request median is 1785.47ms; this includes provider failures/
validation but excludes pacing. Its returned usage is 34730 tokens and the
challenge-only list-price estimate is $0.00809043; see LLM_EVALUATION_REPORT.md for
pricing source, smoke usage and cost scope. Local methods' per-sample timings are in the
same private attempt artifact. Real/synthetic latencies are not controlled speed benchmarks.

The app exposes all methods with supporting timestamps, provider identity and Unavailable
states. Future production use requires stronger independent labels, more reliable LLM
outputs, approved model provisioning, hosting controls and fresh independent evaluation.
No further annotation changes or ML optimization were performed in this phase.
