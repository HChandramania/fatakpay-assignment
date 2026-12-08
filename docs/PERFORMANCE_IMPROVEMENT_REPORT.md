# Phase 8 detection performance improvement report

Date: 2026-12-07

## Audit

The frozen v3 baseline was not modified. The original held-out labels and 80/20
partition remain unchanged. The original v3 exploratory holdout showed:

- Rules agent profanity: 5/5 positive recall, F1 1.0.
- Rules customer profanity: no positive test calls.
- Rules privacy: 15/20 scored, TP3 TN12 FN0 FP0, F1 1.0 conditional on coverage.
- ML agent profanity: 5 false negatives, recall/F1 0.
- ML privacy: 3 false negatives, 17 abstentions.
- LLM: unavailable on real private calls.

Phase 8 adds separately named artifacts and does not overwrite those baseline
files. The improved Phase 8 rule module and benchmark are public-safe.

## Improved rules

`src/detection_phase8.py` extends profanity coverage to masked words, targeted
insults and abusive threats while preserving reported/negated abuse conservatively.
Financial disclosure patterns cover overdue principal, dues, EMIs, failed payments,
account values and loan status, while retaining generic-category exclusions.

The independent 60-case synthetic benchmark has 35 development and 25 evaluation
cases. Evaluation support: agent 3 positive/22 absent, customer 2/23, privacy
9 positive/14 absent/2 ambiguous.

Measured synthetic evaluation:

| Method | Endpoint | TP/TN/FP/FN | Coverage | Accuracy | Precision | Recall | F1 |
|---|---|---|---:|---:|---:|---:|---:|
| Phase 8 rules | Agent | 2/21/1/1 | 1.00 | 0.92 | 0.67 | 0.67 | 0.67 |
| Phase 8 rules | Customer | 1/23/0/1 | 1.00 | 0.96 | 1.00 | 0.50 | 0.67 |
| Phase 8 rules | Privacy | 7/14/0/2 | 0.92 | 0.91 | 1.00 | 0.78 | 0.88 |

The improved rule engine increased synthetic agent recall over v3 (0.67 versus
0.33) and customer recall (0.50 versus 0.0). Privacy remained 0.88 F1 with
92% coverage. These are synthetic results, not corpus-gold claims.

## Semantic embeddings

`all-MiniLM-L6-v2` was installed locally and loaded from the local cache.
Sentence embeddings were combined with logistic classifiers for pooled
speaker profanity and event-level verification/disclosure targets. No private
text was sent externally.

The private grouped development weak-label experiment trained successfully.
It is not independent-gold validation. Synthetic evaluation:

| Endpoint | TP/TN/FP/FN | Accuracy | Recall | F1 |
|---|---|---:|---:|---:|
| Agent | 0/21/1/3 | 0.84 | 0.00 | undefined |
| Customer | 2/19/4/0 | 0.84 | 1.00 | 0.50 |
| Privacy | 0/14/0/9 | 0.56 | 0.00 | undefined |

On the unchanged exploratory real holdout:

- Agent: 0 TP, 15 TN, 5 FN, recall/F1 0.
- Customer: 15 TN, 5 FP, no positive test support.
- Privacy: 17 TN, 3 FN, recall/F1 0.

The embedding candidate therefore did not improve the original holdout and is
not selected as a production profanity or privacy classifier.

## Pretrained toxicity classifier

Detoxify 0.5.2 and the `unitary/toxic-bert original` model were loaded locally.
The toxicity threshold was calibrated only on the 35-case synthetic development
partition. The selected threshold is 0.75.

Synthetic evaluation:

| Endpoint | TP/TN/FP/FN | Coverage | Accuracy | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|
| Agent | 3/21/1/0 | 1.00 | 0.96 | 0.75 | 1.00 | 0.86 |
| Customer | 1/23/0/1 | 1.00 | 0.96 | 1.00 | 0.50 | 0.67 |

On the unchanged real holdout, with the synthetic-development threshold:

- Agent: TP5 TN15 FP0 FN0, accuracy/precision/recall/F1 1.0.
- Customer: no positive test calls; TN20.

This is an encouraging separate candidate result, not an independent blind
holdout claim. The threshold is derived from synthetic development data and
must be validated on fresh independent labels before production use.

## Hosted LLM

Release-r1 was run with `openai/gpt-oss-20b` on all 25 synthetic evaluation
cases. It sent no private calls.

| Endpoint | Scored | Coverage | TP/TN/FP/FN | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---|---:|---:|---:|---:|
| Agent | 16 | 0.64 | 2/13/0/1 | 0.94 | 1.00 | 0.67 | 0.80 |
| Customer | 16 | 0.64 | 2/14/0/0 | 1.00 | 1.00 | 1.00 | 1.00 |
| Privacy | 14 | 0.61 | 1/12/0/1 | 0.93 | 1.00 | 0.50 | 0.67 |

Nine cases remained provider/validation unavailable. Invalid outputs are not
negative predictions or regex/ML fallbacks.

## Production recommendation

1. Profanity: retain the deterministic Phase 8 rules and evaluate Detoxify as an
   optional high-confidence semantic escalation candidate. Detoxify is a useful
   candidate, but its synthetic threshold needs fresh independent review.
2. Privacy: retain the v3/Phase 8 grounded temporal regex engine. The embedding
   event candidate did not improve positive recall.
3. LLM: retain as an escalation/semantic-assistance engine only after evidence
   validation and independent quality review. It is not a fallback for failures.
4. Do not deploy learned embedding or Detoxify artifacts without reviewing
   model/license/resource requirements and private vocabulary/memorization risk.

