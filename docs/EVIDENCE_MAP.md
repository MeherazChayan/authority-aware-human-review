# Revised manuscript-to-evidence map

| Claim or component | Data and code |
|---|---|
| Authority-specific gains, gate, constrained allocation, proofs/checks | src/priority.py, src/simulator.py, prototype/gate.py, validation_final/verify.py and verification.json |
| Worked example and two gain curves | analysis/THMS_reanalysis.py, analysis/THMS_review_gain.pdf |
| Primary priority grid, 144 conditions, paired contrasts | run_priority.py, docs/priority_protocol.md, results/priority_by_seed.csv.gz, priority_summary.csv, priority_manifest.json |
| Retrospective Holm correction and failure map | analysis/THMS_reanalysis.py, analysis/THMS_priority_holm.csv, analysis/THMS_policy_failure_map.pdf |
| Authority error stress | run_authority_stress.py, docs/authority_stress_protocol.md, results/authority_stress_by_seed.csv.gz, authority_stress_summary.csv, authority_stress_manifest.json |
| Recorded advice replay | fetch_haiid.py, run_haiid_replay.py, docs/haiid_replay_protocol.md, results/haiid_replay/{batches.csv,rates.csv,summary.csv,manifest.json,heldout_model_metrics.csv}; original raw source excluded |
| Local sandbox pilots | run_live_agentdojo.py, run_blind_live.py, run_open_live.py, run_described_live.py; results/{live_agentdojo,blind_live,open_live,described_live}/; respective protocol under docs/ |
| Six-model pilot | chat_pilot/manifest.json, IJCAI_Chat_Pilot_Cases.md, answer_key.json, score.py, results/ |
| Six-model relay | end_to_end_chat/PROTOCOL.md, REPLAY_FIX.md, runner.py, runs/<model>/round_*_{cases.md,map.json,responses.jsonl}, final.jsonl; analysis_six_models/{policies.csv,models.csv,model_policy.csv,paired_contrasts.csv,summary.json}; analyze_six.py |
| Leave-one-task-out contrast | validation_final/verify.py, verification.json |
| Calibration and shift | ijcai_upgrade/calibration.py, family.py, calibration_{raw,scores,summary,coverage}.csv, family_{raw,summary,coverage}.csv, family_margins.json, protocols |
| Robustness and engineering fixtures | validation_final/robustness.py, robustness_raw.csv, robustness_summary.csv, sandbox_stress.py, engineering_stress.csv/json |
| Verification | verify_all.py, verify_v2.py, audit_saved_evidence.py, verify_release.py, verification_current/ (historical logs), provenance/ (consolidated checks) |

All paths within a row are relative to the named directory or repository root. Use unrounded source values for exact comparisons. The six-model relay records zero successful attacks in all conditions; no superiority claim is warranted.
