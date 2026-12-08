"""Read explicit local configuration without logging secrets or changing process state."""
from __future__ import annotations
import os
from pathlib import Path
from typing import Mapping
from dotenv import dotenv_values


def configuration(env: Mapping[str,str] | None=None,path: Path | None=Path('.env')) -> dict[str,str]:
    values={}
    if path is not None and path.is_file():
        if path.stat().st_size>65536:raise ValueError('CONFIG_FILE_TOO_LARGE')
        parsed=dotenv_values(path,interpolate=False)
        values.update({k:v for k,v in parsed.items() if isinstance(v,str) and allowed(k)})
    values.update({k:v for k,v in (os.environ if env is None else env).items() if allowed(k)})
    return values


def allowed(key: str) -> bool:
    return key.startswith(('LLM_','GROQ_','OPENROUTER_','APP_'))
