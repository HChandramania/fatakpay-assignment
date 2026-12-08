"""Generate local full-corpus findings and operational measurements, never external calls."""
import json,time,statistics,hashlib
from pathlib import Path
import joblib
from src.annotations import atomic_json
from scripts.annotate import load_sources_partition
from src.detection_v3 import rules as v3_rules
from src.detection_phase8 import rules
from src.ml_v3 import predict as tfidf
from src.ml_phase8 import predict as embedding
from src.final_engines import predict,local_models,combine_local
from src.ml_nli_phase10 import predict as nli_predict
from src.detection_v3 import empty_result
from src.final_engines import NLI_THRESHOLDS
from src.evaluation import metrics


def main():
    import faulthandler
    faulthandler.dump_traceback_later(60,repeat=True)
    import torch
    torch.set_num_threads(2)
    target=Path('results/private/phase10_full_corpus_v2.json')
    if target.exists():raise ValueError('NO_OVERWRITE')
    manifest=json.loads(Path('results/private/partition_v1.json').read_text())
    calls=load_sources_partition(Path('loan-collection-conversational-data'),manifest['records'])
    print('Loading cached baseline models',flush=True)
    old=joblib.load('models/weak_tfidf_v3.joblib'); emb=joblib.load('models/phase8_embedding.joblib')
    print('Baseline models loaded',flush=True)
    timings={};findings={};cold=None
    partial=Path('results/private/phase10_full_corpus_partial_v2.json')
    if partial.exists():
        findings=json.loads(partial.read_text())['findings']
        for methods in findings.values():
            for name,value in methods.items():
                if isinstance(value.get('latency_ms'),(int,float)):timings.setdefault(name,[]).append(value['latency_ms'])
        cold=next(iter(findings.values()))['selected_ml']['latency_ms']
    for call_id,call in calls.items():
        if call_id in findings:continue
        methods={}
        for name,fn in [('v3_regex',v3_rules),('phase8_regex',rules),('v3_tfidf',lambda c:tfidf(c,old)),
                        ('phase8_embedding',lambda c:embedding(c,emb)),('selected_ml',predict)]:
            if not findings:print('First-call engine: '+name,flush=True)
            start=time.perf_counter()
            try:result=fn(call);methods[name]=dict(status='ok',result=result)
            except (ValueError,OSError,ImportError):methods[name]=dict(status='unavailable',error='LOCAL_MODEL_FAILURE')
            elapsed=(time.perf_counter()-start)*1000
            timings.setdefault(name,[]).append(elapsed)
            if name=='selected_ml' and cold is None:cold=elapsed
            methods[name]['latency_ms']=elapsed
        # The selected engine already ran both independent pretrained classifiers.
        # Reuse those exact outputs for standalone views, not new predictions or a fallback.
        from copy import deepcopy
        selected=methods['selected_ml']
        for name,unsupported in [('phase10_detoxify',('privacy_violation',)),('phase10_nli_privacy',('agent_profanity','customer_profanity'))]:
            methods[name]=deepcopy(selected)
            methods[name]['latency_ms']=None  # component latency is not isolated in this pass
            if selected['status']=='ok':
                for endpoint in unsupported:
                    methods[name]['result']['labels'][endpoint]='unavailable'
                    methods[name]['result']['evidence'][endpoint]=[]
        methods['llm']=dict(status='unavailable',error='PRIVATE_PROCESSING_NOT_AUTHORIZED')
        findings[call_id]=methods
        if len(findings)%10==0:print('Completed local calls: '+str(len(findings)),flush=True)
        if True:atomic_json(Path('results/private/phase10_full_corpus_partial_v2.json'),dict(completed=len(findings),findings=findings))
    endpoints=('agent_profanity','customer_profanity','privacy_violation')
    lists={}
    for name in next(iter(findings.values())):
        lists[name]={e:{state:[i for i,methods in findings.items()
            if methods[name].get('result',{}).get('labels',{}).get(e,'unavailable')==state]
            for state in ('present','absent','ambiguous','unavailable')} for e in endpoints}
    atomic_json(target,dict(findings=findings,call_id_lists=lists,private_external_calls=0))
    from scripts.evaluate_phase10 import _windows_memory
    operational={name:dict(runs=len(v),median_ms=statistics.median(v),p95_ms=sorted(v)[int(.95*len(v))],
        measured_serial_calls_per_second=len(v)/(sum(v)/1000)) for name,v in timings.items()}
    atomic_json(Path('results/public/phase10_full_corpus_summary_v2.json'),dict(calls=len(calls),
        counts={m:{e:{s:len(ids) for s,ids in states.items()} for e,states in es.items()} for m,es in lists.items()},
        operational=operational,selected_ml_first_call_including_model_load_ms=cold,
        process_memory=_windows_memory(),private_external_calls=0,
        interpretation='Full corpus inference includes development calls; not evaluation accuracy.'))
    print(json.dumps(dict(calls=len(calls),private_external_calls=0,operational=operational)))


if __name__=='__main__':main()
