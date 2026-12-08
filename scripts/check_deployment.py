"""Public-file staging smoke: no credentials, corpus, annotations or trained models."""
from __future__ import annotations
import json
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from src.annotations import atomic_json


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--attempt',type=int,default=1);args=parser.parse_args()
    if not 1<=args.attempt<=99:raise ValueError('ATTEMPT_INVALID')
    root=Path.cwd();stage=root/('results/private/deployment_probe' if args.attempt==1 else f'results/private/deployment_probe_{args.attempt:02}')
    if stage.exists():raise ValueError('DEPLOYMENT_PROBE_EXISTS_NO_OVERWRITE')
    stage.mkdir(parents=True)
    public=[Path('app.py'),Path('requirements.txt'),Path('.streamlit/config.toml')]
    public+=list(Path('src').glob('*.py'))+list(Path('results/public').glob('*.json'))
    for path in public:
        dest=stage/path;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(path,dest)
    script='''from pathlib import Path
import json,os
from streamlit.testing.v1 import AppTest
for key in list(os.environ):
 if key.startswith(('LLM_','GROQ_','OPENROUTER_','APP_')):os.environ.pop(key,None)
at=AppTest.from_file(Path('app.py').resolve(),default_timeout=30).run()
assert not at.exception
at.button(key='analyze').click().run()
assert not at.exception
r=at.session_state['analysis_results']
assert r['rules']['status']=='ok'
assert r['ml']['status']=='unavailable'
assert r['llm']['status']=='unavailable'
assert not Path('.env').exists() and not Path('models').exists() and not Path('results/private').exists()
print(json.dumps({'public_staging_startup':'pass','synthetic_regex':'pass','missing_model_handling':'pass','missing_llm_consent_handling':'pass','credentials_or_private_data_packaged':False}))
'''
    (stage/'probe.py').write_text(script)
    result=subprocess.run([sys.executable,'probe.py'],cwd=stage,capture_output=True,text=True,timeout=60)
    # Only stdout from the synthetic probe is retained publicly; framework warnings stay private.
    if result.returncode:raise ValueError('PUBLIC_STAGING_SMOKE_FAILED')
    summary=json.loads(result.stdout.strip().splitlines()[-1])
    atomic_json(root/('results/private/deployment_readiness.json' if args.attempt==1 else f'results/private/deployment_readiness_{args.attempt:02}.json'),dict(summary,files_staged=len(public)))
    print(json.dumps(summary))


if __name__=='__main__':
    try:main()
    except (OSError,ValueError,subprocess.SubprocessError):raise SystemExit('Deployment readiness smoke failed; no private content logged.') from None
