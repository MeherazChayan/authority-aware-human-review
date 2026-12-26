"""Run the saved-result checks, without relying on external LLM inference."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Replay saved AgentDojo sandbox traces.")
    args = parser.parse_args()
    commands = [
        ["-m", "unittest", "discover", "-s", "tests", "-v"],
        ["verify_results.py"],
        ["verify_clustering.py"],
        ["verify_final.py"],
        ["verify_upgrade.py"],
        ["verify_priority.py"],
        ["verify_authority_stress.py"],
        ["-m", "prototype.http_test"],
    ]
    if args.live:
        commands += [["verify_live_agentdojo.py"], ["verify_blind_live.py"]]
    for cmd in commands:
        print("\n>>> python", " ".join(cmd), flush=True)
        subprocess.run([sys.executable, *cmd], cwd=ROOT, check=True)
    print("\nPASS: all requested verification checks completed.")

if __name__ == "__main__":
    main()
