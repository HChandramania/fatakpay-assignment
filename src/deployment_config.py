"""Normalize flat Streamlit Secrets without exposing or persisting their values."""
import os
from src.local_settings import configuration, allowed


def runtime_configuration(secrets=None, env=None):
    process=os.environ if env is None else env
    values=configuration(env=process)
    for key,value in (secrets or {}).items():
        if not allowed(key):continue
        if isinstance(value,bool):values[key]='true' if value else 'false'
        elif isinstance(value,(str,int,float)):values[key]=str(value)
    values.update({k:v for k,v in process.items() if allowed(k)})
    if values.get('APP_DEPLOYMENT_PROFILE')=='community_cloud':
        # Community Cloud is a synthetic-only demonstration, even if misconfigured.
        values['APP_PRIVATE_LLM_ENABLED']='false'
        values.pop('LLM_PERMISSION_FILE',None)
    return values
