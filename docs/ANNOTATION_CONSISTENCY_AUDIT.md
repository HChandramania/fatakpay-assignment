# Annotation consistency audit A1

Date: 2026-12-07. Status: diagnostic complete; optimization and deployment paused.

## Verdict and scope

The 58 ambiguous development privacy labels are not 58 independently established semantic
ambiguities. **36 arise from the frozen v2 prohibition on same-utterance completion and
disclosure; 22 arise from missing recognized acknowledgement.** Of the latter, 19 have
selected financial disclosure and 3 have none. The new owner convention permits clearly
ordered acknowledgement before disclosure in one utterance; this differs from both v1
and v2. Implementing it requires a separately versioned policy/schema/engine change.

The other major defect is training selection: call-level privacy ambiguity excludes
otherwise selected verification and disclosure events. Verification classifiers consequently
learn from just five positive utterances per event, all in one development group.
Agent-profanity positives cover only two groups. Frozen models reproduce their training
targets but fail on different held-out language. This is evidence of narrow weak supervision
and poor generalization, not evidence that all positive targets were missing or reversed.

This audit inspected all 80 development proposals locally. Raw text, identifiers, feature
vocabulary, hashes and per-call findings are not reproduced here. No production code,
annotations, rubrics, partition, original model or original evaluation result was changed.
Existing models were loaded for diagnostic inference only. No training, threshold search,
prompt optimization, provider request or deployment occurred. Existing tests fit synthetic
toy models as part of their normal execution; corpus models were not refitted.

## Inputs and method

Read AGENTS.md, PRD.md, TRD.md, PROGRESS.md, v1/v2 guidelines, annotation/provenance
schemas, weak generator, regex/temporal engine, ML training/inference, evaluation code,
synthetic tests and existing aggregate evaluation. Verified source hashes against the
original manifest while loading calls. Read-only diagnostics reconstructed exact training
eligibility and utterance targets and compared these counts with the saved artifact.

Development diagnostics traced the existing state machine for every call, checked all
request/response/acceptance positions, tested acceptance/disclosure character ordering
and counted event/label support by development group. These are deterministic code-path
observations, not a new human annotation or a replacement gold set. Generic finite
acknowledgement/financial-category probes flag review candidates, not verified labels.

Held-out inspection was restricted to explaining saved outcomes and evidence discrepancies
with the fixed model/rules. No held-out wording, lexicon, examples or suggestions were
copied into development logic. All independently constructed diagnostic fixtures use
synthetic identities/amounts. Local audit scripts and detailed diagnostics remain ignored
under results/private. An integrity snapshot covers 151 pre-existing protected files.

## Observed development annotation inventory

All 80 proposals structurally validate and reproduce the current regex engine's labels,
events and evidence. This confirms consistency with that implementation, not correctness
against the owner's methodology. All remain unreviewed: 75 weak representatives and
5 template-propagated records; there are 75 templates and 76 review-queue entries.

| Endpoint | Present | Absent | Ambiguous | Groups with present / absent / ambiguous |
|---|---:|---:|---:|---|
| Agent profanity | 10 | 70 | 0 | 2 / 11 / 0 |
| Customer profanity | 15 | 65 | 0 | 3 / 10 / 0 |
| Privacy violation | 12 | 10 | 58 | 3 / 2 / 8 |

| Selected event | Events | Calls |
|---|---:|---:|
| Verification request | 63 | 63 |
| Identity verification response | 63 | 63 |
| Successful verification triple | 41 | 41 |
| Financial disclosure | 67 | 67 |
| Ambiguity index entries | 63 | 58 |

Requests concern DOB in 27 calls and identifiers in 36; there are no registered-city
requests in this development partition. All 63 immediately following responses pass the
existing length/digit heuristic. All 63 checked request/response/next-agent sequences have
nonoverlapping, correctly ordered timestamp intervals. No source chronology defect was
found in these sequences.

Of 41 selected acceptances, 17 are explicit and 24 contextual thanks. Five contextual
acceptances occur without selected disclosure in their utterance. The remaining 36
acceptance/disclosure utterances comprise **17 explicit and 19 contextual acceptances**.
In all 36, the matched acceptance phrase ends before the matched disclosure phrase starts,
and the existing contradiction check finds no contradiction. Character order is an
operational ordering observation; no word-level timestamps or backend authentication
are inferred.

### Counts across all 13 development groups

G01–G13 are audit-only anonymous ordinals; source identifiers and the mapping stay private.
Endpoint cells show present/absent/ambiguous. Event counts are selected utterances/triples,
not independently adjudicated facts. Groups are not assumed interchangeable.

| Group | Calls | Agent | Customer | Privacy | VR | Response | Triples | FD |
|---|---:|---|---|---|---:|---:|---:|---:|
| G01 | 9 | 9/0/0 | 0/9/0 | 0/0/9 | 9 | 9 | 0 | 9 |
| G02 | 17 | 0/17/0 | 0/17/0 | 0/0/17 | 17 | 17 | 17 | 17 |
| G03 | 2 | 0/2/0 | 0/2/0 | 2/0/0 | 0 | 0 | 0 | 2 |
| G04 | 5 | 0/5/0 | 0/5/0 | 5/0/0 | 0 | 0 | 0 | 5 |
| G05 | 5 | 0/5/0 | 5/0/0 | 0/0/5 | 5 | 5 | 0 | 5 |
| G06 | 5 | 0/5/0 | 0/5/0 | 0/0/5 | 5 | 5 | 0 | 5 |
| G07 | 5 | 0/5/0 | 0/5/0 | 0/5/0 | 0 | 0 | 0 | 0 |
| G08 | 5 | 0/5/0 | 0/5/0 | 5/0/0 | 0 | 0 | 0 | 5 |
| G09 | 5 | 0/5/0 | 0/5/0 | 0/5/0 | 5 | 5 | 5 | 0 |
| G10 | 8 | 0/8/0 | 8/0/0 | 0/0/8 | 8 | 8 | 8 | 8 |
| G11 | 1 | 1/0/0 | 0/1/0 | 0/0/1 | 1 | 1 | 0 | 0 |
| G12 | 11 | 0/11/0 | 0/11/0 | 0/0/11 | 11 | 11 | 11 | 11 |
| G13 | 2 | 0/2/0 | 2/0/0 | 0/0/2 | 2 | 2 | 0 | 0 |
| Total | 80 | 10/70/0 | 15/65/0 | 12/10/58 | 63 | 63 | 41 | 67 |

## Root causes of all 58 privacy ambiguities

| Disjoint primary code path | Calls | Interpretation |
|---|---:|---|
| Same-utterance successful acceptance and FD | 36 | v2 policy mismatch with the newly clarified owner convention; not timestamp disorder |
| No recognized acceptance, selected FD exists | 19 | Missing-acknowledgement ambiguity is appropriate under the owner's stated convention, subject to semantic event review |
| No recognized acceptance, no selected FD | 3 | Global verification ambiguity contaminates the privacy endpoint; FD detector omissions must also be checked |
| Short/nonnumeric response rejected | 0 | Latent implementation defect, but not a cause of these development labels |
| Source timestamp overlap/order defect | 0 | No such defect in the 63 traced sequences |
| Other unexplained primary code path | 0 | All 58 accounted for by the first three rows |

The 22 missing-acceptance cases contain no match for the frozen acceptance pattern or
the independent audit's finite acknowledgement categories (okay, alright, noted/got it,
correct/confirmed, or explicit rejection). Fourteen disclose in the immediately following
agent turn; five have selected FD elsewhere; three have no selected FD anywhere. Finite
matching cannot certify that every conceivable contextual acceptance is absent.

There is **no observed rejection of a recognized contextual thanks in development**:
24 are recorded as completion. Nineteen then become ambiguous through the same-turn
chronology policy. Genuine missing acknowledgement and policy-induced ambiguity must
therefore be reported separately. No independent human review establishes a definitive
count of genuinely ambiguous semantics beyond these operational categories.

The three ambiguous/no-selected-FD calls cannot automatically be relabeled absent:
one triggers an independent amount/due-status candidate probe, illustrating possible
missed disclosure. Across development, unselected agent utterances include six amount/due
candidates, five account-with-digits candidates and four loan-with-number candidates;
categories may overlap and identifier requests can be legitimate negatives. These are
review flags, not counts of proven false negatives or new annotations.

## Exact implementation discrepancies

| Area | Frozen implementation | Owner convention / diagnosis |
|---|---|---|
| Same-turn order | aggregate marks c == d ambiguous; validator rejects an absent label with that uncertainty | Permit clear textual acceptance-before-disclosure in the same utterance; retain ambiguity for unclear order |
| Response recognition | Immediate customer turn must contain a digit or at least three whitespace-separated words | A relevant one-word city or short identifier may qualify; length is not semantic relevance |
| Response specificity | Any long enough, non-refusal customer utterance is accepted as a response | Must answer the requested attribute; unrelated conversational responses are not identity responses |
| Explicit/contextual acceptance | One ACCEPT regex combines explicit verification and thanks; no persisted acceptance kind | Both may qualify contextually, but should be distinguishable and checked against the response |
| Missing acknowledgement | Recognized response without acceptance marks later disclosure ambiguous | Correct operational behavior when meaningful FD follows and no definite earlier violation exists |
| Ambiguity without disclosure | Any ambiguous verification index can make privacy ambiguous, even without selected FD | Uncertain verification alone cannot establish a possible financial disclosure violation; preserve event uncertainty separately |
| Request plus disclosure | FD is suppressed for the entire utterance if REQUEST matches anywhere | A specific identity request and a separate material financial fact can coexist; requesting identity does not erase FD |
| Request specificity | Verb-plus-attribute co-occurrence is used, rather than parsing an actual question/request | Bare verification intent passes the synthetic exclusion, but a statement mentioning an attribute can still be mistaken for VR |
| Profanity | Finite swear/insult lexicon; broad mention/negation suppression; no general abusive-threat pattern | Ordinary refusal/frustration correctly stays negative, but abusive threats without listed words can be missed |
| Structural validation | Checks IDs, speakers, selected-event chronology and label consistency | Does not validate response relevance, exhaustive FD selection, contextual acceptance or semantic label truth |

Source anchors: src/detection.py:9 (requests), :11 (combined acceptance), :16–30
(aggregation), :51 (response length), :66 (request suppresses FD), :71–72 (ambiguity
propagation); src/annotations.py:125–133 (same-turn/privacy constraints);
src/weak_supervision.py:27–35 (structural projection), :53–54 (same-engine agreement).
The validator's transient human_manual projection is not persisted as provenance, but it
does not provide independent human/semantic checking. Proposals correctly retain
human_reviewed=false. Shared generator/detector logic makes agreement circular.

The name-only, category-only, identity-intent-only and ordinary objection exclusions
align on existing and synthetic cases. This is not proof of complete phrase coverage.
Normalization is restricted slot masking for private template matching, not complete
de-identification or a model preprocessing stage; no normalized template was exported.

## Explanation of 17/20 held-out regex abstentions

This is retrospective diagnosis only, not material for rule tuning. Twelve abstentions
follow registered-city questions with short nonnumeric customer responses. The response
heuristic rejects these before the following contextual thanks can establish completion.
The other five have a selected response but no recognized acknowledgement and selected FD.
No request/response/next-agent timestamp order violation was found in the 17 sequences.
Development has no city-verification examples, so that response defect was invisible to
development label counts and the original limited regression suite.

Historical annotations themselves require caution: all 17 verification sequences have
stored successful triples, including five with no match for either the frozen acceptance
regex or the audit's finite acknowledgement probes. Owner event selections and rules also
disagree: seven rule-selected FD utterances are not owner-selected; three owner-selected
FD utterances are not rule-selected. These differences are not adjudicated here. Do not
reinterpret all disagreements as rule errors, or treat the stored labels as an infallible
blind benchmark. Original annotations and results remain intact.

Rules' reported privacy F1=1 covers only three positive calls, with 17 abstentions and no
scored negatives. It does not establish full-set privacy performance. The holdout has
3 groups, AI-assisted owner labels, observed results and an evolving interpretation.
Subsequent interpretation/results must be separately versioned and exploratory.

## ML training inventory and architecture

The privacy endpoint is derived from four learned event classifiers, not a direct binary
privacy classifier. Eligible calls for every event model are restricted to binary-labeled
privacy calls, even if a particular event is clear in an excluded call.

| Endpoint or learned target | Usable calls | Ambiguous excluded | Positive / negative calls | Positive / negative utterances | Groups eligible | Groups with positive / negative calls |
|---|---:|---:|---|---|---:|---|
| Agent profanity | 80 | 0 | 10 / 70 | 10 / 343 | 13 | 2 / 11 |
| Customer profanity | 80 | 0 | 15 / 65 | 28 / 242 | 13 | 3 / 10 |
| Privacy endpoint | 22 | 58 | 12 / 10 | Not a direct utterance target | 5 | 3 / 2 |
| Verification request | 22 | 58 | 5 / 17 | 5 / 71 | 5 | 1 / 4 |
| Verification response | 22 | 58 | 5 / 17 | 5 / 61 | 5 | 1 / 4 |
| Verification acceptance | 22 | 58 | 5 / 17 | 5 / 71 | 5 | 1 / 4 |
| Financial disclosure | 22 | 58 | 12 / 10 | 12 / 64 | 5 | 3 / 2 |

Negative utterances occur in all 13 profanity training groups and all 5 event training
groups, including calls with positive utterances. Positive-utterance group counts are
respectively 2, 3, 1, 1, 1 and 3. Positive call labels are not broadcast to every utterance.
Reconstructed utterance support exactly matches the saved artifact for all six targets.

Each pipeline concatenates word TF-IDF unigrams/bigrams and character TF-IDF 3–5 grams,
with sublinear term frequency and default L2 normalization, then LogisticRegression with
class_weight='balanced', C=1, solver='lbfgs', max_iter=1000 and seed 20261207. Input is
original utterance text; vectorizers handle their own lowercasing/tokenization. No template
masking is applied before training. There is no semantic encoder, dialogue context or
separate role feature; role is used to select training/inference utterances. Names/numbers
can become nuisance features; artifacts therefore remain private.

The stored threshold is .5. Inference actually calls model.predict rather than reading
that configuration; for these binary logistic models this matches the default .5 decision
boundary. Metadata/inference coupling should be fixed eventually, but it does not explain
the current zero recall. Saved classifier classes are [0,1], so positive-column inversion
was not found.

Profanity OR-aggregates positive utterances separately by speaker. Privacy selects learned
requests, responses, acceptance and FD, links timestamp-ordered triples, then uses shared
temporal aggregation. It does not substitute regex predictions. The ML triple linker can
pair nonadjacent events and has no textual relevance check; it also inherits same-turn
ambiguity. These are limitations, but not the immediate cause of this run's zero privacy
recall because the frozen test ML output contains **zero events of all four types**.

### Why generalization failed

1. **Agent profanity:** ten positive training utterances come from two groups (nine calls
   in one and one in the other). On these same training utterances the saved model detects
   all ten, with no false positives among 343 negatives. In the ten owner-selected
   held-out positive evidence utterances, probabilities range .1151–.2048 and none is
   positive. Of 250 analyzed word unigram/bigram occurrences, 135 are unseen in training.
   All five matched profanity occurrences involve a form absent from development Agent
   text and the model's word vocabulary. Character features provide partial overlap but
   do not bridge this gap. This supports narrow lexical/group coverage and weak-target
   limitations, rather than an OR-aggregation failure. Owner evidence also covers language
   outside the finite lexicon; no new held-out lexicon is proposed.
2. **Privacy:** the endpoint-wide exclusion discards 58 selected requests, 58 responses,
   36 acceptance triples and 55 FD events. Remaining verification positives all belong to
   one group. The saved FD model detects its 12 training positives with no errors on
   64 negatives, but none of four owner-selected violation-evidence utterances in the
   three positive held-out calls. Their probabilities are .2018–.3389; 42 of 78 analyzed
   word-feature occurrences are unseen. With no predicted FD, the temporal aggregator
   necessarily returns absent. It is not deleting an otherwise positive FD detection.
3. **Target defects versus implementation defects:** role-specific index targets and
   artifact counts are consistent, and all six models classify their reconstructed
   training targets without errors. There is no evidence of all-positive-label loss,
   inverted targets, empty feature vectors masquerading as successful training, or a
   class-index bug. Semantic targets remain unreviewed, inherit regex coverage/context
   defects and may miss valid positive utterances. Perfect resubstitution is not proof
   of correct gold labels, adequate preprocessing or reliable generalization. Class
   weighting addresses frequency, not two-group/one-group semantic diversity.

**Grouped development validation:** none was performed in the original baseline, and no
new folds were fitted during this no-retraining audit. The training predictions above
are resubstitution diagnostics, not validation results. Agent profanity has two positive
groups and customer profanity three, allowing limited group-aware validation in a later
authorized run. Verification events have only one positive group: a fold holding that
group out would have no positive training examples, so ordinary fully supported grouped
CV cannot substantiate verification generalization. FD spans three positive groups out
of five eligible groups. Missing-class folds must be reported rather than scored as
ordinary successful binary training.

Customer-profanity test support is 0 positive / 20 negative. Its observed accuracy=1
cannot establish positive recall or F1; these remain unavailable. Other test support is
agent 5/15 and privacy 3/17. Neither weak-label agreement nor observed holdout scores
can provide a fully blind independent estimate here.

## Synthetic diagnostic probes

Ten audit-only synthetic fixtures were executed against unchanged rules. Four match the
owner convention; six demonstrate discrepancies. These are diagnostic probes, not new
passing regression tests or measured corpus corrections.

| Synthetic situation | Owner expectation | Frozen output |
|---|---|---|
| Relevant DOB response; thanks then balance in one agent turn | Absent | Ambiguous |
| One-word city response; separate thanks then balance | Absent | Ambiguous |
| Relevant response; direct disclosure without acknowledgement | Ambiguous | Ambiguous |
| Disclosure without identity check | Present | Present |
| Unresolved check with no financial disclosure | Absent | Ambiguous |
| Identity request plus independent balance disclosure in same turn | Present | Absent |
| Loan category only | Absent | Absent |
| Statement that verification is necessary | Absent | Absent |
| Clearly unrelated long customer reply followed by thanks and balance | Present (no qualifying response) | Absent |
| Explicit threat of physical harm without listed swear words | Agent profanity present | Absent |

## Proposed minimal corrective work — not performed

1. Create a prospective rubric/schema v3 recording the owner clarification and its
   post-holdout provenance. Retain all v1/v2 bytes and original outputs. Represent
   acceptance kind and grounded text spans/order for shared-turn acceptance/disclosure;
   do not fabricate finer timestamps. Unclear order stays ambiguous. Update validation,
   rules, ML aggregation and LLM output contracts together; old tests intentionally
   requiring all same-turn cases to be ambiguous must be versioned/revised.
2. On development and synthetic cases only, replace the word-count response gate with
   attribute-appropriate relevance checks, separate request/response/acceptance events,
   and limit privacy ambiguity to candidate material disclosures. Detect request and
   disclosure independently within an utterance. Preserve earlier definite violations.
   Review the existing development FD candidate flags before asserting semantic absence.
3. Build event-specific training eligibility from individually resolved event targets.
   Do not discard a clear VR/response/FD just because successful verification or the
   privacy endpoint is uncertain. Do not assume every unselected utterance is a valid
   negative without the chosen weak-label coverage policy and targeted review.
4. Review representative development positive/negative abuse examples and threats;
   improve semantic label coverage before considering model changes. Then run grouped
   development validation with explicit missing-class folds and fixed evaluation policy.
   Do not lower a threshold to recover these already-observed test positives.
5. Preserve this holdout as historical exploratory evaluation. Document annotation
   inconsistencies separately; no silent corrections to its original labels/results.
   Fresh independently adjudicated data is needed for a new blind performance claim.

### Expected support impact, not a performance forecast

An isolated accounting scenario applying **only** clear same-turn ordering to the 36
development cases, while retaining every existing event selection, changes privacy
support from 12 present / 10 absent / 58 ambiguous to **12 / 46 / 22**. The existing
endpoint-wide filter would then admit 58 calls across 8 groups instead of 22 across 5.
Selected usable positives would become VR 41, response 41, acceptance 41 and FD 48,
instead of 5, 5, 5 and 12. Eligible Agent/Customer utterance totals would be 248/182;
conditional negative support would be VR 207, response 141, acceptance 207 and FD 200.

This is a conditional support calculation, not rewritten annotations, a trained model,
human adjudication or an expected accuracy gain. Other FD/response corrections can change
these totals. Event-specific eligibility could recover selected events even from remaining
privacy-ambiguous calls, but their certainty/negative coverage must first be established.
No numerical performance improvement is predicted.

## Verification and remaining limitations

Existing regression command: `.venv/Scripts/python -m pytest -q` — **121 passed,
0 failed, 0 skipped in 7.04s**. Those tests encode v2 behavior; passing them does not
establish compatibility with the new owner interpretation. The separately executed
synthetic probes expose six convention discrepancies despite this passing suite.

Privacy-safe aggregate evidence is saved privately as
results/private/annotation_consistency_audit_aggregates.json; the read-only runner and
per-call diagnostic mapping remain private. Snapshot verification: 151 pre-existing files checked; only the public-document path
allowlist utility changed to admit this audit report. All source calls, detector/training
implementation, models, annotations, partition, rubrics and original evaluation artifacts
are byte-identical. Final private path check: 325/325 ignored. Public path guard:
53 candidates, 0 blocked. Details are recorded in PROGRESS.md. No original evaluation was rerun or overwritten. No original model,
development/test annotation, source call, partition or rubric was changed.

Limitations: no independent human adjudication of weak labels; acknowledgement/FD probes
are finite pattern checks; candidate financial expressions may be generic or identity
requests; held-out diagnostic score distributions are retrospective; no grouped CV was
run during the pause; tiny class/group support; zero customer-positive test support;
test AI-assistance provenance and rubric evolution prevent blind-benchmark claims.
Any corrective experiment must use a new version and remain explicitly exploratory.

Stop here. Annotation/model correction, retraining, optimization and deployment remain
paused pending a subsequent instruction.
