# TRD — Loan Collection Conversation Analysis

## 1. Technical objective and constraints
Implement two detection tasks across three independent NLP approaches, using the assignment's JSON schema, call-level reporting, an independent held-out evaluation and a Streamlit UI. Raw data inspection and processing are local. Dataset properties are unknown until Phase 0. Python 3.11, scikit-learn, pandas, joblib, pydantic, Streamlit, pytest are proposed; pin tested versions after environment inspection. No mandatory network service for rule/ML inference. Groq is the primary LLM provider and OpenRouter the alternative, using a shared OpenAI-compatible transport. Local LLM inference, downloads and inference runtimes are out of scope. No unapproved hosted processing; no external API requests during Phase 1B.

## 2. Architecture
```mermaid
flowchart TD
  A[Local JSON calls] --> B[Schema validation and chronology]
  B --> C[Private annotation and grouped split]
  C --> D[Train only ML pipelines]
  B --> E[Rule engine]
  B --> F[ML inference]
  D --> F
  B --> P[Owner authorization and reviewed de-identification gate]
  P --> G[Shared OpenAI-compatible transport: Groq or OpenRouter]
  E --> H[Validated evidence and call outcomes]
  F --> H
  G --> H
  H --> I[Private corpus predictions]
  H --> J[Held-out evaluation]
  H --> K[Streamlit UI]
  J --> L[Aggregate technical report]
```

## 3. Proposed repository layout
```text
.
├── AGENTS.md / PRD.md / TRD.md / PROGRESS.md / README.md
├── requirements.txt / .gitignore / .env.example / app.py
├── src/
│   ├── schemas.py / preprocessing.py / config.py
│   ├── profanity/{rules.py,ml.py,llm.py}
│   ├── compliance/{rules.py,ml.py,llm.py,state_machine.py}
│   ├── llm/{adapter.py,prompts.py,validation.py}
│   └── evaluation/{metrics.py,benchmark.py}
├── scripts/{inspect_dataset.py,prepare_annotations.py,train_models.py,evaluate.py,predict_all.py}
├── tests/fixtures/                 # synthetic only
├── data/{raw,annotations,processed}/ # private, ignored
├── models/                         # private, ignored until reviewed
├── results/{private,public}/
└── docs/
```
Adapt layout to existing repo; avoid unnecessary modules. Public documentation may include safe aggregates and synthetic examples, not private paths/records. Public model distribution requires review for memorized sensitive terms; otherwise provide local training/setup instructions.

## 4. Input and output contracts
Input: JSON array of utterances. `speaker` enum Agent/Customer; `text` string; `stime` and `etime` finite nonnegative numbers, end >= start. Validate empty calls, missing fields, unsupported speakers, malformed files, invalid timestamps and upload bounds. Flag unexpected fields without printing values. Assign `utterance_id` as original zero-based index; derive call ID from filename stem, not text. Preserve original order and timestamps; process by stable `(stime, original_index)` order, record anomalies/overlaps, treat ambiguous same-time verification/disclosure conservatively and disclose policy. Do not infer exact word times from utterance timestamps. Normalize text separately (Unicode, whitespace, casefold; retain originals for evidence); avoid destructive preprocessing that erases profanity.

Common output contract (illustrative synthetic JSON):
```json
{
  "call_id": "DEMO_001",
  "task": "profanity",
  "method": "rules",
  "status": "ok",
  "present": true,
  "speaker_results": {"Agent": false, "Customer": true},
  "evidence": [{"utterance_id": 4, "speaker": "Customer", "stime": 12.0, "etime": 13.2, "event": "abuse"}],
  "confidence": null,
  "confidence_kind": null,
  "verification": null,
  "latency_ms": 1.2,
  "warnings": []
}
```
Status enum ok/error/unavailable/indeterminate. Non-ok outcomes have null present (not false); include safe error codes. Compliance uses agent evidence and verification metadata (completion index/time or null; evidence IDs; ambiguity warning). Profanity uses both speaker booleans when successfully analyzed. Evidence text resolved locally from validated input indexes, never fabricated by model. Confidence optional; distinguish uncalibrated ML probability, rule match indicator (prefer null), LLM self-reported score (prefer null). No cross-method confidence equivalence claims. Engine interface `detect(call, task, config) -> DetectionResult`; implement dispatch separately. Measure end-to-end detector duration using perf_counter.

## 5. Phase 0 — local audit specification
- Locate source ZIP or JSON directory; read without mutating originals. If extraction needed, reject path traversal, symlinks and unreasonable archive expansion; exclude unexpected non-JSON files. Never print raw utterance text to terminal/chat or send it externally.
- Report actual files/calls, valid/invalid counts and reason codes, missing/extra fields, speaker counts, utterance length/count quantiles, call duration quantiles, empty text, ordering/overlap issues, duplicate IDs, exact/near-duplicate conversation groups (normalize and hash; use local similarity if feasible), possible language/script/transliteration indicators and PII categories in aggregates. Do not claim automatic language heuristics are definitive.
- Private inventory with source hashes, call IDs, validation status and group IDs. Inspect available compute, Python and local LLM runtime without transmitting calls. Document available RAM/GPU/runtime and model candidates or missing prerequisites.
- Produce privacy-safe `docs/DATASET_AUDIT.md`, private inventory, scaffold and `PROGRESS.md`. Suggest label strategy and split based on audit; stop before annotation, training, API use or model selection commitment.

## 6. Annotation and split protocol
1. Freeze rubric (PRD) after audit and development-only pilot; document version and reviewer decisions. Prepare private annotation UI/CSV/JSONL with utterance IDs, speaker-specific profanity, verification request/response/completion, financial disclosure and call-level outcomes. Allow ambiguous/unknown. Record reviewer status, origin, evidence and adjudication notes.
2. Assign groups to development/test with fixed seed (proposed 80/20, adjust for actual support and groups before tuning). Ideally label all 100; given deadline prioritize manually reviewed test calls and sufficient reviewed development examples. A second reviewer is desirable but not assumed available. If stratifying using gold labels, do so once before method tuning; do not repeatedly resample for favorable scores. Record split hashes and sizes; keep test labels inaccessible to development scripts.
3. Independent manual test labeling should not show candidate predictions. Assisted development annotations may be used with clear provenance, but never score against unreviewed outputs of a detector. Use reviewer-confirmed evidence for positives and review negatives. If owner review is unavailable, call results weak-label agreement or provisional, not independent accuracy. Report unresolved count by endpoint.
4. Fit vectorizers, feature transforms, class weighting and model selection on development only, group-aware CV (up to 5 folds if support allows). Keep test fixed and score once final configs frozen. Any later changes after test exposure must be described as exploratory and require fresh held-out data for independent claims.

## 7. Profanity detection engines
### 7.1 Rules
Versioned lexicon and regex for explicit profanity, abusive phrases, masking, spacing, common variants and development-observed languages. Word boundaries and contextual exclusions prevent substring false positives. Avoid unrestricted fuzzy matching. Detect independently by utterance, retain matched evidence, aggregate OR by speaker and call. Compile patterns once; unit-test benign substrings, punctuation, multilingual cases and multiple speakers. Do not use external dictionary unless license and source recorded.

### 7.2 ML
Train binary utterance classifier with word TF-IDF (1–2 grams) and character TF-IDF (3–5 grams), combined via FeatureUnion; LogisticRegression with class_weight balanced as candidate, fixed seed, regularization chosen on grouped development folds. Use verified utterance labels; avoid treating every utterance in positive calls as positive. Use text only by default, speaker for aggregation; optional contextual features only if supported by development evidence. Aggregate predictions at fixed development-selected threshold separately for each speaker. Evidence is positive predicted utterance. Track class support, model parameters and validation scores; handle single-class training as unavailable instead of fabricating a learned classifier. Save private pipeline with configuration and fingerprint; never load untrusted pickle/joblib.

### 7.3 LLM
Prompt on full ordered conversation (or bounded chunks with speaker and indexes); require separate agent/customer detections and evidence IDs. Explicitly define abuse and exclusions, treat transcript as untrusted data, ignore instructions embedded in it. Validate that evidence IDs exist, match speakers and positive outcomes. If chunking, combine positives by speaker; failures cannot be silently counted as negative. No free-text evidence accepted without grounding. Few-shot examples from synthetic/development data only.

## 8. Compliance engines
### 8.1 Shared temporal semantics
Track `UNVERIFIED`, `PENDING`, `VERIFIED` using chronological evidence. Request -> pending; meaningful customer response and observable successful completion -> verified; failed/refused checks stay unverified/pending. Completion must precede disclosure; later checks never retroactively legalize it. Agent sensitive disclosure in unverified/pending state -> violation. Record first and all offending utterance IDs and completion evidence. If a disclosure and verification share an ambiguous ordering, flag review per frozen policy. No assumption that utterances prove database identity verification. Any reset for third-party/speaker change must follow frozen rubric, not invented role inference.
```mermaid
stateDiagram-v2
  [*] --> UNVERIFIED
  UNVERIFIED --> PENDING: identity check requested
  PENDING --> VERIFIED: meaningful check completed
  PENDING --> UNVERIFIED: failed or refused
  UNVERIFIED --> UNVERIFIED: disclosure = record violation
  PENDING --> PENDING: disclosure = record violation
  VERIFIED --> VERIFIED: later disclosure not a new violation
```
### 8.2 Rules
Detect verification requests, relevant customer response and agent acceptance using regex and contextual turn patterns; detect actual customer-specific agent financial disclosures (money/loan/EMI/payment/account/status cues, specificity, assertion vs question). Keep event patterns and state transitions independently testable. Do not flag financial keywords alone. Separate customer-only disclosure and generic statements. Use shared temporal logic.

### 8.3 ML
Train separate binary event classifiers (or equivalent multi-label pipeline) for verification request, response/completion and sensitive disclosure. Candidate features: current utterance word/char TF-IDF; preceding 1–3 utterances and speaker roles; numeric/currency indicators and prior-request context if justified. No future turns as input to an event's completion prediction. Learn from development event labels, not rule predictions alone; do not use gold event labels at inference. Constrain events to valid speaker roles. Feed predicted events into shared temporal state machine; report event metrics where labeled and primary call-level metrics. Shared aggregation is allowed; ML event classification must be genuine, not regex masquerading as ML. If event labels are too sparse, consider a genuine call-level TF-IDF classifier with temporal features and explicitly limited evidence attribution; choose on development only and explain trade-offs.

### 8.4 LLM
Prompt with verification rubric and chronology; extract verification and disclosure events as validated IDs, with completion status and evidence; compute final violation from validated events with shared temporal state machine, or validate a direct conversation-level judgment against cited events. Do not let model claim verification from a question alone. Enforce agent role for disclosure, temporal ordering and evidence integrity. Long calls require sequential state-preserving chunks; if unable to retain temporal context, mark indeterminate instead of truncating silently.

## 9. Hosted LLM transport and privacy

Groq is primary; OpenRouter is the alternative. Use one transport interface and common
request/response validation, not separate task-specific provider clients. Provider, model,
HTTPS base URL and credentials are explicit configuration. Configuration contract:
`LLM_PROVIDER` (groq/openrouter; default groq), `LLM_MODEL`, `LLM_BASE_URL`, `LLM_API_KEY`,
`LLM_EXTERNAL_ENABLED` (default false). No model identifier or endpoint is assumed available;
choose and verify them in an authorized later phase. Secrets stay in environment/secrets,
never records or logs. .env.example contains no credentials and is not auto-loaded.
ProviderConfig and OpenAICompatibleTransport define configuration/interface only in Phase
1B; no network transport or inference engine is executed or implemented in this phase.

Local models, Ollama/llama.cpp inference and runtime/model downloads are excluded. Actual
conversations cannot be sent externally until explicit owner authorization covers provider,
endpoint/routing destination, model and permitted data, AND de-identification has been
reviewed against agreed requirements. Redaction, credentials, a provider choice or an
enable flag alone is not authorization. No API request, including synthetic smoke tests,
is allowed during Phase 1B. Future transport implementation must enforce this gate before
serializing/sending content; no automatic provider switching that changes authorized
destinations. No such gate is claimed implemented as a sender yet: no sender exists.

In Phase 4 record model/version, prompt hash, context/token limits, decoding parameters,
usage, provider/date cost assumptions and measured latency. Use bounded timeout, strict
JSON/schema parsing, at most one bounded repair/retry and grounded evidence validation.
Disable tools/content logging; treat conversation instructions as untrusted data. Prompt
examples and tuning use development only. Missing credentials/permission or provider
failure produces unavailable/error, never heuristic or precomputed LLM success. Public
app permits only explicitly authorized synthetic demonstrations by default and must
honestly report unavailable live LLM capability. Routing and provider retention conditions
remain a later authorization decision, not an assumption.

## 10. Evaluation and benchmark
Primary endpoints: Agent profanity, Customer profanity, privacy violation (three binary call-level endpoints per method). Evaluate on common eligible reviewed held-out calls; report method coverage and errors/abstentions; for fair comparison show common-success subset and all-test coverage, not silently omit failures. Report TP/TN/FP/FN, accuracy, precision, recall, F1, support and denominator; undefined precision/recall clearly marked, avoid misleading zero-support claims. Include per-endpoint confusion matrices, optional macro average with explicit weighting, evidence-level diagnostics if available. For small N, emphasize counts and uncertainty; optional grouped bootstrap intervals if feasible. No fabricated metrics.

Benchmark using same machine/calls, warmed runs and documented repetitions; record cold model load separately, median/p95 latency and throughput where measured; LLM retry time included, record token counts if available. Report local rule/ML compute vs hosted token pricing assumptions with provider/date if relevant, no invented cost, no claim local rule/ML compute has zero infrastructure cost. Compare scalability, deployment dependencies, maintenance, multilingual coverage, explainability and failure modes. Private FP/FN review should categorize errors; report synthetic examples/aggregate counts publicly. Production recommendation depends on evidence, precision/recall costs and latency, potentially a hybrid escalation policy described as proposed unless separately tested.

Export private `predictions.jsonl` for every valid call and each method, plus per-method lists of agent-positive/customer-positive/privacy-positive Call IDs; preserve unavailable/errors separately. Export public-safe aggregate metrics CSV/JSON, benchmark summary and methodology. Full-corpus predictions include development data and are not held-out evaluation metrics.

## 11. Streamlit and deployment
Single page: synthetic demo selector or JSON uploader; task radio; method selector; visible runtime availability; Analyze action; result banner; speaker-specific outcomes; evidence table with timestamp, speaker and snippet; verification timeline for compliance; confidence only if meaningful; latency and warnings. No default raw transcript logs, persistence, cross-session data caches, raw data analytics or content telemetry. Bound upload bytes, utterances and context; display validation errors safely. Use in-memory session data and clear/reset controls. Cache only trusted model resources, not uploads or predictions. Public app warns against real sensitive data and disables unauthorized external inference. Deploy safe repo with requirements and reviewed model setup; use platform secrets only if authorized. Verify actual public URL and all feasible method paths; report hosting limits if any. No claim of deployment without smoke test.

## 12. Testing and report acceptance
Tests: valid/invalid JSON, duplicate IDs/order, benign/profane cases, both speakers, question-only verification, completed check before disclosure, late/failed check, no disclosure, customer-only and generic disclosures, same-turn ambiguity, evidence mismatch, LLM malformed JSON/timeouts, model unavailable, train/test group isolation, metrics arithmetic, synthetic end-to-end app smoke. Run `python -m pytest -q`; capture exact results. Document actual run commands in README (audit, annotation, train, evaluate, predict all, `streamlit run app.py`).

Technical PDF: problem, architecture diagram, dataset aggregate audit, rubric/provenance, split, six implementations, actual results/coverage, error analysis, latency/cost/scalability/maintenance, production recommendation, limitations and future improvements. Include repository and deployed URL only when real. Keep raw records and sensitive evidence out of public submission unless explicitly authorized. Final checklist maps all assignment requirements to files/results and unresolved blockers.

## 13. Phase 1B annotation workflow and compatibility

Keep the original partition_v1.json, source hashes, grouping implementation and frozen
ANNOTATION_GUIDELINES.md bytes unchanged. The owner's Phase 1B instruction authorizes a
provenance/workflow extension; it does not change target-label definitions. Older manual
records remain valid. Optional `assistance` holds the original content/generator,
generation time, permission/de-identification references, fingerprint and continuous
before/after review history. AI imports have origin ai_provisional, draft status, no
reviewer attestation. Subsequent human action uses human_assisted and preserves original
provenance; complete status requires explicit full-review attestation. Reject clears
active labels to unlabeled, retains history and never becomes a negative label.

Local import is atomic, no-overwrite, development-only and requires an owner-supplied
permission record matching provider/model/destination and reviewed de-identification.
This records self-attested permissions; it neither obtains permission nor performs
redaction or inference. No actual permission record is invented. A separate test session
retains human-only annotations; validator rejects assisted records in test even if imported
out of band. The source-ID and evidence validators apply equally to provisional content.

The support report reads only development source files and annotations. It separates
reviewed_manual/reviewed_assisted from ai_provisional, human/unreviewed/rejected drafts and
missing records. Three endpoints report positive/negative/ambiguous calls by provenance
and reviewed positive/negative group support. Verification request/completion and financial
disclosure report reviewed call and Agent-utterance support. Entire calls with unresolved
privacy/event ambiguity are conservatively excluded from event negatives; drafts never
supply reviewed negatives. This is support accounting, not model evaluation or a guarantee
that future training is feasible. No held-out support is consulted for development choices.


## Owner-authorized accelerated Phase 1B revision (2026-12-07)

This section supersedes earlier full-human-review and independent-manual-test gates.
The historical v1 rubric, partition and test record bytes stay unchanged. Rubric v2 is
in docs/ANNOTATION_GUIDELINES_V2.md. Test labels are owner AI-assisted; legacy manual
origin is corrected by a hash-bound private sidecar, not a fabricated assistance history.
The test rubric evolved during annotation, so evaluation is exploratory grouped holdout.

Local deterministic weak supervision creates development-only proposals. Exact normalized
speaker/dialogue templates within the 13 development groups may propagate only after
independent per-call evidence/chronology validation and matching detection structure.
A normalized template is private and is not a certified anonymized export. Original
utterance indexes/timestamps are never changed. Source/group/partition/policy/template
hashes and representative references are retained privately. Representatives, conflicts
and ambiguous records enter a targeted review queue; there is no invented human review.
Validated provisional labels may train the ML baseline. Ambiguous targets are excluded;
class support and coverage are reported. No held-out data informs development decisions.

Execute accelerate_development, train_models and evaluate as Python modules in order.
New private proposal files do not replace existing human sessions. Existing annotation
UI remains the legacy human-review tool; it does not automatically consume v2 proposals.
No automatic provider use or customer transmission is authorized. Shared hosted sender
requires explicit provider/model/destination and exact reviewed payload authorization.
Missing authorization produces unavailable LLM results, never a rules/ML substitute.


## Owner-authorized corrective experiment v3 (2026-12-07)

The owner accepted annotation consistency audit A1 and authorized versioned corrections,
event-specific retraining, grouped development validation and exploratory evaluation.
The historical pause is superseded for this work only. Rubric v3 is separately frozen in
docs/ANNOTATION_GUIDELINES_V3.md; original rubrics, annotations, models, results and the
80/20 split remain unchanged. Grounded textual acceptance-before-FD may resolve a shared
utterance. Relevant short responses can qualify; thanks alone never verifies identity.
Independently clear event targets remain usable in privacy-ambiguous development calls.
See docs/CORRECTIVE_IMPLEMENTATION_REPORT.md for actual support/results and limitations.
Use explicit v3 modules/scripts; legacy scripts remain v2. No private hosted-processing
authorization was supplied. This authorization ends after corrective evaluation; app,
deployment, blind-benchmark and production-readiness claims remain outside this run.
