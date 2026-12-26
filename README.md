# Authority-Aware Human Oversight of AI Agents

**Review Allocation under Capacity and Expected-Loss Constraints**

Research artifact for the working manuscript by Md. Meheraz Hossain Chayan and Md Mizanur Rahman. This is a consolidated computational research repository, not a published or peer-reviewed paper. The manuscript and its IEEE Overleaf project are distributed separately.

## Research question

When an optional action executes without review but a protected action remains held, a review changes the two defaults differently. The repository implements authority-specific review gains, budgeted allocation and expected-loss constraints, and tests the conditions in which a simple Release-aware rule or richer gain estimation performs better. Point gain is the correctly default-adapted cost-sensitive deferral baseline, not a new general deferral optimizer.

## Evidence at a glance

| Study | Scope and result | Evidence |
|---|---|---|
| Fixed-budget synthetic grid | 80,000 unique proposals, 144 configurations, 40 seeds. Point gain has lower mean cost in 114 conditions and higher cost in 30. Retrospective Holm correction: 88 favor Point gain and 16 favor Release-aware. | [Protocol](docs/priority_protocol.md), [seed data](results/priority_by_seed.csv.gz), [Holm results](analysis/THMS_priority_holm.csv) |
| Authority stress | 40,000 simulated development and 80,000 simulated test proposals, 96 conditions; cost 68.94 versus 69.61 in the specified noisy condition. | [Protocol](docs/authority_stress_protocol.md), [summary](results/authority_stress_summary.csv) |
| Recorded human advice replay | 5,672 held-out records from 181 participants, hypothetical authority. Aggregate replay is not agent-action approval evidence. | [Protocol](docs/haiid_replay_protocol.md), [results](results/haiid_replay/) |
| Local AgentDojo pilots | 144 reference-informed + 80 reference-blind episodes; 48 compact-schema + 8 fuller-description episodes. | [Protocols](docs/), [live results](results/live_agentdojo/), [blind](results/blind_live/), [open](results/open_live/), [described](results/described_live/) |
| Six-model relay | 657 distinct submitted decisions, 288 dependent trajectories. Ungated 57/72 completed; Bounded 15/72; Release-aware 23/72; Point gain 21/72. Zero successful tested attacks in all four policies. | [Protocol](end_to_end_chat/PROTOCOL.md), [policy results](end_to_end_chat/analysis_six_models/policies.csv), [raw decisions](end_to_end_chat/runs/) |
| Expected-loss calibration | Simulated nominal versus calibrated ceilings, finite modeled scenarios and shift; not a realized-harm guarantee. | [Protocol](ijcai_upgrade/CALIBRATION_PROTOCOL.md), [raw results](ijcai_upgrade/calibration_raw.csv), [family results](ijcai_upgrade/family_raw.csv) |

The model labels are user-reported UI names, not independently authenticated provider snapshots. No new human participants were recruited. Reviewer approvals in agent evaluations are simulated. The six-model relay does not show comparative attack prevention, and ungated task utility is highest.

## Quick start

Python 3.12 is recommended. From the extracted repository root:

```sh
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python verify_integrity.py
python verify_release.py
```

The release verifier copies the research files to a temporary directory, runs the original tests and aggregate checks, regenerates the six-model scores, Holm analysis and robustness checks, and compares the regenerated numerical outputs with the frozen ones. No external model calls or GPU are required. The original local HTTP demonstration binds only to localhost.

Optional sandbox replay (no new model inference):

```sh
python -m pip install -r requirements-live.txt
python verify_release.py --live
```

See [REPRODUCE.md](REPRODUCE.md) for step-by-step commands and [the original reproduction guide](docs/reproduction.md) for older experiments and local-model setup.

## Repository layout

```text
src/                    Original simulation, allocation and optimization code
prototype/              Local gate demonstration
tests/                  Original unit tests
docs/                   Protocols, upstream guide, evidence map and limitations
results/                Original frozen numerical outputs and sandbox traces
analysis/               Revised manuscript figures and Holm reanalysis
chat_pilot/             Frozen 39-case prompts, answer key and six-model responses
end_to_end_chat/        Frozen round prompts/maps/responses and six-model replay
ijcai_upgrade/          Synthetic calibration, scenario-family and supporting results
validation_final/       Algebra, sensitivity and engineering-only checks
verification_current/   Historical offline verification and state-replay logs
provenance/              Source-tree reconciliation and release check report
manuscript/             Original supporting figure PDFs; no unpublished manuscript
run_*.py                Original experiment runners
verify_release.py       Consolidated offline verification runner
verify_integrity.py     SHA-256 snapshot integrity checker
SHA256SUMS.txt           Frozen release checksums
```

## Provenance and publication status

The supplied original GitHub ZIP was checked against its recorded Git tree: all 252 original blob hashes matched, including the 176 files not available in the earlier partial recovery. Original experimental sources and results remain in their original paths; additional research folders and the revised manuscript's analysis are integrated without duplicating the old repository. Documentation and relative path adapters were changed as described in [CONSOLIDATION.md](docs/CONSOLIDATION.md). The earlier manuscript draft, internal editorial notes and redundant build artifacts are intentionally not included.

For exact manuscript-to-result mapping see [EVIDENCE_MAP.md](docs/EVIDENCE_MAP.md). The HAIID participant-level source file is not bundled; obtain the exact revision with the documented downloader. [LIMITATIONS.md](docs/LIMITATIONS.md) describes remaining evidence and permissions checks. Original and new scripts are AI-assisted research artifacts; authors are responsible for verification and submission.

## Citation and rights

Use [CITATION.cff](CITATION.cff) for the working manuscript metadata. No DOI, acceptance or public release is asserted.

See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for dependency and benchmark attribution. The original code does not have an author-approved project-wide open-source license; do not infer one. The authors must select a license and confirm data and model-output sharing rights before publishing this repository. Sandbox traces contain benchmark-supplied synthetic contact/email strings, not live services; never use them to contact people or execute real actions.
