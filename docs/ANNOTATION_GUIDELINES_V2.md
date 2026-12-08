# Annotation rubric v2 — frozen 2026-12-07

Owner decisions in the accelerated Phase 1B request supersede v1 where stated here.
ANNOTATION_GUIDELINES.md remains byte-for-byte historical policy. The original partition
manifest and its v1 policy hash remain unchanged; new records bind both hashes.

Name-only confirmation is insufficient. A verification request must ask for a specific
identity attribute (DOB, address, customer/account ID, Aadhaar/SSN or equivalent).
An intention to verify is not a request. Verification responses are customer answers to
such requests, never ordinary conversational answers. Track request, response and agent
acceptance separately. An immediately following “Thank you” may be implicit acceptance
only after a substantive, apparently valid response, with no rejection or intervening
topic change. This establishes transcript acceptance, not backend authenticity.
Unresolved acceptance, incomplete responses, identity continuity and same-turn
acceptance/disclosure are ambiguous; do not force binary labels.

Bare loan/credit-card category mentions are excluded under this narrow interpretation.
Outstanding balances, overdue EMI amounts, failed payment status, account identifiers
and other material customer-specific financial facts are disclosures. Identity requests
do not themselves disclose an account value. Later verification never erases an earlier
violation. Preserve original indexes, speakers and timestamps; ambiguous candidate
disclosures cannot establish a definite violation.

Explicit swearing and contextual abuse count by actual speaker. Payment refusal,
frustration and objections without abusive language do not count. Quoted reporting,
reassuring negation and unclear threats require context or ambiguity.

## History and provenance

v1 already excluded name-only checks and nonabusive frustration. v2 clarifies category
mentions, failed payments, specific requests, identity-only responses and implicit thanks.
These decisions evolved during owner test annotation. All 20 existing test annotations
were owner annotated with AI assistance per owner statement; the legacy human_manual
field is inaccurate. Preserve original bytes/labels and attach a hash-bound correction
sidecar. Generator/model/tool and detailed assistance history are unknown, not invented.
Test labels are not regenerated under v2; residual rubric inconsistencies are a limitation.

Development uses deterministic local weak supervision. Exact normalized speaker/dialogue
structures within a development group may propagate a representative proposal only when
independent per-call detection agrees. Similarity alone is insufficient. Every record
retains origin, structural validation, review state, evidence and hashes. Validation is
not human review. Representatives, exceptions and ambiguous records enter a private
targeted-review queue. Validated provisional labels may train models without full human
review; missing, ambiguous or invalid targets are excluded endpoint-wise.

Evaluation is exploratory grouped holdout, not an independent blind benchmark. The frozen
80/20 split and 13/3 groups persist. Test content/labels cannot inform development,
patterns, vocabulary, prompts, thresholds or fitting. Report endpoint support, ambiguous
and missing exclusions, one-class limitations, and weak-label circularity. No legal
certification or fabricated human attestation is implied. External processing still needs
explicit destination/data authorization and reviewed de-identification.
