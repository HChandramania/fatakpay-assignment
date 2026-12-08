"""Fail closed on unexpected Git candidates; do not print private paths or content."""
from __future__ import annotations

import argparse
from pathlib import PurePosixPath
import subprocess

PUBLIC_ROOT = {"requirements-dev.txt",".gitattributes","cloud_app.py",".gitignore", ".env.example", "AGENTS.md", "PRD.md", "TRD.md", "PROGRESS.md", "README.md",
               "AI_ML_Engineer_Assignment_Loan_Collection (2).md", "requirements.txt", "pytest.ini", "app.py", "Dockerfile", ".dockerignore", "requirements-report.txt"}
PUBLIC_DOCS = {"STREAMLIT_DEPLOYMENT.md","PHASE_10_PERFORMANCE_REPORT.md", "PHASE_10_TECHNICAL_REPORT.md","DATASET_AUDIT.md", "ANNOTATION_GUIDELINES.md", "PHASE_1_REPORT.md", "ANNOTATION_ACCELERATION.md", "PHASE_1B_REPORT.md", "ANNOTATION_GUIDELINES_V2.md", "ANNOTATION_CONSISTENCY_AUDIT.md", "ANNOTATION_GUIDELINES_V3.md", "CORRECTIVE_IMPLEMENTATION_REPORT.md", "LLM_PROVIDER_SETUP.md", "LLM_EVALUATION_REPORT.md", "COMPARATIVE_EVALUATION_REPORT.md", "DEPLOYMENT_READINESS.md", "TECHNICAL_REPORT.md", "RELEASE_READINESS_REPORT.md", "PERFORMANCE_IMPROVEMENT_REPORT.md", "FINAL_COMPARATIVE_EVALUATION_REPORT.md", "FINAL_ASSIGNMENT_REQUIREMENTS_AUDIT.md"}


def public_path(path: str) -> bool:
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts:
        return False
    if path in {".streamlit/secrets.toml.example","results/public/phase10_full_corpus_summary_v2.json","results/public/phase10_completion_final.json", "results/public/phase10_hybrid_evaluation.json","output/pdf/technical_report_phase10.pdf", "output/release/submission_phase10.zip", "results/public/phase10_completion.json", "results/public/phase10_full_corpus_summary.json", "results/public/phase10_content_audit.json","results/public/release_verification.json", "results/public/release_content_audit.json", "output/pdf/technical_report.pdf", "output/release/submission_source.zip", ".streamlit/config.toml", 'results/public/llm_phase6_03.json', 'results/public/llm_phase6_04.json', 'results/public/llm_phase6_05.json', 'results/public/llm_phase6_06.json', 'results/public/llm_phase6_07.json', 'results/public/llm_phase6_08.json', 'results/public/llm_phase6_09.json', 'results/public/phase8_synthetic_evaluation.json', 'results/public/phase8_embedding_original_evaluation.json', 'results/public/phase8_toxicity_original_evaluation.json', 'results/public/phase8_llm_synthetic_evaluation.json'} or path in PUBLIC_ROOT or path in ("tests/fixtures/synthetic_call.json", "src/annotation_ui.html", ".githooks/pre-commit", "results/public/evaluation_v2.json", "results/public/evaluation_v3.json", "results/public/llm_phase6_01.json", "results/public/llm_phase6_02.json"):
        return True
    if len(p.parts) == 2 and p.parts[0] == "docs" and p.name in PUBLIC_DOCS:
        return True
    return (len(p.parts) >= 2 and p.parts[0] in ("src", "scripts", "tests")
            and p.suffix == ".py" and not any(part.startswith(".") or part in ("private", "data", "logs", "__pycache__") for part in p.parts))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--staged", action="store_true")
    args = parser.parse_args()
    command = ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"] if args.staged else ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"]
    paths = [p for p in subprocess.check_output(command).decode("utf-8").split("\0") if p]
    blocked = sum(not public_path(p) for p in paths)
    print(f"Public path guard: {len(paths)} candidates; {blocked} blocked.")
    if blocked:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
