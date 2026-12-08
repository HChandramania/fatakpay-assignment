"""Bounded task-separated hosted inference; exact-payload permission required."""
from __future__ import annotations

import json
import os
import statistics
import time
from collections import Counter
from pathlib import Path

from src.annotations import atomic_json
from src.llm import check_permission
from src.llm_phase10_split import (
    ExtractionFailure,
    PRIVACY_PROMPT,
    PRIVACY_SCHEMA,
    PROFANITY_PROMPT,
    PROFANITY_SCHEMA,
    classify_privacy,
    classify_profanity,
    validate_profanity_quotes,
)
from src.llm_runtime import (
    ProviderFailure,
    Settings,
    check_config,
    complete,
    content,
    estimated_cost,
    format_request,
    token_usage,
)
from src.local_settings import configuration
from src.partition import digest
from src.phase10_benchmark import ENDPOINTS
from src.evaluation import metrics as endpoint_metrics

MAX_ATTEMPTS = 2
MAX_COST_USD = 0.75
TASKS = {
    "profanity": (PROFANITY_SCHEMA, PROFANITY_PROMPT, 700),
    "privacy": (PRIVACY_SCHEMA, PRIVACY_PROMPT, 1200),
}


def _request(call: list[dict], task: str, settings: Settings,
             permission: dict) -> dict:
    schema, prompt, max_tokens = TASKS[task]
    check_config(settings)
    check_permission(call, settings.provider, permission)
    body = format_request(
        settings.provider.model,
        schema,
        [
            {"role": "system", "content": prompt},
            {"role": "user", "content": json.dumps(call, ensure_ascii=False)},
        ],
        max_tokens,
    )
    history = []
    usage = Counter()
    latency = 0.0
    for attempt in range(MAX_ATTEMPTS):
        started = time.perf_counter()
        try:
            response, provider_attempts = complete(settings, body)
            for key, value in token_usage(response).items():
                usage[key] += value
            result = content(response)
            parsed = (
                classify_profanity(result, call)
                if task == "profanity"
                else classify_privacy(result, call)
            )
            if task == "profanity":
                validate_profanity_quotes(parsed, call)
            latency += (time.perf_counter() - started) * 1000
            history.append({
                "attempt": attempt + 1,
                "status": "validated",
                "provider_attempts": provider_attempts,
            })
            return {
                "status": "ok",
                "result": parsed,
                "latency_ms": latency,
                "attempts": attempt + 1,
                "attempt_history": history,
                "usage": dict(usage),
                "estimated_cost_usd": estimated_cost(usage, settings),
            }
        except ProviderFailure as error:
            latency += (time.perf_counter() - started) * 1000
            history.append({
                "attempt": attempt + 1,
                "status": "provider_failure",
                "code": error.code,
            })
            return {
                "status": "unavailable",
                "error": error.code,
                "latency_ms": latency,
                "attempts": attempt + 1,
                "attempt_history": history,
                "usage": dict(usage),
                "estimated_cost_usd": estimated_cost(usage, settings),
            }
        except (ExtractionFailure, ValueError, TypeError, KeyError, AttributeError, IndexError) as error:
            latency += (time.perf_counter() - started) * 1000
            code = error.code if isinstance(error, ExtractionFailure) else "OUTPUT_VALIDATION_FAILED"
            history.append({"attempt": attempt + 1, "status": "validation_failure", "code": code})
            if attempt + 1 == MAX_ATTEMPTS:
                return {
                    "status": "error",
                    "error": "OUTPUT_VALIDATION_FAILED",
                    "validation_codes": [item["code"] for item in history],
                    "latency_ms": latency,
                    "attempts": attempt + 1,
                    "attempt_history": history,
                    "usage": dict(usage),
                    "estimated_cost_usd": estimated_cost(usage, settings),
                }
            body["messages"].append({
                "role": "system",
                "content": "Correct the previous output. Local validation codes: "
                + code
                + ". Return the complete required JSON. Use exact unique quotes and valid original speaker/utterance references. Do not invent events.",
            })
    raise AssertionError("bounded validation loop exhausted unexpectedly")


