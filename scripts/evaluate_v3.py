"""Freeze corrected artifacts, then exploratory comparison against unchanged test labels."""
from __future__ import annotations
from collections import Counter
import hashlib
import json
from pathlib import Path
from time import perf_counter
import statistics
import numpy as np
import joblib
from src.annotations import atomic_json,validate_annotation,now
from src.annotations_v3 import validate_result
from src.partition import validate_partition,digest
from src.detection import ENDPOINTS
from src.detection_v3 import rules,EXPLICIT,CONTEXTUAL,CONTRADICTION,response_label
from src.ml_v3 import predict
from src.llm_v3 import PROMPT
from src.evaluation import metrics
from scripts.annotate import load_sources_partition


def endpoint_metrics(truth: list[str], predictions: list[str]) -> dict:
    result=metrics(truth,predictions)
    result.update(coverage=result['scored']/result['eligible'] if result['eligible'] else None,
        abstentions=sum(t in ('present','absent') and p=='ambiguous' for t,p in zip(truth,predictions)),
        unavailable=sum(t in ('present','absent') and p=='unavailable' for t,p in zip(truth,predictions)),
        errors=sum(t in ('present','absent') and p=='error' for t,p in zip(truth,predictions)))
    return result


def main() -> None:
    root=Path('results/private');target=root/'evaluation_v3.json';freeze_path=root/'detector_freeze_v3.json'
    public_target=Path('results/public/evaluation_v3.json')
    if target.exists() or freeze_path.exists() or public_target.exists():raise ValueError('V3_EVALUATION_EXISTS_NO_RERUN')
    manifest=json.loads((root/'partition_v1.json').read_text());validate_partition(manifest)
    bundle=json.loads((root/'development_weak_v3.json').read_text());artifact=joblib.load('models/weak_tfidf_v3.joblib')
    if artifact['manifest_fingerprint']!=manifest['fingerprint'] or artifact['proposal_sha256']!=digest(bundle):raise ValueError('V3_TRAINING_BINDING_INVALID')
    if artifact['policy_v3_sha256']!=hashlib.sha256(Path('docs/ANNOTATION_GUIDELINES_V3.md').read_bytes()).hexdigest():raise ValueError('V3_POLICY_MISMATCH')
    code_paths=list(Path('src').glob('*.py'))+list(Path('scripts').glob('*v3.py'))
    frozen_paths=code_paths+[Path('docs/ANNOTATION_GUIDELINES_V3.md'),Path('models/weak_tfidf_v3.joblib'),root/'development_weak_v3.json',root/'training_summary_v3.json',root/'development_validation_v3.json']
    freeze={'at':now(),'files':{p.as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in frozen_paths},
            'manifest_fingerprint':manifest['fingerprint'],'prompt_sha256':digest(PROMPT),'threshold':artifact['threshold'],
            'design':'exploratory post-audit v3; no claim of fresh blind holdout'}
    atomic_json(freeze_path,freeze)  # before loading any held-out conversation/label
    test_path=root/'annotations/test/session.json';test_bytes=test_path.read_bytes();test=json.loads(test_bytes)
    original=json.loads((root/'evaluation_v2.json').read_text())
    predictions={};timings={'rules':[],'ml':[]};errors=Counter();compatibility=Counter()
    for partition in ('development','test'):
        rows=[r for r in manifest['records'] if r['partition']==partition]
        calls=load_sources_partition(Path('loan-collection-conversational-data'),rows)
        for row in rows:
            cid=row['call_id'];call=calls[cid]
            truth=None
            if partition=='test':
                a=test['annotations'].get(cid);validation=validate_annotation(a,row,call,manifest,True) if a else ['MISSING_TEST_RECORD']
                errors.update(validation);truth=a['labels'] if a and not validation else dict.fromkeys(ENDPOINTS,'invalid')
                if a:
                    for t in a['events']['verification_completion']:
                        q,r,c=[t[k] for k in ('request_id','response_id','completion_id')]
                        supported=response_label(call[q]['text'],call[r]['text'])=='present'
                        accepted=bool((EXPLICIT.search(call[c]['text']) or CONTEXTUAL.search(call[c]['text'])) and not CONTRADICTION.search(call[c]['text']))
                        compatibility['original_owner_triples']+=1
                        compatibility['triples_without_v3_relevant_response']+=int(not supported)
                        compatibility['triples_without_v3_recognized_acceptance']+=int(not accepted)
            methods={}
            for method,engine in (('rules',rules),('ml',lambda c:predict(c,artifact))):
                start=perf_counter()
                try:
                    value=engine(call)
                    validation=validate_result(value,call)
                    if validation:
                        errors.update('prediction_'+v for v in validation)
                        value={'labels':dict.fromkeys(ENDPOINTS,'error'),'error':'V3_RESULT_VALIDATION_FAILED'}
                except (ValueError,TypeError,KeyError):
                    errors['prediction_exception']+=1;value={'labels':dict.fromkeys(ENDPOINTS,'error'),'error':'V3_DETECTION_FAILED'}
                elapsed=(perf_counter()-start)*1000
                value['latency_ms']=elapsed;methods[method]=value
                if partition=='test':timings[method].append(elapsed)
            methods['llm']={'labels':dict.fromkeys(ENDPOINTS,'unavailable'),
                            'reason':'No explicit private-data processing authorization; hosted inference not executed.'}
            predictions[cid]={'partition':partition,'truth':truth,'methods':methods}
    held=[v for v in predictions.values() if v['partition']=='test']
    results={method:{e:endpoint_metrics([v['truth'][e] for v in held],[v['methods'][method]['labels'][e] for v in held]) for e in ENDPOINTS} for method in ('rules','ml','llm')}
    common={}
    for e in ENDPOINTS:
        subset=[v for v in held if v['truth'][e] in ('present','absent') and all(v['methods'][method]['labels'][e] in ('present','absent') for method in ('rules','ml'))]
        common[e]={'calls':len(subset),'methods':{method:endpoint_metrics([v['truth'][e] for v in subset],[v['methods'][method]['labels'][e] for v in subset]) for method in ('rules','ml')},'all_three_calls':0}
    report={'evaluation_design':'Exploratory grouped holdout, post-audit owner rubric v3; previously observed AI-assisted owner test labels unchanged.',
        'test_calls':len(held),'test_groups':len({r['group_id'] for r in manifest['records'] if r['partition']=='test'}),
        'test_provenance':'owner_ai_assisted, legacy origin overridden by preserved provenance correction',
        'rubric_compatibility':dict(compatibility),'validation_errors':dict(errors),'methods':results,
        'before_v2':original['methods'],'pairwise_common_success':common,
        'latency_ms':{m:{'median':statistics.median(v),'p95':float(np.percentile(v,95)),'max':max(v),'runs':len(v)} for m,v in timings.items()},
        'before_latency_ms':original['latency_ms'],
        'latency_policy':'One sequential pass including v3 result validation, no warmup, model load excluded; v2 did not include this validation, so latency differences are not controlled speed benchmarks.',
        'development_annotation_summary':json.loads((root/'annotation_summary_v3.json').read_text()),
        'development_validation':json.loads((root/'development_validation_v3.json').read_text()),
        'training':json.loads((root/'training_summary_v3.json').read_text()),
        'limitations':['No new blind test set; original labels may conflict with v3, including acceptance and FD choices.',
            'Unreviewed deterministic weak labels bias training and grouped validation toward the annotator.',
            'Hyperparameter selection and development reporting are non-nested; no independent validation claim.',
            'Ambiguous truth excluded endpoint-wise; conditional metrics exclude abstentions, which are reported explicitly.',
            'No positive customer-profanity test calls; positive-class performance unavailable.',
            'LLM unexecuted; no hosted cost or latency measured. Local infrastructure has cost.']}
    if test_path.read_bytes()!=test_bytes:raise ValueError('TEST_BYTES_CHANGED')
    if any(hashlib.sha256(Path(k).read_bytes()).hexdigest()!=v for k,v in freeze['files'].items()):raise ValueError('FROZEN_IMPLEMENTATION_CHANGED')
    atomic_json(root/'predictions_v3.json',predictions);atomic_json(target,report);atomic_json(public_target,report)
    print(json.dumps({'methods':results,'compatibility':dict(compatibility),'validation_errors':dict(errors),'latency_ms':report['latency_ms']},indent=2))


if __name__=='__main__':main()
