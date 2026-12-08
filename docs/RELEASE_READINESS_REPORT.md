# Bounded release-readiness report

Date: 2026-12-07. One corrective LLM candidate and one independent verification run completed.
No further candidate changes or model/annotation optimization were made after verification.

## Failure diagnosis and correction

The original 2/12 result is preserved in llm_phase6_09.json. Ten rejected bodies were not
retained; their exact original causes cannot be recovered. One actual replay captured
those ten old synthetic development cases. These counts describe replay bodies, not a
claim to reconstruct the original ten responses:

| Actual primary replay cause | Count |
|---|---:|
| Overrestrictive role constraint on absent-result explanation context | 3 |
| Cosmetic acceptance-anchor span contains surrounding text | 1 |
| Incorrect acceptance kind, contextual thanks called explicit | 2 |
| Privacy classification contradicts selected events | 3 |
| Customer financial speech used as Agent evidence | 1 |
| Provider/transport errors on replay | 0 |
| JSON-schema errors on replay | 0 |
| Out-of-range evidence IDs or source timestamp errors | 0 |

The initial three-anchor error bucket was refined: only one was cosmetic; the other two
were genuine kind errors and remain invalid. A mechanical adapter check accepted 4 replay
bodies without changing their classifications and still rejected 6 substantive errors.

The release adapter removes redundant ambiguity bookkeeping and explanation-reference
fields from the provider schema. References derive from validated evidence; no positive
classification or event is invented. A uniquely grounded acceptance quote can be narrowed
to its single declared-kind phrase, with the same utterance and position. Wrong kind,
invented/nonunique quote, speaker mismatch, unsupported triple and wrong temporal decision
still fail the unchanged v3 validator. Specific safe error codes support one bounded retry.
Model classifications/positive evidence are never overwritten by regex/ML predictions.

## One independent exploratory verification

The release code, prompt/schema and 8 new cases were frozen before execution. All 8 were
attempted: **4 validated / 4 failed**. Failures: 2 provider generation failures, 1 rate
limit and 1 exhausted output-validation failure. The expected ambiguous case did not
validate. No subsequent candidate tuning was performed.

This is not a paired improvement estimate over the original 2/12; samples differ. On
validated subsets, accuracy/precision/recall/F1 are 1, but coverage is only 4/8 for abuse
and 4/7 binary privacy. All-three comparable subsets contain only 4 samples. See the
technical report and separate public release_verification.json for complete denominators.
No private conversations were transmitted.

Observed responses returned 14,901 input + 8,624 completion = 23,525 tokens; median request
latency 1,783.93 ms, maximum 6,929.46 ms. Observed-token estimate USD 0.00563781 excludes
the readiness smoke (230 tokens, USD 0.00005012). Requests without returned usage may
have unobserved billing, so this is not a total charge. Rates/source/date are in the report.

## App acceptance

Final regression: **181 passed, 0 failed/skipped in 13.27s**. AppTest executes synthetic
demo, valid/invalid upload, all three approach paths, side-by-side results, evidence and
timestamps, consent/reset, missing key/model, provider failure and ambiguous/unavailable
states. UI provider responses are mocked; genuine Groq verification is separately measured.
No connected browser was available for screenshot QA. Clean public-only staging and local
HTTP health passed. No model, annotation or prior evaluation bytes changed.

## Model and deployment audit

Both models/weak_tfidf_v2.joblib (506,941 bytes) and weak_tfidf_v3.joblib (867,045 bytes)
require owner approval before distribution. Only v3 is needed by the app. Both contain
learned vocabulary; v2 has 470 summed word features containing digits and v3 has 0, which
does not certify removal of names or rare private phrases. No learned terms or model bytes
are exported. The content audit checks public paths, known actual key values, PDF-extracted
text and record-level JSON fields; it is not exhaustive DLP or privacy certification.

Docker context is fail-closed, the container runs non-root and the approved ML model is
mounted read-only after hash verification. Keys/permissions/raw data stay outside images.
Without approved provisioning ML is explicitly Unavailable; this is not full public
three-engine parity. Docker daemon/config access was denied, so no container build was
claimed. A separate clean public-only Streamlit startup was actually executed and passed.

Exact deployment commands and variables are in DEPLOYMENT_READINESS.md. No source push,
public deployment, raw/model transfer or public URL is claimed. The source-only archive
and final technical PDF are prepared for owner submission. Public ML parity remains an
approval/provisioning blocker; low ML recall and LLM reliability preclude production claims.

Stop here: this is the final bounded phase, not the start of another optimization cycle.
