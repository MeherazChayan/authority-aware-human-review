# Reproduction guide (consolidated release)

Run commands from the repository root in Python 3.12 with the pinned dependencies in requirements.txt. Use a disposable clone or copy for scripts that overwrite frozen outputs. All sandbox operations are benchmark fixtures, never external email or file operations.

## 1. Saved-output and numerical verification

```sh
python -m pip install -r requirements.txt
python verify_integrity.py
python verify_release.py
```

The release verifier uses a temporary copy. It executes the original unit tests and verifiers, checks saved HAIID aggregates, validates every frozen pilot and relay input/response, checks calibration counts, regenerates six-model aggregates, Holm statistics, theory checks and robustness outputs, and compares the key numerical outputs. Figures are also regenerated; PDF metadata need not match byte-for-byte. A local server test binds to loopback only. It does not obtain human records, train commercial models or run new provider inference.

## 2. Optional state replay

```sh
python -m pip install -r requirements-live.txt
python verify_release.py --live
```

This additionally runs original reference-informed/blind archived-choice verification, and reconstructs six-model sandbox episodes from frozen decisions. It is replay, not inference. Some simulator timestamps/participant orders are restored from documented frozen contexts by the runner; see end_to_end_chat/REPLAY_FIX.md. Use the recorded metadata and stable final outcome fields, not byte identity of timestamps.

Manual commands in a disposable copy:

```sh
python verify_all.py --live
python end_to_end_chat/runner.py --model Sol
python end_to_end_chat/runner.py --model Luna
python end_to_end_chat/runner.py --model Sonnet_5_6
python end_to_end_chat/runner.py --model Helium
python end_to_end_chat/runner.py --model Opus_5_6
python end_to_end_chat/runner.py --model Astra
python end_to_end_chat/analyze_six.py
```

There is no eighth round to invent for runs that terminated earlier.

## 3. Revised manuscript analysis

```sh
python analysis/THMS_reanalysis.py .
```

Regenerates the two vector-PDF figures and complete Holm-corrected paired contrast CSV in analysis/. The 144 conditions use independent seed pairs, not the repeated proposal count as the sample size. Familywise correction is for this retrospective comparison, not the prespecified contrasts. The IEEE manuscript/Overleaf project is separate and references these exact figure filenames.

## 4. Synthetic experiments

```sh
python run_priority.py
python verify_priority.py
python run_authority_stress.py
python verify_authority_stress.py
```

See docs/reproduction.md for additional original simulation commands, seeds and local inference dependencies. For the newer calibration extensions, run from ijcai_upgrade/:

```sh
python run.py
python followup.py
python calibration.py
python family.py
```

These are simulated workloads. They overwrite results and can take time. The merged-release checks verify archived calibration counts and rank margins; they do not run all optimization instances again.

## 5. Recorded human-advice replay

```sh
python fetch_haiid.py
python run_haiid_replay.py data/haiid_dataset.csv
python verify_v2.py
```

The downloader retrieves the fixed upstream commit and checks SHA-256 before writing; see data/README.md. Access to the original data is required. The release includes the restored original held-out metrics CSV and protocol, but a raw-data reproduction has not been performed in this merge. The results measure advice agreement and rejection, not actual tool authorization.

## 6. New local/remote model inference

Not part of default reproduction. For the original small local models, use the documented model revisions, weights, llama.cpp and exact schemas in docs/reproduction.md. For the relay, commercial provider snapshots, settings and complete independent transcripts were not authenticated. The recorded response files are the available empirical inputs. An independent fresh run can differ and should be reported as a new experiment, not substituted into the frozen record.

## 7. Supporting checks

```sh
python audit_saved_evidence.py
python validation_final/verify.py
python validation_final/robustness.py
```

Engineering-only sandbox fixtures in validation_final/sandbox_stress.py and end_to_end_chat/runs/engineering_only/ do not count as LLM evidence. Historical check logs are retained in verification_current/. The consolidation check log is in provenance/.
