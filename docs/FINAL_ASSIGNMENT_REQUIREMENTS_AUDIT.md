# Final assignment requirements audit - Phase 10

Date: 2026-12-08. Verdict: technically implemented and experimentally evaluated, but
submission remains conditional. A verified deployed Streamlit URL
and original-dataset LLM findings are incomplete. Do not claim full assignment acceptance.
Previous audit bytes are preserved under results/private/phase10_previous_docs.

| Requirement | Verdict | Concrete evidence / limitation |
|---|---|---|
| Standalone Regex profanity (Agent/Customer) | Pass | src/detection_phase8.py; balanced85-case evaluation |
| Standalone Regex privacy | Pass | grounded temporal rules; synthetic TP11/TN59/FP1/FN9 |
| Standalone ML profanity | Pass, experimental | selected Detoxify toxicity0.5; Agent TP19/FN1, Customer TP18/FN4 |
| Standalone ML privacy | Pass, experimental | local NLI TP18/TN49/FP11/FN2; no rule-event substitution |
| Standalone LLM profanity | Pass on synthetic only | split OpenRouter,85/85 valid; Customer5 false negatives |
| Standalone LLM privacy | Conditional | synthetic TP8/TN55/FP2/FN2;67/80 scored;11 validation failures,2 binary abstentions |
| Original-dataset LLM findings | Incomplete | no explicit private external processing authorization; no calls sent |
| Full-corpus positive/ambiguous/unavailable IDs | Private local export | phase10_full_corpus_final.json; verified100 complete per-method state partitions; no private external calls |
| Supporting evidence | Pass structurally | exact utterance/span/role checks and original timestamps; no independent semantic evidence review claimed |
| Frozen annotations and split | Preserved | original100 calls,80/20 partition, owner-AI-assisted test labels; no annotation changes |
| Stronger separate benchmark | Pass |40 development/85 evaluation; Agent20+/65-, Customer22+/63-, Privacy20+/60-/5 ambiguous |
| Metric arithmetic and denominators | Pass | direct confusion-count F1, conditional and end-to-end measures; undefined precision distinct from zero F1 |
| Common-success comparisons | Pass | phase10_completion_final.json; full denominators remain primary |
| Optional hybrid | Separate replay only | policy uses disagreement/nonbinary outcomes; privacy13 TP,2 FP,2 FN,8 abstentions; not live routed latency |
| JSON upload/task/method/side-by-side app | Pass in tests | baseline options retained; Compare selected Phase10 added; no frontend redesign |
| Selected model identity | Explicit | Phase8 Regex; local Detoxify original toxicity0.5+DeBERTa NLI; split LLM uses configured provider/model |
| Model setup instructions | Pass, host validation required | scripts.setup_final_models and native Python deployment instructions; caches provisioned before private inference |
| Private trained model distribution | Excluded | v2/v3 TF-IDF and Phase8 fitted embedding joblibs require owner approval; selected ML uses public pretrained weights |
| Credentials/privacy/public contents | Safeguarded | no keys/raw calls/private IDs/trained private weights in public package; consent is not private authorization |
| Regression/integration | Pass |216 passed in25.37s; source-only checkout216 passed in25.50s; actual Streamlit widget paths, validation/failure isolation and endpoint metrics |
| Technical report PDF | Versioned | output/pdf/technical_report_phase10.pdf; previous PDF retained |
| GitHub repository URL | Published, private | https://github.com/HChandramania/fatakpay-assignment on main; owner must provide evaluator access |
| Deployed Streamlit URL | Incomplete | native Python instructions prepared; Community Cloud selected; no connected browser, in-app browser unavailable; hosted smoke and actual URL pending |
| Optional video | Not produced | optional requirement |

## Operational and production judgment

NLI weights567,605,820 bytes plus Detoxify438,021,897 bytes and tokenizers/caches.
NLI benchmark working set786.6MiB, peak924.7MiB, private commit2127.1MiB. These are process
observations, not standalone allocation or a guaranteed hosting minimum. Allow4GiB or more
as a planning assumption and test the chosen host. Docker is optional, not a deployment gate.

LLM final connectivity smoke actually passed on2026-12-08 (55 tokens,1667.47ms,
USD0.0000292 estimated). Synthetic evaluation used79,036 observed tokens and an estimated
USD0.0401176, excluding development/smoke. Provider failures and substantive validator failures
are separated. Retry-case recorded experiment latency is conservatively overcounted; the
application copy corrects timing without changing frozen predictions or extraction prompts.

Recommended only as human-review triage. Detoxify generalization and NLI positive recall
are encouraging on authored synthetic expectations, but privacy false positives, rejected
LLM events, weak/assisted corpus labels and no fresh independent human benchmark prevent a
production-ready autonomous enforcement claim. Original real holdout results were previously
exposed and must remain exploratory. Do not combine synthetic and real accuracy claims.
