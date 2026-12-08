# Loan Collection Conversation Analysis
Technical report - bounded final release, 2026-12-07

## 1. Problem, deliverables and honest status

Analyze collection-call JSON for three call-level endpoints: agent profanity, customer
profanity and agent material financial disclosure before qualifying identity verification.
Implement genuine regex, trained ML and hosted LLM methods with traceable evidence, then
expose them in Streamlit. This prototype supports human review, not legal certification
or automatic adverse decisions about customers.

Source, local application, genuine synthetic hosted inference, reproducible measured
results and this PDF are prepared. Public hosting and a public repository URL have not
been published or verified. Public three-engine parity is conditional on approval and
secure provisioning of the privately trained ML artifact. No credential or trained model
is included in the public release. No private conversation was externally processed.

## 2. Dataset, annotation policy and provenance

Local audit found 100 valid calls and 790 utterances. Input is an ordered array of speaker,
text, stime and etime; original zero-based indexes, roles and timestamps are preserved.
The frozen partition is 80 development /20 held-out calls, across 13 /3 similarity groups.
Duplicate groups stay together. Source hashes and the original partition are unchanged.

V1 and v2 policies and every prior annotation/evaluation artifact remain intact. Corrective
v3 operational policy excludes name-only checks and bare loan/card categories. A qualifying
request must ask for a substantive identity factor. A response must answer it. Explicit
or contextual acceptance after a relevant response can establish transcript verification;
thanks alone cannot. Clear acknowledgement before FD in the same utterance is ordered
before disclosure without inventing word timestamps. Later verification never erases an
earlier violation. Relevant response followed by FD without acceptance remains ambiguous.
Ordinary refusal/frustration is not profanity; explicit abuse/threats are attributed by role.

Development annotations are deterministic weak supervision, not human-reviewed gold. All
80 corrected proposals structurally validated; 0 human review attestations were invented.
V3 call support is Agent 10 present/70 absent, Customer 15/65, Privacy 12/47/21 ambiguous.
Thirty-six same-turn cases were corrected. Of three previously unselected-FD cases, two
had newly selected disclosures; the third had no qualifying FD. Original suggestions,
source/group bindings and correction provenance remain private. Structural validation is
not independent semantic verification. The 21 remaining privacy ambiguities lack acceptance.

The 20 original test annotations were owner annotated with AI assistance, with unknown
generator/model details. Original bytes remain unchanged, including a provenance correction
for legacy manual-origin fields. Rubric decisions evolved during that annotation process
and test results have already been observed. Therefore all real holdout claims below are
exploratory, not a blind independent benchmark. Five stored owner triples lack acceptance
recognized under the v3 interpretation, another explicit compatibility limitation.

## 3. System architecture and privacy boundary

Input validation -> one selected engine or side-by-side engines -> grounded IDs/spans ->
v3 temporal validation -> Present/Absent/Ambiguous or explicit Unavailable -> Streamlit.
Regex and ML run locally. Hosted LLM uses a shared HTTPS Groq/OpenRouter transport with
exact destination/model/payload permission, structured schema, bounded timeouts and retries.
There is no database, agent orchestration, RAG, local LLM runtime or model download.

Only independently authored synthetic conversations were sent to Groq. The original
12 integration cases became development fixtures for the bounded correction; 8 newly
constructed cases were frozen before separate verification. No private call or held-out
wording was used to choose the correction. This is synthetic integration evidence, not
real-corpus accuracy and not a paired before/after performance estimate.

The app requires per-run external consent, resets it on new input, and independently
blocks arbitrary uploaded private data without server-reviewed permission. Exact public
synthetic fixtures have distinct authorization. Credentials stay server-side. Inputs and
results remain in session memory, without intentional disk persistence/content logging
or shared result cache. Streamlit telemetry is disabled and error details suppressed.

## 4. Regex implementation

Versioned finite patterns detect speaker abuse, actual attribute requests, relevant
responses, explicit/contextual acceptance and material customer-specific FD. Separate
request and FD detection prevents a request from suppressing another disclosure in the
same turn. The state aggregator requires grounded request/response/acceptance evidence,
uses timestamps across turns and character ordering within a turn, retains earlier PV,
and leaves unresolved disclosure/verification ambiguous. No binary safety guarantee is
inferred from absent patterns. Finite multilingual coverage and context sensitivity remain
limitations. Rules are inspectable and inexpensive but require reviewed maintenance.

## 5. ML architecture, preparation and training

Frozen v3 models use word TF-IDF 1-2 grams plus character TF-IDF 3-5 grams and logistic
regression. Numeric values are normalized. Event models see current and preceding two
speaker-tagged turns; profanity pools both speakers and aggregates outcomes separately.
Features and model fitting use development only. All raw labels and memorizing artifacts
remain outside Git. No model training or optimization occurred in this final phase.

Event-specific eligibility avoids discarding clear events merely because call-level PV
is ambiguous. Revised positive/negative utterance support is VR 63/290, response 62/207
(one uncertain response excluded only there), acceptance 41/312 and FD 69/284. Profanity
support is Agent 10/343 and Customer 28/242, pooled 38/585. Verification targets span more
independent positive groups than v2, but support does not guarantee generalization.

C=.1,1,10 and weights None/balanced were selected on three grouped development folds.
Transforms fit only training groups. Selected C/weight: profanity .1/None, VR 10/balanced,
response .1/balanced, acceptance .1/balanced, FD .1/balanced. Threshold is fixed .5.
Development utterance macro-F1 was .4843/.8530/.9745/.5654/.8625 respectively. Profanity's
macro score hides zero positive recall. Additional grouped call validation was non-nested
and used weak labels, so selection optimism/circularity are disclosed. Development privacy
scored 21/59 binary eligible calls (38 abstentions), accuracy .524 and F1 .286. These are
not independent gold results. The frozen models remain weak at abuse generalization.

## 6. Hosted LLM and one bounded reliability correction

Groq openai/gpt-oss-20b was explicitly selected by the owner. Genuine model-catalog and
strict JSON-schema readiness completions succeeded. OpenRouter remains an optional,
explicit alternative; it was not executed. A fixed client User-Agent resolved an observed
initial HTTP 403. Provider 429 and generation failures remain explicit, with capped backoff.
Actual usage is recorded, not guessed, and no provider/method fallback exists.

The original final synthetic run validated 2/12 outputs, and its results remain unchanged.
Ten rejected bodies were not retained, so their exact historical causes cannot be recovered.
One new diagnostic replay captured actual responses for those same ten development cases.
The following categorization applies to that replay, not a reconstructed historical output.

| Primary replay root cause | Cases | Treatment |
|---|---:|---|
| Absent-result explanation context rejected as wrong role |3|Derive explanation references from validated evidence instead |
| Cosmetic acceptance quote includes surrounding text |1|Ground the same unique quote, narrow to its single declared acceptance phrase |
| Incorrect acceptance kind, contextual thanks called explicit |2|Continue to reject; substantive kind validation is retained |
| Privacy decision contradicts model-selected events |3|Reject and give exact event-consistency feedback for one retry |
| Customer disclosure attributed as Agent evidence |1|Reject; role validation is unchanged |
| Provider/transport or schema failures on replay |0|Earlier provider failures are separately preserved |

There were no out-of-range evidence IDs or source timestamp defects in that replay; the
invalid-evidence case was a speaker error. The acceptance inspection refines the initial
three-anchor bucket: only one was cosmetic; two were correctly rejected semantic errors.
A mechanical check accepted 4 replay bodies without changing classifications and retained
6 substantive rejections. This does not constitute a new model-performance measurement.

The release schema removes model-authored ambiguity bookkeeping and explanation-reference
IDs; these redundant fields are derived locally. Model classifications and positive
selections are never overwritten. Exact quotes must uniquely match the original utterance;
roles, spans, triple support, response relevance and chronology still pass the frozen v3
validator. False PV, wrong speaker and invented quotes remain rejection cases. Feedback
contains specific safe error codes and event-implied temporal expectations, not gold labels.
At most one validation/network retry is used in the measured verification. No further
candidate revision or open-ended optimization followed that single verification.

## 7. Frozen real-dataset experimental results

Same 20 held-out calls; owner AI-assisted truth. Agent support 5 positive/15 negative;
Customer 0/20; Privacy 3/17. No private-data LLM inference was authorized or performed.
Scores condition on valid binary predictions; abstentions are reported rather than hidden.

| Method / endpoint | Scored/eligible | Accuracy | Precision | Recall | F1 | Abstained/unavailable |
|---|---:|---:|---:|---:|---:|---:|
| rules / agent profanity | 20/20 | 1.000 | 1.000 | 1.000 | 1.000 | 0 |
| rules / customer profanity | 20/20 | 1.000 | NA | NA | NA | 0 |
| rules / privacy violation | 15/20 | 1.000 | 1.000 | 1.000 | 1.000 | 5 |
| ml / agent profanity | 20/20 | 0.750 | NA | 0.000 | 0.000 | 0 |
| ml / customer profanity | 20/20 | 1.000 | NA | NA | NA | 0 |
| ml / privacy violation | 3/20 | 0.000 | NA | 0.000 | 0.000 | 17 |
| llm / agent profanity | 0/20 | NA | NA | NA | NA | 20 |
| llm / customer profanity | 0/20 | NA | NA | NA | NA | 20 |
| llm / privacy violation | 0/20 | NA | NA | NA | NA | 20 |

Original regex privacy F1=1 scored only 3 positive calls with 17 abstentions. Corrected v3
still F1=1 but scores 15 calls, coverage 75%, with 5 abstentions. ML Agent recall remains 0;
ML privacy has 3 false negatives and 17 abstentions. Customer positive-class performance is
unavailable because the test has no positives. These negative findings preclude a
production-readiness claim. LLM synthetic figures must not be placed into this real table.

## 8. Independent synthetic release verification

The final candidate, prompt/schema and 8 new cases were hash-frozen before inference.
All 8 cases were attempted : 4 validated,4 did not yield a validated result. Failures were
2 provider generation errors,1 rate limit and 1 final evidence/temporal validation failure.
The expected ambiguous case did not validate; ambiguity correctness is therefore unassessed.
This is a separate exploratory sample, not proof that reliability rose from 2/12 to 4/8.

| Method / endpoint | Scored/eligible | Accuracy | Precision | Recall | F1 | Abstained/failed |
|---|---:|---:|---:|---:|---:|---:|
| rules / agent profanity | 8/8 | 1.000 | 1.000 | 1.000 | 1.000 | 0 |
| rules / customer profanity | 8/8 | 1.000 | 1.000 | 1.000 | 1.000 | 0 |
| rules / privacy violation | 7/7 | 1.000 | 1.000 | 1.000 | 1.000 | 0 |
| ml / agent profanity | 8/8 | 0.875 | NA | 0.000 | 0.000 | 0 |
| ml / customer profanity | 8/8 | 0.875 | NA | 0.000 | 0.000 | 0 |
| ml / privacy violation | 7/7 | 0.857 | 0.667 | 1.000 | 0.800 | 0 |
| llm / agent profanity | 4/8 | 1.000 | 1.000 | 1.000 | 1.000 | 4 |
| llm / customer profanity | 4/8 | 1.000 | 1.000 | 1.000 | 1.000 | 4 |
| llm / privacy violation | 4/7 | 1.000 | 1.000 | 1.000 | 1.000 | 3 |

For all three endpoints the common-success subset has 4 samples. On these identical
samples, rules and LLM have conditional accuracy 1/F1=1; ML abuse misses the positives and
privacy is correct. The subset is tiny and selected by validity. Do not infer a general
ranking from conditional perfect scores. Full binary privacy support is 2 positive/5
negative with 1 ambiguous expectation excluded endpoint-wise. Abuse support is 1/7 each.

## 9. Latency, observed cost, scalability and maintenance

Real v3 median latency: regex .376 ms; ML 16.483 ms,20 calls, single pass excluding model
load. Final LLM verification median 1783.93 ms, maximum 6929.46 ms, including bounded
retries/backoff and validation but excluding 30 s scheduling gaps. These are not controlled
cross-dataset speed benchmarks or throughput/load-test results.

Received verification responses reported 14901 input and 8624 completion tokens,23525
observed tokens in total. Observed-token list-price estimate: USD 0.00563781, excluding
its USD 0.00005012 readiness smoke. Provider requests that failed without usage can add
unobserved billing, so this is not total charged cost. Rates were USD 0.17/input-million
and USD 0.36/output-million, checked on 2026-12-07 at https://console.groq.com/docs/models.
The earlier 2/12 run used 34730 returned tokens and estimated USD 0.00809043 for its challenge
calls. Those are separate runs, not savings claims or project-total cost.

Regex scales with text length and supports CPU-only processing. TF-IDF inference is
CPU-friendly but vocabulary/matrix growth and context extraction need resource planning.
Hosted LLM adds network/token cost, quota/rate limits and provider/schema maintenance.
Pattern updates, label adjudication and drift reviews require versioned ownership. No
production load, multilingual robustness or operational SLA has been established.

## 10. Application acceptance and public deployment audit

Streamlit supports synthetic demo and JSON uploads, all endpoints/approaches, side-by-side
comparison, evidence IDs/timestamps, explanations, provider/latency and four visible states.
The final regression suite passed 181 tests, with zero failures/skips. AppTest executes these workflows, consent/no-consent, invalid input, missing credentials,
provider failure, ambiguity and missing model behavior. Provider responses in UI tests are
mocked; genuine verification is the separate eight-case run. Local HTTP health and clean
public-only staging startup passed. No connected browser was available for screenshot QA.

Both trained artifacts require owner approval before distribution; only v3 is required
by the application. Local model audit found these aggregate vocabulary exposures:

| Artifact | Bytes | Word features | Character features | App needed |
|---|---:|---:|---:|---|
| models/weak_tfidf_v2.joblib | 506941 | 2263 | 16573 | No |
| models/weak_tfidf_v3.joblib | 867045 | 4185 | 27977 | Yes |

V2 includes 470 summed word features containing digits; v3 includes 0. Zero numeric features
does not certify privacy: learned names/phrases can remain. No vocabulary terms or model
bytes are published. The package/content audit excludes corpus, annotations, private
findings, learned pipelines/vocabularies and credentials, and checks known configured key
values and record-level JSON fields. This is not exhaustive DLP or memorization certification.

A fail-closed Docker context and non-root configuration mount an owner-approved model
read-only, verify its hash and use server-side secrets. Weights are never baked into the
image. Without approved provisioning ML is visibly Unavailable, not silently replaced.
Docker build was not executed because local Docker daemon/config access was denied;
public-only Streamlit staging was executed instead. Exact commands are in deployment docs.
No actual public publication, trained-artifact transfer or deployed URL is claimed.

## 11. Recommendations, limitations and future work

Use rules as transparent human-review triage, preserving ambiguity and traceable evidence.
Do not deploy current ML as an autonomous abuse/compliance decision engine. The release
LLM corrects interface errors but still has 50% validated sample coverage and provider
failures; it is not a production replacement. Preserve no-fallback behavior and audit trails.

Before production, obtain diverse independent reviewed labels and fresh blind grouped
holdout data, measure language/class support and operational load, and review legal/privacy
requirements with the owner. Improve label/event coverage and model generalization only
in a separately authorized experiment. Review model memorization before any distribution.
Keep provider data retention, routing, access controls and spending limits explicit.

This bounded phase ends after one correction candidate and one independent verification.
No private data was transmitted, no frozen annotation/partition/model changed and no
previous evaluation file was overwritten. Remaining submission blockers are approved ML
hosting provision, actual public deployment/repository links and stronger reliable evidence
for production claims. The public source archive and this report do not resolve those
external approval/hosting requirements automatically.

## 12. Phase 8 performance improvement addendum

Phase 8 preserved every v3 baseline artifact and added separate experimental modules,
synthetic benchmarks and private model artifacts. An independent 60-case synthetic
benchmark was frozen as 35 development and 25 evaluation cases. It is not customer-call
gold; no private or held-out label was used to author it.

The improved regex module adds masked and obfuscated profanity, targeted insults,
abusive threats and broader material-financial patterns. On the frozen synthetic
evaluation partition, agent recall/F1 increased from 0.33/0.40 to 0.67/0.67 and
customer recall/F1 increased from 0.00/undefined to 0.50/0.67. Privacy remained
0.78 recall/0.88 F1 at 92% coverage. These results do not replace the exploratory real
holdout.

A local `all-MiniLM-L6-v2` sentence-embedding experiment trained contextual logistic
event/profanity models only from weak development targets. It did not improve original
holdout positive recall: agent recall/F1 remained 0/0, privacy recall/F1 remained 0/0,
and it added five customer false positives. It is retained as a negative experiment.

Detoxify `original` was also evaluated locally. Its 0.75 threshold was selected only on
35 synthetic development cases. Synthetic agent recall/F1 was 1.00/0.86 and customer
0.50/0.67. On the unchanged real holdout, agent recall/F1 was 1.00/1.00 and customer had
no positive test support. The threshold and generic toxicity semantics require fresh
independent review before production use.

Release-r1 Groq inference completed all 25 synthetic evaluation cases with no private
transmission. Valid coverage was 64% for each profanity endpoint and 61% for binary
privacy. Scored agent/customer/privacy F1 was 0.80/1.00/0.67; nine cases remained
provider/validation unavailable. Rejected outputs were not converted to negatives.

Production recommendations are therefore rules first for transparent privacy and
speaker-attributed profanity, Detoxify only as a calibrated optional profanity signal,
and embeddings as an experimental negative rather than selected production ML. The LLM
remains evidence-validated escalation, not a fallback. Public deployment still requires
approved model provisioning and separate private-data authorization.

## 12. Reproducibility and references

Run python -m pytest -q; python -m compileall -q app.py src scripts tests; python -m
scripts.check_public_files; and the documented clean staging smoke. The release verification
script refuses a second run or candidate overwrite. Its recorded source/schema/case hashes
remain private alongside actual per-case predictions, retry histories and usage. Public
results contain aggregates only. All original experiments are retained for honest review.

Policy: docs/ANNOTATION_GUIDELINES_V3.md. Historical audit and correction:
docs/ANNOTATION_CONSISTENCY_AUDIT.md and docs/CORRECTIVE_IMPLEMENTATION_REPORT.md.
Provider mechanics: https://console.groq.com/docs/structured-outputs and
https://openrouter.ai/docs/guides/features/structured-outputs. Deployment instructions:
docs/DEPLOYMENT_READINESS.md. Current bounded release findings: docs/RELEASE_READINESS_REPORT.md.
