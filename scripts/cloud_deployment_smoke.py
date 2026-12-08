"""Source-only deployment verification using one fixed, authorized synthetic call."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import resource
import sys
from time import perf_counter


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--live-llm',action='store_true')
    parser.add_argument('--skip-ml',action='store_true');args=parser.parse_args()
    assert not Path('models').exists() and not Path('.env').exists()
    from streamlit.testing.v1 import AppTest
    from src.deployment_config import runtime_configuration
    from src.app_service import run_method
    from src.synthetic_challenges import challenges
    from src.model_resources import cache_root
    env=runtime_configuration(env=dict(os.environ,APP_DEPLOYMENT_PROFILE='community_cloud'))
    model_cache=cache_root(env)
    cache_existed_before=model_cache.exists()
    files_before=sum(p.is_file() for p in model_cache.rglob('*')) if cache_existed_before else 0
    initial=perf_counter()
    ui=AppTest.from_file(str(Path('cloud_app.py').resolve()),default_timeout=60).run()
    assert not ui.exception
    assert ui.selectbox(key='approach').value=='Compare selected Phase 10'
    assert 'torch' not in sys.modules and 'sentence_transformers' not in sys.modules
    report={'platform':sys.platform,'python':sys.version.split()[0],
            'source_only_startup':'pass','startup_ms':(perf_counter()-initial)*1000,
            'startup_torch_loaded':False,'startup_model_cache_created':not cache_existed_before and model_cache.exists()}
    files_after=sum(p.is_file() for p in model_cache.rglob('*')) if model_cache.exists() else 0
    assert files_before==files_after
    report['startup_model_files_written']=files_after-files_before
    env=runtime_configuration(env=dict(os.environ,APP_DEPLOYMENT_PROFILE='community_cloud'))
    assert env['APP_PRIVATE_LLM_ENABLED']=='false'
    call=next(c['call'] for c in challenges() if c['case_id']=='unverified_balance')
    outcomes={}
    for method in ['phase8_rules']+([] if args.skip_ml else ['ml_final']):
        value=run_method(call,method,env)
        assert value['status']=='ok',value.get('error','inference failed')
        outcomes[method]={k:value.get(k) for k in ('status','latency_ms','provider')}
        outcomes[method]['labels']=value['result']['labels']
    if not args.skip_ml:
        import torch
        from src.model_resources import provision,toxicity_model,nli_model
        assert torch.version.cuda is None
        assert toxicity_model(*provision('toxicity',env)) is toxicity_model(*provision('toxicity',env))
        assert nli_model(*provision('nli',env)) is nli_model(*provision('nli',env))
        warmed=run_method(call,'ml_final',env)
        assert warmed['status']=='ok' and warmed['result']['labels']==outcomes['ml_final']['labels']
        report['same_process_cached_ml_ms']=warmed['latency_ms']
        report.update(torch=torch.__version__,cuda_runtime=torch.version.cuda,
                      cached_resource_identity='pass',peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    # A changed upload is never authorized just by the consent checkbox.
    from copy import deepcopy
    private_like=deepcopy(call);private_like[0]['text']='Modified upload: no external authorization.'
    blocked=run_method(private_like,'llm_final',env,True)
    assert blocked['error']=='PRIVATE_EXTERNAL_PROCESSING_NOT_AUTHORIZED'
    assert run_method(call,'llm_final',env,False)['error']=='EXTERNAL_CONSENT_REQUIRED'
    if args.live_llm:
        value=run_method(call,'llm_final',env,True)
        outcomes['llm_final']={k:value.get(k) for k in ('status','latency_ms','provider')}
        outcomes['llm_final']['labels']=value.get('result',{}).get('labels')
        outcomes['llm_final']['tasks']={name:{k:task.get(k) for k in ('status','error','usage','estimated_cost_usd','attempts')}
            for name,task in value.get('tasks',{}).items()}
    else:
        outcomes['llm_final']={'status':'not_executed','reason':'Live inference requires --live-llm and provider credentials.'}
    report.update(outcomes=outcomes,private_external_calls=0,
                  rejected_experimental_module_loaded='sentence_transformers' in sys.modules)
    assert not report['rejected_experimental_module_loaded']
    print(json.dumps(report,indent=2))
    if args.live_llm and (outcomes['llm_final'].get('status')!='ok' or
        any(v=='unavailable' for v in (outcomes['llm_final'].get('labels') or {}).values())):
        raise SystemExit(2)


if __name__=='__main__':main()
