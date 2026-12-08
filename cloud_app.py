"""Community Cloud entrypoint: model downloads and loading happen only on ML demand."""
import os
from pathlib import Path
import runpy

os.environ.setdefault('HF_HUB_DISABLE_TELEMETRY','1')
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
os.environ.setdefault('OMP_NUM_THREADS','2')
os.environ.setdefault('MKL_NUM_THREADS','2')
previous=os.environ.get('APP_DEPLOYMENT_PROFILE')
os.environ['APP_DEPLOYMENT_PROFILE']='community_cloud'
try:
    runpy.run_path(str(Path(__file__).with_name('app.py')),run_name='__main__')
finally:
    if previous is None:os.environ.pop('APP_DEPLOYMENT_PROFILE',None)
    else:os.environ['APP_DEPLOYMENT_PROFILE']=previous
