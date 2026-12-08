# Loan Collection Conversation Analysis
Technical report - Phase 10 completion, 2026-12-08

## Problem, dataset and architecture
Analyze ordered JSON collection calls for Agent profanity, Customer profanity and material financial disclosure before qualifying identity verification. Preserve original speaker, zero-based utterance indexes and timestamps. This is an exploratory human-review tool, not legal certification or an autonomous adverse-action system.

The local corpus has 100 valid calls and 790 utterances. The frozen partition is 80 development/20 test across 13/3 similarity groups. Development annotations are deterministic weak supervision with no invented human-review attestations: Agent 10 positive/70 negative, Customer 15/65, Privacy 12/47/21 ambiguous. Event-specific eligibility retains clear events even in privacy-ambiguous calls. Test labels are owner annotated with AI assistance, not independently human annotated. Rubric decisions evolved during their annotation; the evaluation is an exploratory grouped holdout.

V3 excludes name-only checks and generic product categories. A qualifying attribute request needs a relevant customer response and observable explicit/contextual acceptance. Thanks alone never verifies. Textual ordering can establish acceptance before disclosure in the same utterance; later verification never erases earlier disclosure. Unresolved relevant responses remain ambiguous. Outstanding balances, overdue EMIs, failed payment status and material account details qualify; ordinary frustration/refusal is not abuse.

Architecture: JSON validation -> selected standalone engine -> grounded event/evidence validation -> deterministic temporal aggregation -> Present/Absent/Ambiguous/Unavailable -> Streamlit evidence and timestamp views. Regex is finite patterns; frozen v3 ML uses word1-2 and character3-5 TF-IDF with logistic event models; Phase8 embeddings remain a failed comparator. Phase10 uses local pretrained Detoxify and NLI without sending private text externally. Hosted extraction uses the same bounded HTTPS transport with strict JSON schema and exact-payload authorization. No fallback is called an LLM result.

Uploads/results remain in session memory; content logging, telemetry and persistence are disabled. Public demonstrations discourage sensitive uploads. External consent resets with input changes and does not authorize arbitrary private uploads. Credentials stay server-side; raw calls, labels, learned private artifacts and private findings remain excluded from public delivery.


# Phase 10 targeted reliability and evaluation completion

Date: 2026-12-08. All outcomes below are measured artifact-derived exploratory results. No private calls were transmitted.

## Methodology and preserved history

Preserved v3 annotations, frozen 80/20 grouped partition, prior models, prompts and prediction/evaluation artifacts. The original 25-case Phase 8 benchmark is unchanged. Its LLM privacy records confirm 9 reference positives: TP1, FN1, 7 unscored positives. Conditional recall is 50%; end-to-end positive detection is 1/9 = 11.1%.

F1 is computed directly as 2TP/(2TP+FP+FN): zero when TP=0 and errors exist, even if precision is undefined. Unavailable outputs are never negatives. Binary metrics exclude ambiguous reference labels, while support reports them separately. Coverage, abstention, provider and validation failures remain separate. Historical reports with undefined F1 for missed positives are superseded by this corrected accounting; their original bytes are retained.

## New benchmark and development selection

40 new synthetic development calls and 85 frozen evaluation calls. Evaluation support is Agent 20 positive/65 negative, Customer 22/63, Privacy 20/60 with 5 ambiguous. There is no exact utterance overlap between partitions. Scenarios cover explicit/contextual/masked abuse, both roles, frustration, generic finance, failed/late/completed checks, contextual and same-turn acceptance, multiple disclosures and genuine ambiguity. Some cases remain short canonical examples; uniqueness is not proof of broad linguistic independence. Labels are AI-authored expectations, not independent human gold. Reference SHA-256: 975cace788ba3430044ae12c2694e0e13b83bb957c8599c3d035770d7dfe38d4.

Detoxify toxicity/insult/obscene combinations were compared only on development. Toxicity-only0.5 was selected for both roles; the existing max-score 0.75 baseline remains separate. New combinations did not win development selection. Agent development F1=1.0; Customer F1=0.952. No frozen evaluation threshold tuning occurred.

NLI uses cross-encoder/nli-deberta-v3-small, revision fa2804872c3b4bd748f38c0185cc85775361e735, Apache-2.0, 141,897,219 parameters and 567,605,820 weight bytes. Six semantic hypotheses cover request, relevant response, acceptance, failed/refused verification, specific disclosure and generic discussion. Preceding context is bounded to 2 turns. Speaker constraints and chronological aggregation are deterministic; regex event predictions are not ML evidence. Development-selected thresholds are 0.8 for verification events/failure, 0.65 disclosure and 0.5 generic discussion. Development privacy TP/TN/FP/FN=8/27/3/2. The failed MiniLM architecture was retained as a comparator and was not retuned.

## Standalone frozen synthetic evaluation

| Method | Endpoint | TP/TN/FP/FN | Accuracy | P / R / F1 | Coverage | End-to-end positive rate |
|---|---|---|---|---|---|---|
| v3 regex | Agent abuse | 11/65/0/9 | 0.894 | 1.000 / 0.550 / 0.710 | 1.000 | 0.550 |
| v3 regex | Customer abuse | 10/63/0/12 | 0.859 | 1.000 / 0.455 / 0.625 | 1.000 | 0.455 |
| v3 regex | Privacy | 8/59/1/12 | 0.838 | 0.889 / 0.400 / 0.552 | 1.000 | 0.400 |
| Phase8 regex | Agent abuse | 18/65/0/2 | 0.976 | 1.000 / 0.900 / 0.947 | 1.000 | 0.900 |
| Phase8 regex | Customer abuse | 15/63/0/7 | 0.918 | 1.000 / 0.682 / 0.811 | 1.000 | 0.682 |
| Phase8 regex | Privacy | 11/59/1/9 | 0.875 | 0.917 / 0.550 / 0.688 | 1.000 | 0.550 |
| v3 TF-IDF | Agent abuse | 0/65/0/20 | 0.765 | NA / 0.000 / 0.000 | 1.000 | 0.000 |
| v3 TF-IDF | Customer abuse | 0/63/0/22 | 0.741 | NA / 0.000 / 0.000 | 1.000 | 0.000 |
| v3 TF-IDF | Privacy | 11/56/2/7 | 0.882 | 0.846 / 0.611 / 0.710 | 0.950 | 0.550 |
| Detoxify baseline .75 | Agent abuse | 19/65/0/1 | 0.988 | 1.000 / 0.950 / 0.974 | 1.000 | 0.950 |
| Detoxify baseline .75 | Customer abuse | 17/63/0/5 | 0.941 | 1.000 / 0.773 / 0.872 | 1.000 | 0.773 |
| Detoxify selected .50 | Agent abuse | 19/65/0/1 | 0.988 | 1.000 / 0.950 / 0.974 | 1.000 | 0.950 |
| Detoxify selected .50 | Customer abuse | 18/63/0/4 | 0.953 | 1.000 / 0.818 / 0.900 | 1.000 | 0.818 |
| MiniLM embedding | Agent abuse | 1/65/0/19 | 0.776 | 1.000 / 0.050 / 0.095 | 1.000 | 0.050 |
| MiniLM embedding | Customer abuse | 14/60/3/8 | 0.871 | 0.824 / 0.636 / 0.718 | 1.000 | 0.636 |
| MiniLM embedding | Privacy | 0/60/0/20 | 0.750 | NA / 0.000 / 0.000 | 1.000 | 0.000 |
| NLI privacy | Privacy | 18/49/11/2 | 0.838 | 0.621 / 0.900 / 0.735 | 1.000 | 0.900 |
| Split LLM | Agent abuse | 20/65/0/0 | 1.000 | 1.000 / 1.000 / 1.000 | 1.000 | 1.000 |
| Split LLM | Customer abuse | 17/63/0/5 | 0.941 | 1.000 / 0.773 / 0.872 | 1.000 | 0.773 |
| Split LLM | Privacy | 8/55/2/2 | 0.940 | 0.800 / 0.800 / 0.800 | 0.838 | 0.400 |
| Hybrid replay | Agent abuse | 20/65/0/0 | 1.000 | 1.000 / 1.000 / 1.000 | 1.000 | 1.000 |
| Hybrid replay | Customer abuse | 18/63/0/4 | 0.953 | 1.000 / 0.818 / 0.900 | 1.000 | 0.818 |
| Hybrid replay | Privacy | 13/55/2/2 | 0.944 | 0.867 / 0.867 / 0.867 | 0.900 | 0.650 |

All full counts/support and common-success comparisons are exported in results/public/phase10_completion_final.json. Common-success subset sizes: agent_profanity:85, customer_profanity:85, privacy_violation:67. Subset results are selection-biased and do not replace full-denominator results.

## Hosted LLM experiment and failures

Development compared Groq openai/gpt-oss-20b with OpenRouter openai/gpt-4.1-mini, then combined versus split tasks on identical development cases. Split extraction gives separate profanity and privacy requests; an additional verification/disclosure split was not pursued because the two-task candidate already reduced responsibilities and further requests increase cost/latency. Python derives final privacy chronology and supporting timestamps; exact quotes, roles and acceptance spans remain validated. One feedback retry is bounded; no substantive evidence check was relaxed. Original development artifacts retain provider/rate-limit failures.

Final OpenRouter GPT-4.1 Mini strict structured-output smoke:55 observed tokens,1667.47ms, estimated USD0.0000292. The historical embedded smoke field is retained in prior artifacts and is superseded by this separately saved genuine smoke. Evaluation profanity validated 85/85 first/final attempts. Privacy first-attempt 73/85; final 74/85 (87.1%), 12 validation retries, 11 final validation failures and 0 provider failures. Binary privacy scores 67/80: 2 abstentions and 11 unavailable. Eight of 20 reference positives were detected (40% end-to-end), despite 80% conditional recall. The five ambiguous references are reported separately and excluded from binary denominators. Attempt codes: {"PRIVACY_RESULT_ACCEPTANCE_TEXT_INVALID": 21, "EVENT_QUOTE_OR_ROLE_INVALID": 2}.

Evaluation usage:71,950 input+7,086 output=79,036 tokens; estimated USD0.0401176 at USD0.40/1M input and1.60/1M output. This excludes development and smoke costs; usage is observed, prices are assumptions checked against the provider listing. Evidence correctness means exact quote/reference/role validation, not independent semantic adjudication. Missed customer abuse and missed/invalid privacy events remain negative findings. No new original-dataset LLM results exist.

## Operational measurements

| Engine | Calls timed | Median ms | p95 ms | Cold load ms |
|---|---|---|---|---|
| v3 regex | 125 | 0.085 | 0.234 | NA |
| Phase8 regex | 125 | 0.056 | 0.185 | NA |
| v3 TF-IDF | 125 | 12.818 | 24.841 | NA |
| Detoxify selected .50 | 125 | 110.056 | 152.294 | NA |
| MiniLM embedding | 125 | 81.816 | 172.893 | NA |
| NLI privacy | 125 | 549.238 | 2007.477 | 757.384 |
| split LLM profanity | 85 | 1447.176 | 1835.163 | NA |
| split LLM privacy | 85 | 1430.410 | 9439.656 | NA |

Local benchmark timings include 40 development+85 evaluation calls, one pass on this CPU. NLI working set 786.6MiB, process peak 924.7MiB, private commit 2127.1MiB after model loading. These are process measurements, not model-only allocation. NLI cold load 757.38ms uses cached weights, not download time. Detoxify checkpoint 438,021,897 bytes; separate Detoxify cold-only latency was not isolated. Recorded split retry-case latencies double-count elapsed time when validation throws after provider completion. They are conservative recorded values, not unbiased wall times; the application copy fixes accounting without rerunning or editing frozen predictions. Full-corpus serial throughput and first selected-ML call are separately measured in phase10_full_corpus_summary_v2.json.

## Final selection, app and production judgment

Recommended experimental profanity engine: local Detoxify toxicity 0.5 with Phase8 regex as transparent standalone alternative. Recommended genuine ML privacy candidate: local NLI for higher positive recall, with human review because 11 false positives prevent autonomous use. Privacy rules are a lower-cost triage baseline; split OpenRouter is a permitted synthetic semantic-assistance candidate, not a production replacement with 40% end-to-end privacy positive detection. Fresh independently reviewed data is required.

Streamlit exposes Compare selected Phase 10 plus explicit selected-ML and split-LLM options, retaining original baseline comparison. Selected ML uses local Detoxify+NLI and never silently falls back. The configured provider/model is displayed and never automatically switched. To reproduce the selected hosted configuration explicitly set OpenRouter and GPT-4.1 Mini; Groq remains a supported configurable transport. Optional hybrid was separately replayed on saved real model outputs: consensus between rules and ML bypasses the LLM; disagreement/nonbinary outcomes escalate. Invalid escalation requires human review. Evaluation privacy TP13/TN55/FP2/FN2, 8 abstentions on 80 binary cases,65% end-to-end positive detection. There are 10 unresolved calls including ambiguous references. This is prediction replay, not a new live routed latency/cost experiment; no standalone method is replaced.

Native Python deployment is supported; Docker is optional. Public pretrained weights may be provisioned from official sources separately; private TF-IDF/embedding joblibs stay excluded and require owner distribution approval. No original calls, learned private vocabulary, credentials or private Call ID findings enter the public package. Full-corpus private lists are operational findings, not additional holdout accuracy. Repository source is published at https://github.com/HChandramania/fatakpay-assignment (private visibility preserved). The deployed Streamlit URL remains unverified.

## References and limitations

Official model/license: https://huggingface.co/cross-encoder/nli-deberta-v3-small and https://huggingface.co/unitary/toxic-bert . Provider/rates: https://openrouter.ai/openai/gpt-4.1-mini . The original real holdout has owner-AI-assisted labels, evolved rubric compatibility limits and previously exposed results. Original real and synthetic results are separate; synthetic expectations do not establish customer-domain accuracy. English pretrained models, small authored scenarios, false positives, provider validation failures and no independent semantic evidence review limit production claims.

## Previously exposed original exploratory holdout

20 frozen calls, owner AI-assisted reference labels. Agent5+/15-, Customer0+/20-, Privacy3+/17-. This is not a new blind benchmark. Rubric evolved during annotation; five stored test triples lack acceptance recognized under v3. No Phase10 threshold or model selection used these cases. No private LLM inference is authorized.

| Method | Endpoint | TP/TN/FP/FN | Accuracy | P / R / F1 | Scored / eligible |
|---|---|---|---|---|---|
| rules | Agent abuse | 5/15/0/0 | 1.000 | 1.000 / 1.000 / 1.000 | 20 / 20 |
| rules | Customer abuse | 0/20/0/0 | 1.000 | NA / NA / NA | 20 / 20 |
| rules | Privacy | 3/12/0/0 | 1.000 | 1.000 / 1.000 / 1.000 | 15 / 20 |
| ml | Agent abuse | 0/15/0/5 | 0.750 | NA / 0.000 / 0.000 | 20 / 20 |
| ml | Customer abuse | 0/20/0/0 | 1.000 | NA / NA / NA | 20 / 20 |
| ml | Privacy | 0/0/0/3 | 0.000 | NA / 0.000 / 0.000 | 3 / 20 |
| llm | Agent abuse | 0/0/0/0 | NA | NA / NA / NA | 0 / 20 |
| llm | Customer abuse | 0/0/0/0 | NA | NA / NA / NA | 0 / 20 |
| llm | Privacy | 0/0/0/0 | NA | NA / NA / NA | 0 / 20 |

Additional final connectivity smoke actually executed on 2026-12-08: ok, 55 tokens, 1667.468ms, estimated USD2.92e-05. Synthetic status-only payload; no conversations.


## Development-only LLM selection detail

On the same40 development calls, combined Groq20b scored60% of endpoints and detected1/10
privacy positives end to end. Combined OpenRouter GPT-4.1 Mini scored92.5% and detected6/10
privacy positives. Split OpenRouter scored100% of profanity endpoints; privacy binary coverage
was90% with6/10 positives detected. Splitting therefore did not improve development privacy
coverage or end-to-end positive detection over combined OpenRouter. It was retained for
independent task failure handling and profanity coverage, with the additional request cost
explicit. Neither frozen85-case outcomes nor exposed real test calls selected the configuration.
No further candidate or prompt optimization followed frozen evaluation exposure.


## Failure attribution and regression verification

The original25 synthetic records contain16 validated calls,2 provider-generation failures,
3 rate limits and4 output-validation failures. Development combined Groq has24 validated,
12 rate limits,1 generation failure and3 validation failures; combined OpenRouter has37
validated and3 validation failures. The final split evaluation has no provider failures,
11 rejected privacy outputs and85 validated profanity outputs. Thus provider reliability
improved for this measured synthetic run, while privacy grounding remains a separate issue.
Rejected split response bodies were not retained, so acceptance-text error codes alone cannot
establish whether each rejection was a linguistic interpretation error, wrong acceptance kind,
overlong quote or an overly restrictive validator. No invented per-case root-cause taxonomy
or independently adjudicated evidence accuracy is claimed. Future diagnostics should retain
permitted synthetic rejected bodies; no new open-ended tuning is initiated here.

Earlier regression after runtime/availability messaging corrections:214 passed,0 failed/skipped
in53.62s. Clean public-only native Streamlit staging passed with explicit missing-model and
missing-consent handling. Model providers are mocked in UI tests; genuine inference is measured
separately above. No connected browser screenshot or public deployment verification is claimed.


## Model preparation and production boundary

The frozen v3 TF-IDF baseline learned logistic classifiers from80 weakly annotated development
calls with event-specific eligibility, word1-2/character3-5 TF-IDF, grouped development selection
and fixed threshold0.5; held-out calls never fit its vocabulary. Its poor positive profanity
recall remains reported. Phase8 MiniLM logistic classifiers remain a negative comparator.
Phase10 does not fine-tune pretrained weights: Detoxify task thresholds/signal profiles and
NLI event thresholds are calibrated exclusively on the40 synthetic development calls.
No event-level independently reviewed gold spans were authored for this new benchmark;
therefore semantic event precision/recall and independent semantic evidence correctness are
unavailable. Structural grounding counts cannot fill that gap. These limitations also apply
to the small, previously exposed owner-AI-assisted original holdout.

No candidate is certified production-ready for autonomous compliance decisions. For a guarded
QA workflow, use fast auditable rules and high-confidence profanity alerts with human review;
NLI can widen privacy review recall at the observed false-positive cost. Preserve unresolved
status, avoid customer-level adverse decisions from these scores, collect fresh independent
labels and monitor drift. Scaling needs CPU worker/resource budgeting, explicit hosted quotas,
provider-retention review, versioned model/prompt releases and measured load tests. Those load
tests and service SLAs were not executed. Local compute is not financially free merely because
no per-token bill exists. LLM costs include observed usage only, not an asserted total invoice.


## Completed private full-corpus export and operational limits

All100 source-hash-validated calls have complete private positive/negative/ambiguous/unavailable
Call ID lists and evidence for v3 Regex, Phase8 Regex, v3 TF-IDF, Phase8 embedding, selected ML,
selected Detoxify and selected NLI views. LLM remains explicitly unavailable for all100 calls
because private external processing is unauthorized. Every method/endpoint state list partitions
all100 IDs; selected combined and standalone NLI privacy labels agree. Files remain private at
results/private/phase10_full_corpus_final.json; only aggregate counts/timing are public in
results/public/phase10_full_corpus_summary_v2.json. No accuracy is inferred from this export.

Selected ML operational predictions: Agent15 positive/85 negative, Customer15/85, Privacy91
positive/3 negative/6 ambiguous. The91% privacy alert rate is a strong domain over-alerting
concern; it is not observed violation prevalence or new gold-label accuracy. No threshold was
changed in response. Synthetic NLI recall is not evidence of reliable real-corpus compliance.

Full-corpus observed selected-ML median8430.99ms,p95=16876.06ms; first call including model
load9216.25ms. Two recorded multi-minute/hour timing outliers (2628423.78ms and10819688.39ms)
make the all-inclusive serial throughput0.006975 calls/s unrepresentative of warmed inference.
Their exact scheduler/suspension cause was not established, and they were not silently deleted.
The public summary retains all-inclusive measurements. Regex median0.363ms,p95=1.007ms;
TF-IDF26.27/82.63ms; embedding453.62/1347.11ms. Isolated selected component timings cover only
the first10 calls (Detoxify448.18/940.01ms; NLI5380.53/8113.18ms); later standalone views reuse
the same genuine component results with null component latency. End-process working set778.8MiB,
peak1285.4MiB,private commit1768.5MiB are observations of this combined process, not model-only
allocation. Resumed execution/host contention make these operational observations, not an SLA.

Final Cloud-entrypoint regression:216 passed,0 failed/skipped in34.15s. Public model setup is
explicitly enabled only by an operator setting. No private artifact is downloaded or published.
The owner selected Streamlit Community Cloud and supplied HChandramania/fatakpay-assignment.
Network-enabled GitHub authentication resolved the earlier restricted-context access failure;
the target repository was private and empty before publication. Its private visibility is preserved. Streamlit publication
still requires authenticated Cloud deployment and an actual hosted health/inference smoke test.


## Submission verdict and publication

The audited source is published on main at https://github.com/HChandramania/fatakpay-assignment .
Private repository visibility is preserved; the owner must grant evaluator access or explicitly
change visibility. No customer data, fitted private model, credential or private evaluation
row was published. Git attributes preserve PDF/ZIP and frozen policy bytes across platforms.

All six standalone method/task implementations, balanced synthetic evaluation, full100-call
local findings, model setup, Streamlit code and technical PDF are delivered. Original-dataset
LLM findings remain incomplete without explicit processing authorization. The owner selected
Streamlit Community Cloud, but no browser surface is connected and opening the in-app browser
was explicitly unavailable. Therefore a deployed application URL and hosted resource/inference
smoke are incomplete, not fabricated. Use repository main with cloud_app.py and the documented
platform secrets/provisioning setting to finish the deployment when Cloud access is available.
No production-readiness or independent blind-benchmark claim is made.

Final full submission regression:216 passed,0 failed/skipped in18.18s after all application changes.


## Final reproducibility verification

Workspace regression:216 passed,0 failed/skipped in25.37s. A separate source-only checkout,
with no private corpus, credentials or fitted models, passed216 tests in25.50s using the
existing dependency environment (not a fresh OS/package installation). Initial source-only
runs exposed a missing pytest scratch parent and two UI assertions assuming private weights;
these were corrected without changing inference. One concurrent workspace run had215 passes
and a Windows10053 loopback socket abort in the historical annotation UI test; the subsequent
serial full run passed. All these actual outcomes are retained in private logs.

On the five separately excluded ambiguous privacy references, Phase8 Regex returned3 ambiguous
and2 absent; NLI returned0 ambiguous (3 present/2 absent); split LLM returned2 ambiguous,
2 present and1 absent. These are authored-reference agreement counts, not independent human
adjudication. NLI's failure to retain ambiguity on this subset materially limits production use.

The final private export is results/private/phase10_full_corpus_final.json. It derives from
the preserved v2 export by clearing evidence/events for unsupported standalone component
endpoints only. All classifications and per-state Call ID lists remain identical; no inference,
annotation or threshold changed. Component outputs are never represented as another method.
