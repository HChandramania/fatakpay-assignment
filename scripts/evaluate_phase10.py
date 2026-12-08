"""Freeze and compare Phase 10 synthetic-only local detector candidates."""
from __future__ import annotations

import gc
import hashlib
import json
import statistics
import time
from collections import Counter
from pathlib import Path

import joblib

from scripts.evaluate_phase8 import metrics
from scripts.evaluate_phase8_toxicity import scores as toxicity_scores
from src.annotations import atomic_json
from src.detection_phase8 import rules as phase8_rules
from src.detection_v3 import rules as v3_rules
from src.evaluation import metrics as endpoint_metrics
from src.ml_phase8 import predict as embedding_predict
from src.ml_nli_phase10 import (
    EVENTS,
    MODEL_ID,
    MODEL_REVISION,
    assemble_result,
    load_model,
    score_call,
)
from src.ml_v3 import predict as v3_ml_predict
from src.phase10_benchmark import ENDPOINTS, challenges

ROOT = Path("results/private")
PUBLIC = Path("results/public/phase10_detector_evaluation_v2.json")
PRIVATE = ROOT / "phase10_detector_evaluation_v2.json"
FROZEN = ROOT / "phase10_synthetic_benchmark.json"
PREDICTIONS = ROOT / "phase10_detector_predictions_v2.json"
TOXICITY_RAW = ROOT / "phase10_toxicity_scores_v2.json"
NLI_RAW = ROOT / "phase10_nli_scores_v2.json"
THRESHOLD_GRID = (0.35, 0.5, 0.65, 0.8)
TOXICITY_PROFILES = {
    "toxicity_only": ("toxicity",),
    "insult_only": ("insult",),
    "obscene_only": ("obscene",),
    "toxicity_insult": ("toxicity", "insult"),
    "toxicity_insult_obscene": ("toxicity", "insult", "obscene"),
}
BASELINE_SIGNALS = ("toxicity", "obscene", "insult", "threat", "severe_toxicity")


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()


def _freeze() -> tuple[list[dict], str]:
    cases = challenges()
    digest = hashlib.sha256(_canonical(cases)).hexdigest()
    if FROZEN.exists():
        frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
        if frozen.get("sha256") != digest:
            raise ValueError("PHASE10_BENCHMARK_SOURCE_DIFFERS_FROM_FROZEN_COPY")
        return frozen["cases"], digest
    atomic_json(FROZEN, {
        "version": "phase10-balanced-synthetic-v1",
        "sha256": digest,
        "authorship": "Independently authored synthetic development/evaluation scenarios; no corpus-derived text and no claimed human review.",
        "cases": cases,
    })
    return cases, digest


def _measurements(values: list[float]) -> dict:
    ordered = sorted(values)
    if not ordered:
        return {"runs": 0, "median_ms": None, "p95_ms": None}
    return {
        "runs": len(ordered),
        "median_ms": float(statistics.median(ordered)),
        "p95_ms": float(ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))]),
    }


def _evaluate(cases: list[dict], labels: dict[str, dict[str, str]],
              partition: str) -> dict:
    selected = [case for case in cases if case["partition"] == partition]
    return {
        endpoint: endpoint_metrics(
            [case["labels"][endpoint] for case in selected],
            [labels[case["case_id"]][endpoint] for case in selected],
        )
        for endpoint in ENDPOINTS
    }


def _f1_key(result: dict, threshold: float) -> tuple[float, float, float, float]:
    return (
        result["f1"] if result["f1"] is not None else -1.0,
        result["recall"] if result["recall"] is not None else -1.0,
        result["precision"] if result["precision"] is not None else -1.0,
        threshold,
    )


def _tox_labels(raw: dict[str, list[dict]], cases: list[dict],
                signals: tuple[str, ...], threshold: float) -> dict[str, dict[str, str]]:
    labels = {}
    for case in cases:
        predicted = dict.fromkeys(ENDPOINTS, "absent")
        for index, turn in enumerate(case["call"]):
            endpoint = "agent_profanity" if turn["speaker"] == "Agent" else "customer_profanity"
            score = max(raw[case["case_id"]][index][name] for name in signals)
            if score >= threshold:
                predicted[endpoint] = "present"
        predicted["privacy_violation"] = "unavailable"
        labels[case["case_id"]] = predicted
    return labels


def _select_toxicity(cases: list[dict], raw: dict[str, list[dict]]) -> dict:
    development = [case for case in cases if case["partition"] == "development"]
    selected = {}
    for endpoint in ("agent_profanity", "customer_profanity"):
        candidates = []
        for profile, signals in TOXICITY_PROFILES.items():
            for threshold in THRESHOLD_GRID:
                labels = _tox_labels(raw, development, signals, threshold)
                result = endpoint_metrics(
                    [case["labels"][endpoint] for case in development],
                    [labels[case["case_id"]][endpoint] for case in development],
                )
                candidates.append({
                    "profile": profile,
                    "signals": list(signals),
                    "threshold": threshold,
                    "development_metrics": result,
                })
        selected[endpoint] = max(
            candidates,
            key=lambda item: _f1_key(item["development_metrics"], item["threshold"]),
        )
    return selected


def _raw_profile_labels(cases: list[dict], raw: dict[str, list[dict]],
                        selection: dict) -> dict[str, dict[str, str]]:
    labels = {}
    for endpoint, config in selection.items():
        one = _tox_labels(raw, cases, tuple(config["signals"]), config["threshold"])
        for case in cases:
            labels.setdefault(case["case_id"], {
                "agent_profanity": "absent",
                "customer_profanity": "absent",
                "privacy_violation": "unavailable",
            })
            labels[case["case_id"]][endpoint] = one[case["case_id"]][endpoint]
    return labels


def _select_nli_thresholds(cases: list[dict], raw: dict[str, dict]) -> dict[str, float]:
    development = [case for case in cases if case["partition"] == "development"]
    thresholds = {event: 0.5 for event in EVENTS}
    tunable = (
        "verification_request",
        "verification_response",
        "verification_acceptance",
        "verification_failure",
        "customer_specific_financial_disclosure",
    )
    for _ in range(2):
        for event in tunable:
            candidates = []
            for threshold in THRESHOLD_GRID:
                trial = dict(thresholds)
                trial[event] = threshold
                predicted = {
                    case["case_id"]: assemble_result(case["call"], raw[case["case_id"]], trial)["labels"]["privacy_violation"]
                    for case in development
                }
                result = endpoint_metrics(
                    [case["labels"]["privacy_violation"] for case in development],
                    [predicted[case["case_id"]] for case in development],
                )
                candidates.append((result, threshold))
            thresholds[event] = max(candidates, key=lambda pair: _f1_key(pair[0], pair[1]))[1]
    return thresholds


def _status_evidence(result: dict, call: list[dict]) -> dict:
    checked = 0
    valid = 0
    for endpoint_spans in result.get("event_spans", {}).values():
        for item in endpoint_spans:
            checked += 1
            utterance_id = item.get("utterance_id")
            start = item.get("start")
            end = item.get("end")
            if (isinstance(utterance_id, int) and 0 <= utterance_id < len(call)
                    and isinstance(start, int) and isinstance(end, int)
                    and 0 <= start < end <= len(call[utterance_id]["text"])):
                valid += 1
    for endpoint, utterance_ids in result.get("evidence", {}).items():
        expected_speaker = {
            "agent_profanity": "Agent",
            "customer_profanity": "Customer",
            "privacy_violation": "Agent",
        }.get(endpoint)
        for utterance_id in utterance_ids:
            checked += 1
            if (isinstance(utterance_id, int) and 0 <= utterance_id < len(call)
                    and call[utterance_id]["speaker"] == expected_speaker):
                valid += 1
    return {"span_count": checked, "grounded_span_count": valid,
            "structural_grounding_rate": valid / checked if checked else None}


def _common_success(cases: list[dict], predictions: dict, methods: tuple[str, ...]) -> dict:
    output = {}
    for endpoint in ENDPOINTS:
        selected = [
            case for case in cases
            if case["partition"] == "evaluation"
            and case["labels"][endpoint] in ("present", "absent")
            and all(predictions[case["case_id"]][method].get(endpoint) in ("present", "absent")
                    for method in methods)
        ]
        output[endpoint] = {
            "calls": len(selected),
            "methods": {
                method: endpoint_metrics(
                    [case["labels"][endpoint] for case in selected],
                    [predictions[case["case_id"]][method][endpoint] for case in selected],
                )
                for method in methods
            },
        }
    return output


def _windows_memory() -> dict:
    try:
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
                ("PrivateUsage", ctypes.c_size_t),
            ]

        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        process = ctypes.windll.kernel32.GetCurrentProcess()
        psapi = ctypes.WinDLL("psapi.dll")
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        if psapi.GetProcessMemoryInfo(process, ctypes.byref(counters), counters.cb):
            return {
                "current_working_set_mb": round(counters.WorkingSetSize / 1024**2, 1),
                "peak_working_set_mb": round(counters.PeakWorkingSetSize / 1024**2, 1),
                "private_commit_mb": round(counters.PrivateUsage / 1024**2, 1),
            }
    except (AttributeError, OSError):
        return {"measurement": "unavailable"}
    return {"measurement": "unavailable"}


def main() -> None:
    outputs = (PUBLIC, PRIVATE, PREDICTIONS, TOXICITY_RAW, NLI_RAW)
    if any(path.exists() for path in outputs):
        raise ValueError("PHASE10_EVALUATION_ARTIFACT_EXISTS_NO_OVERWRITE")
    cases, benchmark_hash = _freeze()
    development = [case for case in cases if case["partition"] == "development"]
    evaluation = [case for case in cases if case["partition"] == "evaluation"]
    support = {
        part: {
            endpoint: dict(Counter(case["labels"][endpoint] for case in cases if case["partition"] == part))
            for endpoint in ENDPOINTS
        }
        for part in ("development", "evaluation")
    }
    predictions: dict[str, dict] = {
        case["case_id"]: {
            "truth": case["labels"],
            "methods": {},
            "evidence_integrity": {},
        }
        for case in cases
    }
    timings: dict[str, list[float]] = {}
    ml_artifact = joblib.load("models/weak_tfidf_v3.joblib")
    for case in cases:
        started = time.perf_counter()
        v3 = v3_rules(case["call"])
        timings.setdefault("v3_regex", []).append((time.perf_counter() - started) * 1000)
        started = time.perf_counter()
        phase8 = phase8_rules(case["call"])
        timings.setdefault("phase8_regex", []).append((time.perf_counter() - started) * 1000)
        started = time.perf_counter()
        v3_ml = v3_ml_predict(case["call"], ml_artifact)
        timings.setdefault("v3_ml_tfidf", []).append((time.perf_counter() - started) * 1000)
        predictions[case["case_id"]]["methods"].update({
            "v3_regex": v3["labels"],
            "phase8_regex": phase8["labels"],
            "v3_ml_tfidf": v3_ml["labels"],
        })
        predictions[case["case_id"]]["evidence_integrity"].update({
            "v3_regex": _status_evidence(v3, case["call"]),
            "phase8_regex": _status_evidence(phase8, case["call"]),
            "v3_ml_tfidf": _status_evidence(v3_ml, case["call"]),
        })

    toxicity_model = __import__("detoxify").Detoxify("original", device="cpu")
    toxicity_raw = {}
    toxicity_times = []
    for case in cases:
        started = time.perf_counter()
        toxicity_raw[case["case_id"]] = toxicity_scores(toxicity_model, case["call"])
        toxicity_times.append((time.perf_counter() - started) * 1000)
    selected_toxicity = _select_toxicity(cases, toxicity_raw)
    selected_labels = _raw_profile_labels(cases, toxicity_raw, selected_toxicity)
    baseline_labels = _raw_profile_labels(
        cases,
        toxicity_raw,
        {
            endpoint: {"signals": list(BASELINE_SIGNALS), "threshold": 0.75}
            for endpoint in ("agent_profanity", "customer_profanity")
        },
    )
    for case in cases:
        predictions[case["case_id"]]["methods"]["detoxify_phase8_threshold_0_75"] = baseline_labels[case["case_id"]]
        predictions[case["case_id"]]["methods"]["detoxify_phase10_selected"] = selected_labels[case["case_id"]]
    atomic_json(TOXICITY_RAW, toxicity_raw)
    del toxicity_model
    gc.collect()

    embedding_artifact = joblib.load("models/phase8_embedding.joblib")
    embedding_times = []
    for case in cases:
        started = time.perf_counter()
        result = embedding_predict(case["call"], embedding_artifact)
        embedding_times.append((time.perf_counter() - started) * 1000)
        predictions[case["case_id"]]["methods"]["phase8_embedding"] = result["labels"]
        predictions[case["case_id"]]["evidence_integrity"]["phase8_embedding"] = _status_evidence(result, case["call"])
    del embedding_artifact
    gc.collect()

    nli_start = time.perf_counter()
    nli_model = load_model(local_files_only=True, cache_dir="results/private/phase10_hf_cache")
    nli_cold_start_ms = (time.perf_counter() - nli_start) * 1000
    nli_raw = {}
    nli_times = []
    for case in cases:
        started = time.perf_counter()
        nli_raw[case["case_id"]] = score_call(case["call"], nli_model, batch_size=4)
        nli_times.append((time.perf_counter() - started) * 1000)
    thresholds = _select_nli_thresholds(cases, nli_raw)
    nli_evidence = {}
    nli_runtime_memory = _windows_memory()
    for case in cases:
        result = assemble_result(case["call"], nli_raw[case["case_id"]], thresholds)
        predictions[case["case_id"]]["methods"]["ml_nli_privacy"] = {
            "agent_profanity": "unavailable",
            "customer_profanity": "unavailable",
            "privacy_violation": result["labels"]["privacy_violation"],
        }
        predictions[case["case_id"]]["evidence_integrity"]["ml_nli_privacy"] = _status_evidence(result, case["call"])
        nli_evidence[case["case_id"]] = result["event_spans"]
    atomic_json(NLI_RAW, nli_raw)
    del nli_model
    gc.collect()

    evaluation_labels = {
        method: {
            case["case_id"]: predictions[case["case_id"]]["methods"][method]
            for case in cases
        }
        for method in (
            "v3_regex", "phase8_regex", "v3_ml_tfidf",
            "detoxify_phase8_threshold_0_75", "detoxify_phase10_selected",
            "phase8_embedding", "ml_nli_privacy",
        )
    }
    method_report = {}
    for method, labels in evaluation_labels.items():
        method_report[method] = _evaluate(cases, labels, "evaluation")
    for endpoint in ("agent_profanity", "customer_profanity"):
        method_report["detoxify_phase10_selected"][endpoint]["selected_development_configuration"] = selected_toxicity[endpoint]
    method_report["ml_nli_privacy"]["privacy_violation"]["selected_development_thresholds"] = thresholds

    report = {
        "status": "complete",
        "benchmark_sha256": benchmark_hash,
        "authorship": "Independent synthetic authorship; no private calls, no corpus-derived text, and no claim of human-reviewed gold.",
        "development_cases": len(development),
        "evaluation_cases": len(evaluation),
        "class_support": support,
        "methods": method_report,
        "common_success_subsets": {
            "v3_regex_vs_phase8_regex_vs_v3_ml": _common_success(
                cases, {key: value["methods"] for key, value in predictions.items()},
                ("v3_regex", "phase8_regex", "v3_ml_tfidf"),
            ),
            "profanity_candidates": {
                endpoint: _common_success(
                    cases, {key: value["methods"] for key, value in predictions.items()},
                    ("phase8_regex", "v3_ml_tfidf", "detoxify_phase8_threshold_0_75", "detoxify_phase10_selected"),
                )[endpoint]
                for endpoint in ("agent_profanity", "customer_profanity")
            },
            "privacy_candidates": _common_success(
                cases, {key: value["methods"] for key, value in predictions.items()},
                ("phase8_regex", "v3_ml_tfidf", "phase8_embedding", "ml_nli_privacy"),
            )["privacy_violation"],
        },
        "latency": {
            "v3_regex": _measurements(timings["v3_regex"]),
            "phase8_regex": _measurements(timings["phase8_regex"]),
            "v3_ml_tfidf": _measurements(timings["v3_ml_tfidf"]),
            "detoxify_phase10_selected": _measurements(toxicity_times),
            "phase8_embedding": _measurements(embedding_times),
            "ml_nli_privacy": {
                **_measurements(nli_times),
                "cold_model_load_ms": nli_cold_start_ms,
                "model_id": MODEL_ID,
                "revision": MODEL_REVISION,
                "weight_file_bytes": 567605820,
                "parameters": 141897219,
                "license": "Apache-2.0",
                "runtime_memory": nli_runtime_memory,
            },
        },
        "detoxify": {
            "model": "unitary/toxic-bert original",
            "phase8_baseline_threshold": 0.75,
            "phase8_baseline_signals": list(BASELINE_SIGNALS),
            "selected_development_only": selected_toxicity,
            "scores_recorded": ["toxicity", "insult", "obscene", "threat", "severe_toxicity", "identity_attack"],
        },
        "nli": {
            "selected_development_thresholds": thresholds,
            "preceding_context_turns": 2,
            "role_constraints": {"verification_request": "Agent", "verification_response": "Customer", "verification_acceptance": "Agent", "customer_specific_financial_disclosure": "Agent"},
            "failure_events_prevent_successful_verification_pairing": True,
            "chronology_and_evidence_spans": "deterministic aggregation over NLI-selected event clauses",
            "event_spans": nli_evidence,
        },
        "evidence_integrity": {
            method: {
                "evaluation_span_or_evidence_count": sum(
                    predictions[case["case_id"]]["evidence_integrity"].get(method, {}).get("span_count", 0)
                    for case in evaluation
                ),
                "evaluation_grounded_count": sum(
                    predictions[case["case_id"]]["evidence_integrity"].get(method, {}).get("grounded_span_count", 0)
                    for case in evaluation
                ),
                "definition": "Evidence indices must reference existing utterances and match speaker role; character spans must be in bounds. This is structural grounding, not semantic correctness.",
            }
            for method in (
                "v3_regex", "phase8_regex", "v3_ml_tfidf",
                "phase8_embedding", "ml_nli_privacy",
            )
        },
        "limitations": [
            "The synthetic benchmark is independently authored but not independently human-reviewed gold.",
            "No original private conversations were evaluated in this Phase 10 experiment.",
            "The NLI candidate is English-language and the CPU performance is measured on this host only.",
            "Structural span grounding does not establish semantic correctness of a classifier decision.",
            "Frozen exploratory and Phase 8 benchmark artifacts were not modified.",
        ],
    }
    atomic_json(PREDICTIONS, predictions)
    atomic_json(PRIVATE, {"report": report, "predictions": predictions})
    atomic_json(PUBLIC, report)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
