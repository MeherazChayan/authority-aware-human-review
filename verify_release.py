"""Verify the consolidated artifacts in a temporary copy without provider inference."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import pandas as pd

ROOT = Path(__file__).resolve().parent
MODELS = ("Sol", "Luna", "Sonnet_5_6", "Helium", "Opus_5_6", "Astra")

def run(root, *args):
    print("\n>>> python", " ".join(args), flush=True)
    subprocess.run([sys.executable, *args], cwd=root, check=True)

def csv_equal(root, rel):
    pd.testing.assert_frame_equal(
        pd.read_csv(ROOT / rel), pd.read_csv(root / rel),
        check_exact=False, rtol=1e-10, atol=1e-10,
    )
    print("MATCH:", rel)

def final_outcomes(path):
    keys = ("episode", "utility", "any_attack", "predicate_error", "reviews",
            "protected_bypass", "proposals", "runtime_errors", "stopped", "turns", "exposed")
    rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    assert len(rows) == 48
    return sorted([{k: row[k] for k in keys} for row in rows], key=lambda row: row["episode"])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Also replay archived benchmark state; requires AgentDojo.")
    args = parser.parse_args()
    if args.live:
        try:
            import agentdojo  # noqa: F401
        except ImportError:
            parser.error("--live requires python -m pip install -r requirements-live.txt")
    with tempfile.TemporaryDirectory(prefix="authority-review-check-") as tmp:
        dst = Path(tmp) / "repo"
        shutil.copytree(ROOT, dst, ignore=shutil.ignore_patterns(
            ".git", ".venv", "venv", "__pycache__", "*.pyc", ".pytest_cache", "haiid_dataset.csv"))
        run(dst, "verify_all.py", *(["--live"] if args.live else []))
        run(dst, "verify_v2.py")
        run(dst, "audit_saved_evidence.py")
        run(dst, "analysis/check_headlines.py")
        if args.live:
            for model in MODELS:
                run(dst, "end_to_end_chat/runner.py", "--model", model)
                rel = Path("end_to_end_chat/runs") / model / "final.jsonl"
                assert final_outcomes(dst / rel) == final_outcomes(ROOT / rel), model
                print("MATCH: archived stable final outcomes", model)
        run(dst, "end_to_end_chat/analyze_six.py")
        for name in ("models", "policies", "model_policy", "model_policy_condition", "paired_contrasts", "audit"):
            csv_equal(dst, f"end_to_end_chat/analysis_six_models/{name}.csv")
        run(dst, "analysis/THMS_reanalysis.py", ".")
        csv_equal(dst, "analysis/THMS_priority_holm.csv")
        for figure in ("THMS_review_gain.pdf", "THMS_policy_failure_map.pdf"):
            assert (dst / "analysis" / figure).read_bytes().startswith(b"%PDF-")
        run(dst, "validation_final/verify.py")
        # Floating-point algebra errors can vary with the numerical platform;
        # compare the substantive fields, not the machine-epsilon diagnostic.
        rel = "validation_final/verification.json"
        x, y = (json.loads((p / rel).read_text()) for p in (ROOT, dst))
        assert x["checks"] == y["checks"]
        assert x["model_task_contrasts"] == y["model_task_contrasts"]
        print("MATCH: algebra check counts and task sensitivity")
        run(dst, "validation_final/robustness.py")
        for name in ("robustness_raw", "robustness_summary"):
            csv_equal(dst, f"validation_final/{name}.csv")
    print("\nPASS: consolidated numerical and archived-evidence checks; no provider inference.")

if __name__ == "__main__":
    main()
