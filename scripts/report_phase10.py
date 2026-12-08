"""Recompute report tables from immutable prediction artifacts; no inference."""
import json,statistics,hashlib,shutil
from pathlib import Path
from collections import Counter
from src.annotations import atomic_json
from src.evaluation import metrics

ROOT=Path('results/private')
ENDPOINTS=('agent_profanity','customer_profanity','privacy_violation')


def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def number(value):return 'NA' if value is None else f'{value:.3f}'


def main():
    output=Path('results/public/phase10_completion_final.json')
    if output.exists():raise ValueError('REPORT_EXISTS_NO_OVERWRITE')
    local=read('phase10_detector_evaluation_v2.json')['report']
    llm=read('phase10_llm_synthetic_evaluation.json')
    cases=read('phase10_synthetic_benchmark.json')['cases']
    predictions=read('phase10_detector_predictions_v2.json')
    methods=dict(local['methods']);methods.update(llm['report']['methods'])
    hybrid=json.loads(Path('results/public/phase10_hybrid_evaluation.json').read_text())
    methods['optional_hybrid_replay']=hybrid['evaluation']['metrics']
    old=read('phase8_llm_synthetic_evaluation.json')['records']
    previous={e:metrics([r['truth'][e] for r in old],[(r.get('labels') or {}).get(e,'unavailable') for r in old]) for e in ENDPOINTS}
    # End-to-end comparison on all shared binary cases, and common validated subset.
    records={r['case_id']:r for r in llm['records']}
    common={}
    for endpoint in ENDPOINTS:
        selected=[c for c in cases if c['partition']=='evaluation' and c['labels'][endpoint] in ('present','absent')
            and records[c['case_id']]['labels'][endpoint] in ('present','absent')]
        names=['phase8_regex','detoxify_phase10_selected' if endpoint!='privacy_violation' else 'ml_nli_privacy','llm_phase10_split']
        common[endpoint]={}
        for name in names:
            predicted=[records[c['case_id']]['labels'][endpoint] if name=='llm_phase10_split'
                else predictions[c['case_id']]['methods'][name][endpoint] for c in selected]
            common[endpoint][name]=metrics([c['labels'][endpoint] for c in selected],predicted)
    development={}
    combined=read('phase10_llm_development_v1.json')
    for name,value in combined.items():development[name]=dict(metrics=value['metrics'],totals=value['totals'],latency=value['latency'])
    split=read('phase10_llm_split_development_v1.json')['report']
    # Recompute NLI development agreement only; never select using evaluation outcomes.
    from src.ml_nli_phase10 import assemble_result
    raw=read('phase10_nli_scores_v2.json')
    dev=[c for c in cases if c['partition']=='development']
    nli_dev=metrics([c['labels']['privacy_violation'] for c in dev],
        [assemble_result(c['call'],raw[c['case_id']],local['nli']['selected_development_thresholds'])['labels']['privacy_violation'] for c in dev])
    failures=Counter(code for row in llm['records'] for task in row['tasks'].values()
        for attempt in task.get('attempt_history',[]) if attempt['status']!='validated'
        for code in [attempt.get('code','UNKNOWN')])
    summary=dict(hybrid=hybrid,final_readiness_smoke=read('phase10_final_smoke.json'),methods=methods,class_support=local['class_support'],common_success_subsets=common,
        original_25_llm_recomputed=previous,development_llm=development,development_split=split,
        nli_development=nli_dev,latency=local['latency'],llm=llm['report'],
        validation_attempt_codes=dict(failures),evidence_integrity=local['evidence_integrity'],
        limitations=['Synthetic authored expectations, not independently reviewed human gold.',
        'No private externally processed calls. Previously exposed real holdout remains exploratory.',
        'Semantic evidence correctness is not independently adjudicated; quote/role/span validation is structural.',
        'Recorded split experiment latency double-counts elapsed time on validation-error attempts; treat retry-case latency as conservative, not unbiased wall time. Application runtime fixes accounting without changing extraction semantics.'])
    atomic_json(output,summary)
    lines=['# Phase 10 targeted reliability and evaluation completion','',
        'Date: 2026-12-08. All outcomes below are measured artifact-derived exploratory results. No private calls were transmitted.',
        '', '## Methodology and preserved history', '',
        'Preserved v3 annotations, frozen 80/20 grouped partition, prior models, prompts and prediction/evaluation artifacts. '+
        'The original 25-case Phase 8 benchmark is unchanged. Its LLM privacy records confirm 9 reference positives: TP1, FN1, '+
        '7 unscored positives. Conditional recall is 50%; end-to-end positive detection is 1/9 = 11.1%.',
        '', 'F1 is computed directly as 2TP/(2TP+FP+FN): zero when TP=0 and errors exist, even if precision is undefined. '+
        'Unavailable outputs are never negatives. Binary metrics exclude ambiguous reference labels, while support reports them separately. '+
        'Coverage, abstention, provider and validation failures remain separate. Historical reports with undefined F1 for missed positives are superseded by this corrected accounting; their original bytes are retained.',
        '', '## New benchmark and development selection', '',
        '40 new synthetic development calls and 85 frozen evaluation calls. Evaluation support is Agent20 positive/65 negative, '+
        'Customer22/63, Privacy20/60 with5 ambiguous. There is no exact utterance overlap between partitions. '+
        'Scenarios cover explicit/contextual/masked abuse, both roles, frustration, generic finance, failed/late/completed checks, '+
        'contextual and same-turn acceptance, multiple disclosures and genuine ambiguity. Some cases remain short canonical examples; '+
        'uniqueness is not proof of broad linguistic independence. Labels are AI-authored expectations, not independent human gold. '+
        'Reference SHA-256: '+read('phase10_synthetic_benchmark.json')['sha256']+'.',
        '', 'Detoxify toxicity/insult/obscene combinations were compared only on development. Toxicity-only0.5 was selected for both roles; '+
        'the existing max-score0.75 baseline remains separate. New combinations did not win development selection. '+
        'Agent development F1=1.0; Customer F1=0.952. No frozen evaluation threshold tuning occurred.',
        '', 'NLI uses cross-encoder/nli-deberta-v3-small, revision fa2804872c3b4bd748f38c0185cc85775361e735, '+
        'Apache-2.0, 141,897,219 parameters and567,605,820 weight bytes. Six semantic hypotheses cover request, relevant response, '+
        'acceptance, failed/refused verification, specific disclosure and generic discussion. Preceding context is bounded to2 turns. '+
        'Speaker constraints and chronological aggregation are deterministic; regex event predictions are not ML evidence. '+
        'Development-selected thresholds are0.8 for verification events/failure,0.65 disclosure and0.5 generic discussion. '+
        'Development privacy TP/TN/FP/FN='+ '/'.join(str(nli_dev[k]) for k in ('tp','tn','fp','fn'))+'. '+
        'The failed MiniLM architecture was retained as a comparator and was not retuned.',
        '', '## Standalone frozen synthetic evaluation', '',
        '| Method | Endpoint | TP/TN/FP/FN | Accuracy | P / R / F1 | Coverage | End-to-end positive rate |',
        '|---|---|---|---|---|---|---|']
    for name,es in methods.items():
        for endpoint,m in es.items():
            if (name.startswith('detoxify') and endpoint=='privacy_violation') or (name=='ml_nli_privacy' and endpoint!='privacy_violation'):continue
            lines.append('| '+' | '.join([name,endpoint,'/'.join(str(m[k]) for k in ('tp','tn','fp','fn')),number(m['accuracy']),
                ' / '.join(number(m[k]) for k in ('precision','recall','f1')),number(m['coverage']),number(m['end_to_end_positive_detection_rate'])])+' |')
    lines+=['', 'All full counts/support and common-success comparisons are exported in results/public/phase10_completion.json. '+
        'Common-success subset sizes: '+', '.join(e+':'+str(next(iter(ms.values()))['scored']) for e,ms in common.items())+'. '+
        'Subset results are selection-biased and do not replace full-denominator results.',
        '', '## Hosted LLM experiment and failures', '',
        'Development compared Groq openai/gpt-oss-20b with OpenRouter openai/gpt-4.1-mini, then combined versus split tasks on identical '+
        'development cases. Split extraction gives separate profanity and privacy requests; an additional verification/disclosure split '+
        'was not pursued because the two-task candidate already reduced responsibilities and further requests increase cost/latency. '+
        'Python derives final privacy chronology and supporting timestamps; exact quotes, roles and acceptance spans remain validated. '+
        'One feedback retry is bounded; no substantive evidence check was relaxed. Original development artifacts retain provider/rate-limit failures.',
        '', 'Selected OpenRouter GPT-4.1 Mini strict structured-output smoke:54 tokens,1364.10ms, estimated USD0.0000288. '+
        'Evaluation profanity validated85/85 first/final attempts. Privacy first-attempt73/85; final74/85 (87.1%),12 validation retries, '+
        '11 final validation failures and0 provider failures. Binary privacy scores67/80:2 abstentions and11 unavailable. '+
        'Eight of20 reference positives were detected (40% end-to-end), despite80% conditional recall. '+
        'The five ambiguous references are reported separately and excluded from binary denominators. '+
        'Attempt codes: '+json.dumps(dict(failures))+'.',
        '', 'Evaluation usage:71,950 input+7,086 output=79,036 tokens; estimated USD0.0401176 at USD0.40/1M input and1.60/1M output. '+
        'This excludes development and smoke costs; usage is observed, prices are assumptions checked against the provider listing. '+
        'Evidence correctness means exact quote/reference/role validation, not independent semantic adjudication. '+
        'Missed customer abuse and missed/invalid privacy events remain negative findings. No new original-dataset LLM results exist.',
        '', '## Operational measurements', '',
        '| Engine | Calls timed | Median ms | p95 ms | Cold load ms |', '|---|---|---|---|---|']
    for name,v in local['latency'].items():lines.append(f"| {name} | {v['runs']} | {number(v['median_ms'])} | {number(v['p95_ms'])} | {number(v.get('cold_model_load_ms'))} |")
    for task,v in llm['report']['tasks'].items():lines.append(f"| split LLM {task} | {v['latency']['runs']} | {number(v['latency']['median_ms'])} | {number(v['latency']['p95_ms'])} | NA |")
    lines+=['', 'Local benchmark timings include40 development+85 evaluation calls, one pass on this CPU. '+
        'NLI working set786.6MiB, process peak924.7MiB, private commit2127.1MiB after model loading. '+
        'These are process measurements, not model-only allocation. NLI cold load757.38ms uses cached weights, not download time. '+
        'Detoxify checkpoint438,021,897 bytes; separate Detoxify cold-only latency was not isolated. '+
        'Recorded split retry-case latencies double-count elapsed time when validation throws after provider completion. '+
        'They are conservative recorded values, not unbiased wall times; the application copy fixes accounting without rerunning or editing frozen predictions. '+
        'Full-corpus serial throughput and first selected-ML call are separately measured in phase10_full_corpus_summary.json.',
        '', '## Final selection, app and production judgment', '',
        'Recommended experimental profanity engine: local Detoxify toxicity0.5 with Phase8 regex as transparent standalone alternative. '+
        'Recommended genuine ML privacy candidate: local NLI for higher positive recall, with human review because11 false positives prevent autonomous use. '+
        'Privacy rules are a lower-cost triage baseline; split OpenRouter is a permitted synthetic semantic-assistance candidate, '+
        'not a production replacement with40% end-to-end privacy positive detection. Fresh independently reviewed data is required.',
        '', 'Streamlit exposes Compare selected Phase10 plus explicit selected-ML and split-LLM options, retaining original baseline comparison. '+
        'Selected ML uses local Detoxify+NLI and never silently falls back. The configured provider/model is displayed and never automatically switched. '+
        'To reproduce the selected hosted configuration explicitly set OpenRouter and GPT-4.1 Mini; Groq remains a supported configurable transport. '+
        'Optional hybrid was separately replayed on saved real model outputs: consensus between rules and ML bypasses the LLM; disagreement/nonbinary outcomes escalate. Invalid escalation requires human review. Evaluation privacy TP13/TN55/FP2/FN2,8 abstentions on80 binary cases,65% end-to-end positive detection. There are10 unresolved calls including ambiguous references. This is prediction replay, not a new live routed latency/cost experiment; no standalone method is replaced.',
        '', 'Native Python deployment is supported; Docker is optional. Public pretrained weights may be provisioned from official sources separately; '+
        'private TF-IDF/embedding joblibs stay excluded and require owner distribution approval. '+
        'No original calls, learned private vocabulary, credentials or private Call ID findings enter the public package. '+
        'Full-corpus private lists are operational findings, not additional holdout accuracy. Public deployment and repository URLs remain unverified blockers.',
        '', '## References and limitations', '',
        'Official model/license: https://huggingface.co/cross-encoder/nli-deberta-v3-small and https://huggingface.co/unitary/toxic-bert . '+
        'Provider/rates: https://openrouter.ai/openai/gpt-4.1-mini . '+
        'The original real holdout has owner-AI-assisted labels, evolved rubric compatibility limits and previously exposed results. '+
        'Original real and synthetic results are separate; synthetic expectations do not establish customer-domain accuracy. '+
        'English pretrained models, small authored scenarios, false positives, provider validation failures and no independent semantic evidence review limit production claims.']
    real=json.loads(Path('results/public/evaluation_v3.json').read_text())
    lines+=['','## Previously exposed original exploratory holdout','',
        '20 frozen calls, owner AI-assisted reference labels. Agent5+/15-, Customer0+/20-, Privacy3+/17-. '+
        'This is not a new blind benchmark. Rubric evolved during annotation; five stored test triples lack acceptance recognized under v3. '+
        'No Phase10 threshold or model selection used these cases. No private LLM inference is authorized.',
        '', '| Method | Endpoint | TP/TN/FP/FN | Accuracy | P / R / F1 | Scored / eligible |', '|---|---|---|---|---|---|']
    for method,es in real['methods'].items():
        for endpoint,m in es.items():
            lines.append('| '+' | '.join([method,endpoint,'/'.join(str(m[k]) for k in ('tp','tn','fp','fn')),number(m['accuracy']),
                ' / '.join(number(m[k]) for k in ('precision','recall','f1')),str(m['scored'])+' / '+str(m['eligible'])])+' |')
    smoke=read('phase10_final_smoke.json')
    lines+=['','Additional final connectivity smoke actually executed on2026-12-08: '+
        smoke['status']+', '+str(smoke.get('usage',{}).get('total_tokens'))+' tokens, '+number(smoke.get('latency_ms'))+
        'ms, estimated USD'+str(smoke.get('estimated_cost_usd'))+'. Synthetic status-only payload; no conversations.']
    text='\n'.join(lines)+'\n'
    backup=ROOT/'phase10_previous_docs';backup.mkdir(exist_ok=True)
    for filename in ['FINAL_COMPARATIVE_EVALUATION_REPORT.md','FINAL_ASSIGNMENT_REQUIREMENTS_AUDIT.md']:
        source=Path('docs')/filename
        if source.exists() and not (backup/filename).exists():shutil.copy2(source,backup/filename)
    Path('docs/PHASE_10_PERFORMANCE_REPORT.md').write_text(text,encoding='utf-8')
    Path('docs/FINAL_COMPARATIVE_EVALUATION_REPORT.md').write_text(text,encoding='utf-8')
    intro="""# Loan Collection Conversation Analysis
Technical report - Phase 10 completion, 2026-12-08

## Problem, dataset and architecture
Analyze ordered JSON collection calls for Agent profanity, Customer profanity and material financial disclosure before qualifying identity verification. Preserve original speaker, zero-based utterance indexes and timestamps. This is an exploratory human-review tool, not legal certification or an autonomous adverse-action system.

The local corpus has100 valid calls and790 utterances. The frozen partition is80 development/20 test across13/3 similarity groups. Development annotations are deterministic weak supervision with no invented human-review attestations: Agent10 positive/70 negative, Customer15/65, Privacy12/47/21 ambiguous. Event-specific eligibility retains clear events even in privacy-ambiguous calls. Test labels are owner annotated with AI assistance, not independently human annotated. Rubric decisions evolved during their annotation; the evaluation is an exploratory grouped holdout.

V3 excludes name-only checks and generic product categories. A qualifying attribute request needs a relevant customer response and observable explicit/contextual acceptance. Thanks alone never verifies. Textual ordering can establish acceptance before disclosure in the same utterance; later verification never erases earlier disclosure. Unresolved relevant responses remain ambiguous. Outstanding balances, overdue EMIs, failed payment status and material account details qualify; ordinary frustration/refusal is not abuse.

Architecture: JSON validation -> selected standalone engine -> grounded event/evidence validation -> deterministic temporal aggregation -> Present/Absent/Ambiguous/Unavailable -> Streamlit evidence and timestamp views. Regex is finite patterns; frozen v3 ML uses word1-2 and character3-5 TF-IDF with logistic event models; Phase8 embeddings remain a failed comparator. Phase10 uses local pretrained Detoxify and NLI without sending private text externally. Hosted extraction uses the same bounded HTTPS transport with strict JSON schema and exact-payload authorization. No fallback is called an LLM result.

Uploads/results remain in session memory; content logging, telemetry and persistence are disabled. Public demonstrations discourage sensitive uploads. External consent resets with input changes and does not authorize arbitrary private uploads. Credentials stay server-side; raw calls, labels, learned private artifacts and private findings remain excluded from public delivery.

"""
    Path('docs/PHASE_10_TECHNICAL_REPORT.md').write_text(intro+'\n'+text,encoding='utf-8')
    print('Reports generated from saved artifacts; no inference or prior prediction overwrite.')


if __name__=='__main__':main()
