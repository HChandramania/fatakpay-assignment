# Annotation guidelines v1

Frozen policy for the assignment corpus, 2026-12-07. This file is fingerprinted in the
private partition manifest. Do not edit it after freezing without an explicit versioned
owner decision, reannotation impact review and new manifest. This is a prescribed manual
rubric, not a claim that any customer call has been human reviewed. Owner acceptance is
recorded when the human reviewer completes a call under this policy.

## Purpose, unit and review procedure

Three independent binary call endpoints: agent_profanity, customer_profanity and
privacy_violation. Each label is present, absent, ambiguous or unlabeled. Preserve original
zero-based utterance IDs, speaker and timestamps. Select ALL supporting utterances, not
just the first. Different speakers may both be positive. Read every utterance, including
negatives; do not assume that calls within one similarity group have the same labels.

Use only the conversation, not filename patterns, group membership, predictions or inferred
customer characteristics. No label suggestions are displayed. Separate development and
held-out sessions. Held-out annotations must be independent of detector outputs, and must
never supply implementation examples, lexicons or prompt wording. An optional second
human review is desirable, especially for ambiguous cases; it has not been arranged.

Complete is a human attestation of full review, not a claim that every ambiguity is solved.
A completed ambiguous endpoint is excluded from binary scoring for that endpoint and its
exclusion count must be reported. Unlabeled is unfinished; never interpret it as absent.
Do not enter raw customer values in notes unless strictly needed; refer to utterance IDs.
Reviewer alias is a local human/owner alias, not a customer name. No AI-generated labels
may be marked human_manual or owner_reviewed. The utility cannot authenticate humans;
it records the reviewer's explicit attestation, not independent proof of provenance.

## Profanity and abuse, separately by speaker

Present means the speaker actually uses explicit swearing, slurs, abusive epithets,
personal humiliation, a contextual insult or an intimidation/threat of harm against
someone. Standalone swearing counts even without a named target. A masked or misspelled
form counts when its intended abusive meaning is clear. Track the actual speaker, not the
person being quoted or described. Select each utterance carrying the act.

Synthetic decisions (not examples from the corpus):

| Language/context | Decision |
|---|---|
| Directly calling someone an idiot or worthless | Present: contextual insult |
| Threatening physical harm or deliberate humiliation | Present: abusive threat |
| A neutral statement about lawful escalation | Absent unless abusive/intimidatory in context |
| Saying a service is slow, disputing a bill, or being frustrated | Absent without profanity or targeted abuse |
| A polite refusal or ordinary financial disagreement | Absent |
| Mentioning that another person swore, without repeating the language | Absent |
| Clearly quoting abusive words to report misconduct or reject their use | Absent as neutral mention; explain if material |
| Quotation used to renew an insult or weaponize it | Present |
| A negated insult such as assuring someone they are not stupid | Absent when clearly reassuring |
| Sarcasm, reclaimed language or unclear threatening intent | Ambiguous if context cannot resolve |

Firm collection language alone is not profanity. Social impropriety and this endpoint are
not interchangeable. Do not infer a tone that the transcript cannot establish. Do not
create a target-word list from held-out calls. For present, evidence must match that
endpoint's speaker. For absent, leave positive evidence empty. For ambiguous, notes are
required and candidate evidence is optional; it still must match the speaker.

## Verification request, response and successful completion

A request is an Agent utterance asking for a meaningful identity factor such as DOB,
address, customer ID, account number, Aadhaar/SSN equivalent or another substantive factor.
A name-only greeting or simple name confirmation is NOT meaningful verification under v1,
and should not be selected as a meaningful verification request. This conservative choice
is an assignment interpretation, not a claim about any provider's required real procedure.

A response is a Customer utterance answering the substantive check. A completion requires
an ordered request -> meaningful response -> observable Agent acceptance/successful check.
Record the triple of original request, response and Agent completion IDs. The acceptance
must relate to that response; a generic greeting or unrelated thanks is insufficient.
Multiple factors can be documented in notes, but do not select an early incomplete factor
as completion. No backend truth can be inferred from this transcript-only completion.

Unanswered, refused, wrong or incomplete checks do not complete verification. A request
alone is never proof of identity. A volunteered identifier without an observable successful
check is not automatically sufficient. If acceptance or factor meaning cannot be decided,
leave completion empty, mark the affected event/disclosure ambiguous and explain in notes.
Do not invent a prior verification before the recording. Explicit third-party handoff or
unclear identity continuity requires ambiguity review; do not silently reuse old completion.

For a completion triple, IDs and source intervals must progress request -> response ->
completion. Distinct intervals may touch at their boundary; overlapping events cannot
establish an unambiguous completion sequence. Timestamp order is authoritative; preserve
original IDs. Do not infer word-level times inside an utterance.

## Customer-specific financial disclosure

Select Agent utterances that communicate or affirm customer-specific outstanding balance,
loan amount, EMI, due date/payment details, account details or status. A value need not be
numeric: confirming this customer's loan is overdue is customer-specific status. An Agent
repeating or affirmatively confirming customer-supplied financial information counts as
Agent disclosure. A substantive financial detail embedded in a question also counts when
it communicates the customer's information; a generic request asking the customer for
an identifier is not automatically such a disclosure.

Do not select generic product information, a nonspecific request to pay, a bare collection
purpose with no customer-specific financial facts, or Customer-only disclosure. Customer
speech must never become Agent evidence. If specificity/assertion is unclear, mark the
candidate utterance and affected disclosure in ambiguous events; do not force a label.
Identity-only details are not automatically financial disclosure unless they also reveal
customer-specific financial/account information under the assignment examples.

## Chronological assignment privacy violation

Present means at least one Agent customer-specific financial disclosure occurs before
observable successful verification. No verification anywhere, unanswered requests or
incomplete/failed verification leave the call unverified. A later successful verification
NEVER erases an earlier violation. Select all definitely offending Agent disclosure IDs
as endpoint evidence and also select them as financial_disclosure events.

Absent means there is no qualifying Agent disclosure, or every qualifying disclosure
follows successful verification with clear identity continuity. A Customer-only disclosure
is absent for this endpoint unless the Agent separately repeats/confirms it. An Agent
financial keyword alone does not establish a violation.

Completion must end before or at the disclosure start, in a distinct earlier utterance.
If completion and disclosure share an utterance, overlap, or otherwise lack resolvable
within-turn order, mark that disclosure ambiguous and explain. Do not assign invented
word timestamps. If another definitely earlier violation exists, the endpoint can remain
present with all definite evidence; retain ambiguous events separately. Otherwise use
ambiguous rather than a guessed present/absent. Mark affected disclosure IDs in ambiguous
alongside any uncertain identity events so the validator can distinguish candidate from
definite disclosures. Unresolved identity continuity affecting a possible violation also
requires ambiguous, unless independent definite offending evidence already establishes it.

## Evidence completeness and provenance

Record meaningful verification requests/responses, completion triples and qualifying Agent
disclosures even in privacy-negative calls. This supports genuine supervised event training
later. Mark ambiguous candidate events separately. For completed calls, all unselected,
reviewed utterances are negative for each applicable unambiguous event only under this
exhaustive review attestation. Do not derive negative event targets from an ambiguous
call/event without a later explicit training exclusion policy. Positive call labels never
make every utterance positive.

The store binds each record to source hash, manifest/group/partition, policy hash, reviewer,
manual origin, update/review times, status and all-utterances-reviewed attestation. A new
edit invalidates prior completion until the reviewer completes the revised record again.
Autosave is per accepted command, not per keystroke. Quit/interruption loses only unfinished
text in the current input prompt. Complete exports require coverage of the entire selected
partition and may retain explicitly ambiguous endpoints; partial exports say partial.

## Evaluation and policy changes

Frozen partition v1 is label-blind and group-aware with a fixed seed. Aim for all 100 calls.
Do not inspect held-out content/labels during detector development. Fit TF-IDF and any
feature engineering on development only; choose prompts and thresholds there. Report
eligible reviewed test counts by endpoint, exclusions, class support, coverage and confusion
counts. If a class is missing, document it rather than fabricate metrics or training data.

Label-based repartitioning is permitted ONLY with explicit owner approval before ANY model,
rule/prompt development or evaluation: document old/new fingerprints, reviewed class/group
support, reason, seed and algorithm. Keep whole groups together; never use model errors
or scores. Do not implement automatic repartitioning. A policy revision requires versioned
owner decisions and reconsideration of affected labels, including held-out labels, before
new development. Current policy has no human-reviewed pilot yet; note this limitation.

This rubric measures only the assignment's transcript-based criteria. It is not legal,
regulatory or identity-authentication certification, nor a determination of real-world
compliance with any jurisdiction's rules.
