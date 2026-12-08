"""Genuine synthetic-only hosted smoke/evaluation. No private call-loading argument."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
from time import perf_counter,sleep
import joblib
from src.annotations import atomic_json,now
from src.partition import digest
from src.llm_runtime import Settings,smoke,infer,PROMPT,response_schema,ENDPOINTS
from src.synthetic_challenges import challenges
from src.detection_v3 import rules
from src.ml_v3 import predict
from scripts.evaluate_v3 import endpoint_metrics
from src.local_settings import configuration


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--attempt',type=int,default=1)
    parser.add_argument('--pace-seconds',type=float,default=0)
    args=parser.parse_args()
    if not 0<=args.pace_seconds<=60:raise ValueError('PACING_INVALID')
    if not 1<=args.attempt<=99:raise ValueError('ATTEMPT_NUMBER_INVALID')
    root=Path('results/private');target=Path(f'results/public/llm_phase6_{args.attempt:02}.json')
    private=root/f'llm_phase6_{args.attempt:02}.json'
    if target.exists() or private.exists():raise ValueError('ATTEMPT_EXISTS_PRESERVE_RESULTS')
    frozen=json.loads((root/'accepted_v3_freeze.json').read_text())
    if any(hashlib.sha256(Path(k).read_bytes()).hexdigest()!=v for k,v in frozen['files'].items()):raise ValueError('ACCEPTED_V3_FREEZE_MISMATCH')
    cases=challenges()
    report={'started_at':now(),'dataset':'independently_authored_synthetic_only',
            'private_calls_sent':0,'accepted_v3_freeze_verified':True,'challenge_count':len(cases),
            'challenge_sha256':digest(cases),'prompt_sha256':digest(PROMPT),'schema_sha256':digest(response_schema()),
            'phase6_code_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in
                map(Path,('src/llm_runtime.py','src/synthetic_challenges.py','scripts/run_llm_phase6.py'))},
            'metrics':None,'comparison':None,'limitations':['Synthetic expectations are authored, not independent customer-call gold.',
                'Real v3 holdout metrics must not be compared numerically with synthetic metrics.']}
    try:
        settings=Settings.from_env(configuration())
    except (ValueError,TypeError):
        report.update(status='blocked',smoke={'status':'unavailable','error':'INVALID_ENVIRONMENT_CONFIGURATION','attempts':0})
        atomic_json(private,report);atomic_json(target,report);print(json.dumps(report,indent=2));return
    result=smoke(settings);report['smoke']=result
    if result['status']!='ok':
        report.update(status='blocked',inference_calls=0,synthetic_evaluation='not_run',streamlit='pending successful LLM evaluation')
        atomic_json(private,report);atomic_json(target,report);print(json.dumps(report,indent=2));return
    report.update(provider=settings.provider.provider,model=settings.provider.model)
    # This authorization covers only these source-code-defined synthetic payloads.
    # No redaction of real records, label import or private permission is asserted.
    permission=dict(owner_authorized=True,deidentification_reviewed=True,
        provider=settings.provider.provider,base_url=settings.provider.base_url,model=settings.provider.model,
        approved_payload_sha256=[digest(c['call']) for c in cases],approved_by='owner_synthetic_only_instruction',
        reference='User explicitly requested genuine inference on independent synthetic challenges; no private inputs.',
        deidentification_reference='Locally authored synthetic text contains no source-corpus data.')
    model=joblib.load('models/weak_tfidf_v3.joblib');records=[]
    for case_number,case in enumerate(cases):
        if case_number and args.pace_seconds:sleep(args.pace_seconds)
        llm=infer(case['call'],settings,permission)
        methods={}
        for name,engine in (('rules',rules),('ml',lambda c:predict(c,model))):
            start=perf_counter();value=engine(case['call'])
            methods[name]={'status':'ok','result':value,'latency_ms':(perf_counter()-start)*1000}
        methods['llm']=llm;records.append(dict(case_id=case['case_id'],truth=case['labels'],methods=methods))
        print(json.dumps({'completed_cases':len(records),'llm_status':llm['status'],'error':llm.get('error')}),flush=True)
        if llm['status']=='unavailable' and llm.get('error') in ('AUTHENTICATION_FAILED','ACCESS_DENIED','MODEL_OR_ROUTE_NOT_FOUND','PROVIDER_CREDIT_REQUIRED'):
            # A provider failure is explicit; do not automatically change destinations.
            report['limitations'].append('Stopped batch at first LLM failure; remaining samples are not evaluated.')
            break
    scored={}
    for method in ('rules','ml','llm'):
        scored[method]={}
        for endpoint in ENDPOINTS:
            mapping={r['case_id']:r for r in records}
            predicted=[mapping[c['case_id']]['methods'][method].get('result',{}).get('labels',{}).get(endpoint,'error') if c['case_id'] in mapping else 'unavailable' for c in cases]
            scored[method][endpoint]=endpoint_metrics([c['labels'][endpoint] for c in cases],predicted)
    common={}
    for endpoint in ENDPOINTS:
        subset=[r for r in records if r['truth'][endpoint] in ('present','absent') and all(r['methods'][m].get('result',{}).get('labels',{}).get(endpoint) in ('present','absent') for m in ('rules','ml','llm'))]
        common[endpoint]={'calls':len(subset),'methods':{m:endpoint_metrics([r['truth'][endpoint] for r in subset],[r['methods'][m]['result']['labels'][endpoint] for r in subset]) for m in ('rules','ml','llm')}}
    report.update(status='complete' if len(records)==len(cases) and all(r['methods']['llm']['status']=='ok' for r in records) else 'incomplete',
        inference_calls=len(records),metrics=scored,comparison=common,
        actual_usage={k:sum(r['methods']['llm']['usage'][k] for r in records) if all(k in r['methods']['llm'].get('usage',{}) for r in records) else None for k in ('prompt_tokens','completion_tokens','total_tokens')},
        measured_latency_ms={r['case_id']:r['methods']['llm']['latency_ms'] for r in records},
        estimated_cost_usd=sum(r['methods']['llm']['estimated_cost_usd'] for r in records) if all(r['methods']['llm']['estimated_cost_usd'] is not None for r in records) else None)
    if any(hashlib.sha256(Path(k).read_bytes()).hexdigest()!=v for k,v in frozen['files'].items()):raise ValueError('ACCEPTED_V3_FREEZE_CHANGED')
    atomic_json(private,dict(report,synthetic_records=records));atomic_json(target,report)
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    try:main()
    except (ValueError,OSError,KeyError,TypeError):raise SystemExit('Phase 6 runner failed safely; check local configuration/artifact bindings. No sensitive values logged.') from None
