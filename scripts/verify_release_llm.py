"""One frozen independent synthetic verification; no private call access or tuning."""
from pathlib import Path
import json,hashlib
from time import sleep,perf_counter
import joblib
from src.annotations import atomic_json,now
from src.local_settings import configuration
from src.llm_runtime import Settings,smoke,response_schema as baseline_schema
from src.llm_release import infer,PROMPT,response_schema
from src.release_challenges import challenges
from src.partition import digest
from src.detection_v3 import rules
from src.ml_v3 import predict
from scripts.evaluate_v3 import endpoint_metrics


def main():
    root=Path('results/private');target=root/'release_verification.json'
    if target.exists() or (root/'release_candidate_freeze.json').exists():raise ValueError('BOUNDED_VERIFICATION_EXISTS_NO_RERUN')
    accepted=json.loads((root/'accepted_v3_freeze.json').read_text())
    assert all(hashlib.sha256(Path(k).read_bytes()).hexdigest()==h for k,h in accepted['files'].items())
    cases=challenges();settings=Settings.from_env(configuration())
    frozen={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in map(Path,('src/llm_release.py','src/release_challenges.py','scripts/verify_release_llm.py'))}
    atomic_json(root/'release_candidate_freeze.json',dict(files=frozen,challenge_sha256=digest(cases),prompt_sha256=digest(PROMPT),schema_sha256=digest(response_schema()),at=now()))
    readiness=smoke(settings)
    if readiness['status']!='ok':
        atomic_json(target,dict(status='blocked',smoke=readiness));return
    permission=dict(owner_authorized=True,deidentification_reviewed=True,provider=settings.provider.provider,
        model=settings.provider.model,base_url=settings.provider.base_url,approved_payload_sha256=[digest(c['call']) for c in cases],
        approved_by='owner_bounded_synthetic_release_instruction',reference='Explicit request for independent synthetic verification only')
    model=joblib.load('models/weak_tfidf_v3.joblib');records=[]
    for case in cases:
        if records:sleep(30)
        llm=infer(case['call'],settings,permission);methods={'llm':llm}
        for name,engine in (('rules',rules),('ml',lambda c:predict(c,model))):
            start=perf_counter();result=engine(case['call']);methods[name]=dict(status='ok',result=result,latency_ms=(perf_counter()-start)*1000)
        records.append(dict(case_id=case['case_id'],truth=case['labels'],methods=methods))
        atomic_json(root/'release_verification_partial.json',records)
        print(json.dumps({'done':len(records),'status':llm['status'],'attempts':llm['attempts'],'history':llm.get('attempt_history')}),flush=True)
    metrics={m:{e:endpoint_metrics([r['truth'][e] for r in records],[r['methods'][m].get('result',{}).get('labels',{}).get(e,'error') for r in records]) for e in ('agent_profanity','customer_profanity','privacy_violation')} for m in ('rules','ml','llm')}
    common={}
    for e in metrics['llm']:
        subset=[r for r in records if r['truth'][e] in ('present','absent') and all(r['methods'][m].get('result',{}).get('labels',{}).get(e) in ('present','absent') for m in metrics)]
        common[e]=dict(samples=len(subset),methods={m:endpoint_metrics([r['truth'][e] for r in subset],[r['methods'][m]['result']['labels'][e] for r in subset]) for m in metrics})
    report=dict(design='One exploratory independent synthetic verification after old-synthetic corrections; different samples from original2/12, not a paired improvement estimate',
        cases=len(records),validated=sum(r['methods']['llm']['status']=='ok' for r in records),smoke=readiness,
        metrics=metrics,common_success=common,private_calls_sent=0,
        usage={k:sum(r['methods']['llm'].get('usage',{}).get(k,0) for r in records) for k in ('prompt_tokens','completion_tokens','total_tokens')},
        estimated_cost_usd=sum(r['methods']['llm']['estimated_cost_usd'] for r in records) if all(r['methods']['llm'].get('estimated_cost_usd') is not None for r in records) else None)
    assert all(hashlib.sha256(Path(k).read_bytes()).hexdigest()==h for k,h in frozen.items())
    assert all(hashlib.sha256(Path(k).read_bytes()).hexdigest()==h for k,h in accepted['files'].items())
    atomic_json(target,dict(report,records=records));atomic_json(Path('results/public/release_verification.json'),report)
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
