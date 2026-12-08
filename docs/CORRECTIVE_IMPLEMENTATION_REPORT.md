# Corrective implementation report — exploratory v3

Date: 2026-12-07. Corrective implementation, retraining and exploratory evaluation complete.

## Outcome

Rubric v3, grounded same-turn chronology, corrected weak annotations, event-specific
training eligibility, grouped development model selection and aligned LLM validation are
implemented as separate versioned modules. Original rubric/model/annotation/evaluation
artifacts and the 80/20 partition are preserved. This is not a fresh blind benchmark.

The annotation and rule changes resolve the audited same-turn inconsistency. Regex
privacy coverage increases from 3/20 to 15/20 against the unchanged owner test labels.
ML positive recall does not improve: agent profanity remains zero; privacy still misses
all three positives and now abstains on the other 17 calls. The corrected ML baseline
is not suitable for production. No improvement is inferred from increased training support.

## Versioning and provenance

- New policy: docs/ANNOTATION_GUIDELINES_V3.md. v1/v2 remain byte-identical.
- New engines/validator: src/detection_v3.py, src/annotations_v3.py, src/ml_v3.py,
  src/llm_v3.py. Legacy modules remain available and unchanged.
- Private corrected labels: results/private/development_weak_v3.json. Every proposal
  retains original proposal hash, previous annotation, previous origin/policy reference,
  local generator, correction reason and original source/group/partition bindings.
- All 80 corrected records remain **unreviewed weak supervision**; none claims human
  review. Prior template propagation is retained as historical origin, not asserted as
  human or independent validation. New corrections run individually on every call.
- New model: models/weak_tfidf_v3.joblib. Original weak_tfidf_v2.joblib is preserved.
- New private freeze, predictions and evaluation use v3 filenames; original v2 outputs
  are not replaced. Public aggregate results: results/public/evaluation_v3.json.

All private processing stayed local. No local LLM/runtime/model was downloaded and no
hosted request occurred. No deployment, commit or push was performed.

## Corrected development annotations

All 80 calls across the same 13 development groups passed v3 structural validation.
They also reproduce the current corrected rule output; this is implementation consistency,
not independent semantic truth or an owner review attestation.

| Endpoint | v2 present / absent / ambiguous | v3 present / absent / ambiguous |
|---|---|---|
| Agent profanity | 10 / 70 / 0 | 10 / 70 / 0 |
| Customer profanity | 15 / 65 / 0 | 15 / 65 / 0 |
| Privacy violation | 12 / 10 / 58 | **12 / 47 / 21** |

All 36 audited same-turn cases were reprocessed and are now privacy-negative under v3.
Acceptance is grounded before disclosure by character offsets, without inventing finer
timestamps. Of the original remaining 22, 21 contain qualifying responses and FD without
qualifying acknowledgement, so they remain ambiguous and receive no completion triple.
One has no qualifying FD and is privacy-negative despite an unresolved response event.

The three formerly ambiguous calls without selected FD were investigated separately:
**two now have material financial disclosure evidence** and remain ambiguous for missing
acknowledgement. The third does not have qualifying FD under the adopted narrow rubric.
The audit did not establish three definite missed disclosures; treating all three as
positive would fabricate labels. The three separate owner-versus-rule held-out FD
disagreements noted in A1 were not used to change development patterns or test labels.

| Selected development event | v2 | v3 |
|---|---:|---:|
| Verification request | 63 | 63 |
| Relevant verification response | 63 | 62 |
| Successful acceptance triple | 41 | 41 |
| Financial disclosure | 67 | 69 |

One response remains uncertain and is excluded only from response-classifier targets.
Its call has no qualifying FD, so that event uncertainty does not force privacy ambiguity.
All 21 privacy ambiguities have the reason missing_or_uncertain_acceptance; independently
clear FD/VR/response targets remain usable. Acceptance kinds remain 17 explicit and
24 contextual. Profanity weak labels remain unchanged; threat corrections are supported
by synthetic regressions, not invented corpus positives.

## Regex, temporal state and validation changes

V3 distinguishes actual identity requests from name-only checks and verification intent,
and distinguishes relevant attribute responses from ordinary replies. Registered-city
responses can be short. DOB/identifier/address checks use attribute-specific patterns;
uncertain answers do not become forced binary responses.

Explicit acceptance and contextual thanks are recorded separately. Both require a prior
qualifying request/relevant response and no contradictory evidence. Thanks in ordinary
conversation never verifies identity. Request, response, acceptance and FD preserve
original utterance IDs, speakers and timestamps; spans reference the unchanged text.

Same-turn acceptance before FD is compliant; FD before acceptance remains a violation.
Multiple disclosures in one turn retain an earlier violation even when another follows
acceptance. Earlier turns' violations survive later verification. Missing acknowledgement
after a relevant response retains ambiguity; failed verification cannot establish acceptance.
Identity uncertainty with no possible FD no longer contaminates the privacy endpoint.

Requests and disclosures are detected independently, so an identity request cannot erase
a separate financial assertion. Additional development/synthetic patterns cover material
dues/amount/status expressions. Bare product categories and requests for unknown account
values remain excluded. Explicit abusive threats are supported; ordinary objections and
refusal remain negative. Context-dependent reported abuse can remain uncertain.

V3 validation checks schema, IDs, roles, uncertainty separation, span bounds, triple
support/chronology, acceptance kind/text and temporal label/evidence consistency. It does
not use a fabricated human_manual projection. Pattern-based response relevance and finite
phrase coverage remain limitations; structural validation is not semantic gold.

## Training support before and after

V3 selects eligibility per event/utterance, not by the call's privacy label. All 80 calls
contribute eligible events across 13 groups. Unselected utterances are explicitly weak
negatives under finite-pattern coverage assumptions, not human-reviewed negatives.

| Target | v2 positive / negative utterances | v3 positive / negative utterances | v3 uncertain excluded | v2 → v3 positive groups |
|---|---|---|---:|---|
| Agent profanity, role-specific support | 10 / 343 | 10 / 343 | 0 | 2 → 2 |
| Customer profanity, role-specific support | 28 / 242 | 28 / 242 | 0 | 3 → 3 |
| Verification request | 5 / 71 | **63 / 290** | 0 | 1 → 9 |
| Verification response | 5 / 61 | **62 / 207** | 1 | 1 → 8 |
| Acceptance | 5 / 71 | **41 / 312** | 0 | 1 → 4 |
| Financial disclosure | 12 / 64 | **69 / 284** | 0 | 3 → 10 |

The old event models used 22 calls/5 groups; corrected event models draw from all 80
calls/13 groups. Binary privacy call support itself is now 59 calls, 12 positive/47
negative, with 21 ambiguous calls excluded from endpoint scoring but retained for clear
event targets. Agent/customer call support remains 10/70 and 15/65.

For model target support, calls with selected positive events versus no eligible positive
are VR 63/17, response 62/18, acceptance 41/39 and FD 69/11. These are event-target counts,
not newly adjudicated call-level privacy labels; the response exclusion affects one
uncertain utterance within its call.

## ML implementation and grouped validation

Word TF-IDF 1–2 grams and character TF-IDF 3–5 grams remain combined with logistic
regression. Numeric values are normalized before feature extraction. Event inputs include
the current and preceding two speaker-tagged turns, giving context without target labels.
Profanity uses a shared learned classifier across speakers, followed by speaker-specific
aggregation, to share development abuse vocabulary without importing held-out vocabulary.
No synthetic training examples were added; synthetic fixtures are regression tests only.

Candidate C values .1, 1 and 10 and class weights None/balanced were compared using
three group-disjoint development folds. Vectorizers are fitted only on fold training
data. Missing-training-class folds are explicitly unavailable; no such fold occurred in
the real v3 run. Threshold stays fixed at .5 and is actually read during inference.

| Learned target | Selected C | Class weighting | Grouped utterance macro-F1 | TN / FP / FN / TP |
|---|---:|---|---:|---|
| Pooled profanity | .1 | None | .4843 | 585 / 0 / 38 / 0 |
| Verification request | 10 | Balanced | .8530 | 273 / 17 / 14 / 49 |
| Verification response | .1 | Balanced | .9745 | 202 / 5 / 0 / 62 |
| Acceptance | .1 | Balanced | .5654 | 300 / 12 / 35 / 6 |
| Financial disclosure | .1 | Balanced | .8625 | 274 / 10 / 19 / 50 |

Profanity's macro score is driven entirely by negative-class performance: positive recall
is zero. Pooling, normalization and the C/weight search did not establish improved abuse
generalization. No test-based threshold reduction or synthetic held-out vocabulary was used.

An additional common three-fold call-group validation fitted selected configurations on
training groups and predicted validation calls (27/27/26 calls, no shared groups). This
is non-nested validation against weak labels; hyperparameter-selection optimism remains.
It is not independent gold evaluation.

| Development endpoint | Binary truth support +/− | Scored / eligible | Accuracy | Precision | Recall | F1 | Abstentions on eligible calls |
|---|---|---|---:|---:|---:|---:|---:|
| Agent profanity | 10/70 | 80/80 | .8750 | Unavailable | 0 | 0 | 0 |
| Customer profanity | 15/65 | 80/80 | .8125 | Unavailable | 0 | 0 | 0 |
| Privacy violation | 12/47 | 21/59 | .5238 | 1 | .1667 | .2857 | 38 |

The 21 ambiguous development privacy truth labels are excluded endpoint-wise. Privacy
coverage is only 35.6% of eligible calls; conditional metrics cannot stand in for overall
performance. Selected event probabilities determine positive events; grounded spans and
request/response/acceptance constraints can reject unsupported completions. These checks
never create a positive ML classification from a regex result. No method fallback occurs.

## Hosted LLM alignment

src/llm_v3.py updates both tasks' prompt and strict output validation to v3, including
acceptance kind/spans, same-turn order, relevant responses and event-level uncertainty.
It reuses the original shared OpenAI-compatible transport and exact-payload permission
gate for Groq/OpenRouter. Synthetic mocked responses exercise the path; no real API
request was made. Private processing authorization is absent, so hosted accuracy, token
cost and latency remain unavailable. Credentials or provider selection alone cannot
authorize transmission.

## Exploratory holdout evaluation: before versus after

Corrected code, policy, prompt, configuration, labels and model hashes were frozen before
loading held-out conversations/labels for this run. No detector/model change followed
the run. Test annotation bytes, original v2 model/results and all 16 groups are unchanged.
Test labels remain owner AI-assisted with unknown tool/model provenance; original results
have been observed, and v3 clarifications followed that annotation process.

Test support is unchanged: Agent profanity 5 positive/15 negative; Customer profanity
0/20; Privacy 3/17. All 20 legacy test annotations pass their original structural checks.
Of 17 stored owner verification triples, five lack acknowledgement recognized under v3.
Their original labels are preserved. These compatibility differences limit comparisons.

| Method / endpoint | v2 → v3 scored calls | v2 → v3 accuracy | v2 → v3 precision | v2 → v3 recall | v2 → v3 F1 | v2 → v3 abstentions |
|---|---|---|---|---|---|---|
| Rules / Agent profanity | 20 → 20 | 1 → 1 | 1 → 1 | 1 → 1 | 1 → 1 | 0 → 0 |
| Rules / Customer profanity | 20 → 20 | 1 → 1 | NA → NA | NA → NA | NA → NA | 0 → 0 |
| Rules / Privacy | 3 → 15 | 1 → 1 | 1 → 1 | 1 → 1 | 1 → 1 | 17 → 5 |
| ML / Agent profanity | 20 → 20 | .75 → .75 | NA → NA | 0 → 0 | 0 → 0 | 0 → 0 |
| ML / Customer profanity | 20 → 20 | 1 → 1 | NA → NA | NA → NA | NA → NA | 0 → 0 |
| ML / Privacy | 20 → 3 | .85 → 0 | NA → NA | 0 → 0 | 0 → 0 | 0 → 17 |

NA means undefined, not zero. All LLM endpoints score 0/20 with 20 unavailable calls;
there are no LLM metrics. There are no schema/inference errors for the 100 local calls.

Rules privacy now has TP3/TN12/FP0/FN0 on its 15 scored calls, coverage 75%. Its old
F1=1 covered only three positive calls; unchanged F1 conceals improved coverage.
ML privacy has FN3 on its three scored calls, coverage 15%, and abstains on 17. Its
apparent accuracy drop partly reflects the changed denominator and does not mean the
original .85 accuracy represented useful positive detection. Agent ML still has FN5/TN15.
Both methods' customer accuracy=1 has no positive-class evidence.

The common-success subset for revised privacy comparison is only three positive calls:
rules scores them correctly and ML misses all three. No all-three common-success subset
exists because LLM is unavailable. Report method coverage with every conditional score.

Single-pass test latency (20 calls, model load excluded):

| Method | v2 median ms | v3 median ms | v3 p95 ms |
|---|---:|---:|---:|
| Regex | .137 | .376 | .536 |
| ML | 13.515 | 16.483 | 20.359 |

V3 timing includes result-schema validation; v2 timing did not. No warmup or controlled
repeated benchmark was performed, so these are observations, not a speed-improvement
claim. No hosted usage/cost was measured; local computation has infrastructure cost.

## Reproduction and verification

Use the existing workspace virtual environment and private authorized source/manifest:

```powershell
.\.venv\Scripts\python -m scripts.correct_annotations_v3
.\.venv\Scripts\python -m scripts.train_models_v3
.\.venv\Scripts\python -m scripts.validate_development_v3
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m scripts.evaluate_v3
```

Each corpus-writing command refuses to overwrite its existing v3 output. These outputs
already exist from the measured run. Do not remove them to rerun for better test scores;
use a separately versioned future experiment. Legacy v2 scripts remain explicit v2 tools.

Before holdout execution, regression tests: **143 passed, 0 failed/skipped in 4.78s**.
New tests cover same-turn order in both directions, multiple disclosures, earlier PV,
contextual/explicit acceptance, short city/unrelated/refused responses, contradictory
verification, no FD, request plus FD, threats, grounded spans, uncertain event eligibility,
threshold use, missing-class grouped folds and LLM schema/permission failures.

An intermediate test run had 142 passes/1 failure because a test assertion was accidentally
placed in a different fixture; the assertion was restored to its intended test and the
full suite passed. This did not change any training labels or corpus models. Earlier
stages passed 132 and 140 tests respectively. Final checks are recorded in PROGRESS.md.

## Remaining limitations and blockers

Weak annotations remain unreviewed and correlated with regex logic. Finite response/FD
patterns and text-span grounding do not establish real identity authenticity or exhaustive
semantic labels. Missing-acknowledgement ambiguity remains in 21 development calls.
Profanity ML generalization is unresolved; acceptance event validation is weak, and ML
privacy abstention is excessive. Grouped development validation is non-nested and uses
weak targets. Existing test annotations are not fully rubric-compatible and cannot
support a blind independent performance claim. Customer-positive test support is absent.

Further improvements require more diverse independently adjudicated development labels
and fresh independent evaluation data; no full manual annotation is required by this
implementation. Hosted comparison still needs explicit processing authorization and
reviewed de-identification, plus configuration/credentials. App/deployment/PDF phases
were not performed. Stop after this corrective evaluation; no production readiness claim.


Final verification: 143 passed, 0 failed/skipped in 4.87s; compileall exit 0; public path
guard 66 candidates, 0 blocked. Original-artifact snapshot: 159 files checked, only the
public-document allowlist utility changed; original detector/training code, model,
annotations, policies and evaluation bytes are preserved. All 26 v3 evaluation-frozen
files still match. Split remains 80/20 calls and 13/3 groups. All 100 calls have new
private prediction records; all 336 checked private paths remain ignored. Nothing staged.
V3 privacy call class support spans 3 positive, 6 negative and 4 ambiguous development
groups. No changes to frozen engines/models/labels followed holdout execution.
