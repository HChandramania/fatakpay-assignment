# PRD — Loan Collection Conversation Analysis

## 1. Product objective
Build an evidence-grounded conversation analysis tool for debt collection quality assurance. Identify agent/customer profanity and agent disclosure of customer-specific financial information before identity verification, using and comparing three NLP methods per task. The hiring team is the primary evaluator; a QA analyst is the illustrative end user. The application is an analytical prototype, not an automated enforcement system.

## 2. Source and scope
Source: FatakPay AI Engineer Assignment – Loan Collection Conversation Analysis. Audited corpus: 100 valid calls / 790 utterances; frozen 80 development and 20 test calls across 16 similarity groups. Each file is one call, filename supplies Call ID, and content is an array of `{speaker, text, stime, etime}`. Speaker is Agent or Customer, timestamps in seconds. Preserve all valid calls; document invalid files rather than silently dropping them.

## 3. Functional requirements
| ID | Requirement | Acceptance criterion |
|---|---|---|
| F01 | Local dataset inspection | Audit counts, validity, lengths, language indicators, duplicates and sensitive-data risks without exporting content. |
| F02 | Profanity detection | Identify all agent-positive and customer-positive Call IDs separately for each method; both can be positive in one call. |
| F03 | Privacy/compliance | Identify all Call IDs with agent financial disclosure preceding identity verification, with supporting evidence and temporal context. |
| F04 | Rule engine | Genuine regex/pattern matching for both tasks. |
| F05 | ML engine | Genuine trained ML for both tasks; document features, training and evaluation. |
| F06 | LLM engine | Genuine model inference for both tasks; Groq primary / OpenRouter alternative via shared OpenAI-compatible transport; structured responses, evidence checks, configurable provider/model/base URL/credentials and documented cost/limitations. |
| F07 | Comparative evaluation | Common independent reviewed test labels; accuracy, precision, recall, F1, FP/FN, latency, cost, scalability and maintainability. |
| F08 | Streamlit | Upload one schema-compatible JSON; select task and method; run detection; show Present/Not Present, speaker where applicable, supporting snippets, timestamps and confidence if available. |
| F09 | Error handling | Invalid upload, unavailable model, context overflow and inference failure produce explicit errors, not negative detections. |
| F10 | Submission | GitHub source, Streamlit app, model files or setup instructions, requirements, README, technical PDF and deployed URL. Optional 3–5 minute video only after mandatory work. |

## 4. Product behavior
User uploads JSON or chooses a clearly labeled synthetic example; chooses task and method; runs analysis; sees call ID, result, evidence and method-specific score if available. For profanity show independent agent/customer outcomes and speaker-tagged evidence. For compliance show the offending agent disclosure and any observed verification event; distinguish no verification observed from verification later. For negative results show the absence of detected evidence, not a guarantee of safety. An unavailable or invalid run is visibly indeterminate/error. No invented evidence or confidence percentages.

## 5. Proposed annotation policy (freeze after local audit)
**Profanity:** explicit swear words, slurs and abusive/insulting language, including meaningful variants and multilingual/transliterated forms observed in development data. Do not treat ordinary frustration, a neutral request, or financial disagreement as abuse automatically. Decide quotation, negation, reclaimed language and ambiguity consistently; record examples from synthetic or authorized data. Track speaker and evidence utterances.

**Identity verification:** DOB, address, customer ID, account number, Aadhaar/SSN or equivalent are assignment examples. Require observable completion of a meaningful identity check, not just asking a question. A proposed conservative default is that a simple name-only greeting/confirmation is insufficient; finalize based on dataset and owner interpretation. An accepted response/acknowledgment supports completion but transcripts cannot establish backend authenticity. Track request, response and completion evidence. Mark ambiguous cases for review rather than guessing.

**Sensitive disclosure:** agent communication of customer-specific outstanding balance, loan amount, EMI, payment/account details, loan status or equivalent. Generic product explanations, generic payment requests without customer-specific details, and customer-only disclosures are not automatically violations. Explicitly document edge cases such as agent confirming customer-supplied information or disclosure and verification within one utterance. A disclosure before completed verification remains a violation even if verification follows.

**Gold data:** call-level endpoints `agent_profanity`, `customer_profanity`, `privacy_violation`; evidence indexes and event labels for training/analysis. Allow unknown during annotation, exclude unresolved labels endpoint-wise from scored evaluation and report exclusions. Keep independent reviewed test labels separate from development and weak labels.

## 6. Nonfunctional requirements
- Local-first privacy; no unapproved external transmission, no public raw data, no persistent upload storage by app design. Public deployment only for synthetic/de-identified authorized demonstrations, with warning and disabled external transmission.
- Reproducible split, feature extraction and training; versioned rubric, prompts, models and dependencies.
- Evidence traceability to original indexes and timestamps, consistent output across methods, explicit failure status.
- Usable single-page Streamlit interface with concise instructions, visible model availability, results and evidence. No authentication or multi-user persistence required by assignment.
- Reasonable CPU-friendly inference for regex/ML; measure actual latency rather than imposing arbitrary targets. Local LLM inference and local inference downloads/runtimes are out of scope. Hosted availability depends on approved provider/model configuration, credentials and permitted processing; model selection alone never authorizes external transmission.

## 7. Success and submission gates
All six method/task combinations implemented and tested; actual inference demonstrated where possible; all valid calls processed per available method; held-out metrics honestly reported with support and exclusions; private full-corpus findings retained locally; public-safe code and synthetic demo; deployed app checked; PDF includes architecture, design, methodology, results, comparative analysis, recommendations, limitations and future work. If any mandatory component cannot be executed, disclose it explicitly and do not present the assignment as fully complete.

## 8. Scope exclusions and prioritization
No audio transcription, real-time monitoring, legal compliance certification, dashboard platform, databases, RAG, agent orchestration, custom frontend or fine-tuning large models. Dataset labels, class balance, languages, hardware, hosting limits and external-LLM authorization remain pending. Groq is primary and OpenRouter the alternative; no hosted API may process actual calls until explicit owner destination/data authorization and reviewed de-identification requirements are satisfied. Prioritize truthful evaluation and working application over UI polish and optional video.

## Phase 1B annotation acceleration decision

The frozen rubric semantics, source hashes, 80/20 partition and all 16 groups remain
unchanged. Only development annotations may receive permitted AI-origin suggestions.
Imported suggestions are provisional, not gold. Record generator/tool/provider/model,
authorization and de-identification references, immutable original labels/evidence/events,
and each human correction/rejection/acceptance. Human review of an assisted record retains
human_assisted provenance, never human_manual. Acceptance requires full-call human review
including negatives. Held-out calls never receive suggestions. Development support reports
must distinguish reviewed manual/assisted support, provisional/draft counts, ambiguity and
incomplete coverage. No external API use is authorized in Phase 1B.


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
