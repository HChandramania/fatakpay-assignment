# Annotation rubric v3

Frozen for corrective experiment v3 on 2026-12-07, after the owner accepted audit A1.
This version incorporates owner operational clarifications after original holdout results
were observed. It is exploratory. Preserve v1/v2, source hashes, all original annotations,
models/evaluations and the 80/20 partition (13/3 groups).

Name-only confirmation is insufficient. A qualifying request actually asks for DOB,
registered address/city, customer/account ID, Aadhaar/SSN or an equivalent substantive
identity factor. Stating an intention/need to verify is not a request. A response must
answer that attribute: short cities and identifiers can qualify; ordinary replies cannot.
Incomplete/uncertain answers remain event-ambiguous; refusal and clearly unrelated answers
do not establish verification. Do not infer backend truth.

Record request, relevant response and agent acceptance separately. Explicit verification
success and immediate contextual thanks can establish acceptance only after a qualifying
request/relevant response, without contradictory evidence or intervening topic change.
Thanks alone never verifies identity. Store acceptance kind and grounded character spans.
When acknowledgement clearly precedes FD in the same utterance, verification precedes
that disclosure. FD preceding acceptance remains a violation. Overlapping/unclear text
order is ambiguous; do not invent word timestamps. Original utterance IDs/times persist.

Material customer-specific balances, overdue/due EMI amounts, failed payments, account
identifiers and other financial facts are FD. Bare loan/card categories, generic payment
requests and identity questions requesting an unknown account value are not FD. Asking
for identity does not suppress a separate financial assertion in the same utterance.
Retain uncertainty if material specificity/assertion is unresolved.

FD with no qualifying request/response is PV present. Relevant response followed by FD
without acceptance is PV ambiguous, with no invented completion triple. Unresolved
verification without possible FD does not make PV ambiguous. A definite earlier violation
always remains present despite later verification or a separate ambiguous disclosure.

Profanity is explicit swearing, targeted insults or abusive threats, attributed to the
actual speaker. Ordinary refusal, frustration and objections are negative. Contextual
reported/negated abuse may be ambiguous. No held-out lexicon/examples may enter training.

Development corrections are local deterministic weak supervision, not independent gold
or human review. Retain original proposal references/hashes and correction history.
Structural validation does not attest semantic or human verification. For each learned
event, exclude only that event's uncertain utterances; call-level PV ambiguity must not
erase clear requests, responses or FD. Unselected eligible utterances are weak negatives
under the finite-pattern coverage assumption, not human-confirmed negatives. Synthetic
training examples, if used, must be independently authored, separately counted and used
only in training folds; never inflate real class support or validation denominators.

Group-aware development validation selects class weighting and regularization. Fit all
feature transforms on fold-training data only. Preserve duplicate groups. Missing-class
folds are unavailable. Freeze code, rubric, prompts, configurations, corrections and
model hashes before exploratory holdout evaluation. Existing AI-assisted owner test labels
are unchanged and may be incompatible with v3; report exclusions, disagreements, support,
abstentions and common-success denominators. No blind or legal-certification claim.

Groq/OpenRouter uses one shared gated transport. No private transmission without explicit
destination/model/data authorization and reviewed de-identification. Keys/flags alone
are insufficient. This experiment has no processing authorization and must report LLM
as unexecuted/unavailable rather than substituting another engine.
