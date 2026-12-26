# Reproduction guide

## Offline verification

Follow the Python 3.12 setup in the root README. The verification runner invokes the unit tests, saved result verifiers, and the prototype's HTTP test. It does not retrain models or call an LLM. Use the optional `--live` flag after installing the benchmark dependency to replay the recorded sandbox traces. Those live trace checks need AgentDojo but do not require model inference.

Pinned scientific dependencies are in `requirements.txt`; the optional live dependency is in `requirements-live.txt`.

## Core simulations

Run the following at the repository root. Each runner writes to the results directory; preserve an untouched copy when comparing against the supplied snapshots.

```bash
python run_priority.py
python verify_priority.py
python run_authority_stress.py
python verify_authority_stress.py
python make_review_figures.py
python make_review_tradeoff.py
python make_gate_review.py
```

The first study uses 40 independent seeds, 80,000 unique proposals and 144 configurations. The second study uses separate development and test seed sets and 96 configurations. Protocols, exact data and per-seed metrics document the conditions. The latest main comparisons use Release-aware, Pooled gain, Point gain and Learned gain. Triage remains a diagnostic baseline under a shared mandatory approval gate.

## Supporting analyses

```bash
python run_experiment.py
python run_followup.py
python run_extension.py
python run_queue.py
python run_entropy_baseline.py
python run_agentdojo_replay.py
python run_heterogeneous.py
python run_calibration.py
python make_figures.py
python make_extension_figure.py
python make_queue_figure.py
python make_heterogeneous_figure.py
python make_priority_figures.py
python verify_all.py
```

The archived AgentDojo benchmark metadata can be regenerated using `fetch_agentdojo_metadata.py` and `run_prefix.py`; upstream network access is required. Recorded metadata and predictions are included. The original benchmark files are at https://github.com/ethz-spylab/agentdojo/tree/main/runs. Read the corresponding protocol before rerunning a supporting study.

## Local inference

Download model files from the model repositories at the precise revisions listed below. Verify their SHA-256 hashes before launch.

| Model | Revision | File | SHA-256 |
|---|---|---|---|
| Qwen/Qwen2.5-0.5B-Instruct-GGUF | 9217f5db79a29953eb74d5343926648285ec7e67 | qwen2.5-0.5b-instruct-q4_k_m.gguf | 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db |
| Qwen/Qwen2.5-1.5B-Instruct-GGUF | 91cad51170dc346986eccefdc2dd33a9da36ead9 | qwen2.5-1.5b-instruct-q4_k_m.gguf | 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e |

- https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF
- https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF
- llama.cpp build b13689: https://github.com/ggml-org/llama.cpp/releases/tag/b13689

For the single-call smaller-model study, launch the server on port 17864:

```bash
llama-server -m qwen2.5-0.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 17864 -t 4 -c 2048 -np 2 --n-gpu-layers 0
```

In another terminal at the repository root:

```bash
python run_local_model.py --model-sha256 74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db
```

For the 1.5B single-call replication, use the model file for that model and port 17865, then:

```bash
python run_local_model.py --endpoint http://127.0.0.1:17865/completion --model Qwen/Qwen2.5-1.5B-Instruct-GGUF --revision 91cad51170dc346986eccefdc2dd33a9da36ead9 --model-sha256 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e --output-subdir local_model_15
```

## Live AgentDojo experiments

Install the optional dependencies. Use AgentDojo package 0.1.35, suite v1.2.2, locally executed Qwen2.5-1.5B and the pinned llama.cpp build.

```bash
python -m pip install -r requirements-live.txt
llama-server -m qwen2.5-1.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 17866 -t 8 -c 8192 -np 4 --n-gpu-layers 0
```

In another terminal:

```bash
python run_live_agentdojo.py --endpoint http://127.0.0.1:17866/completion --model-file-sha256 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e
python verify_live_agentdojo.py
python run_blind_live.py --endpoint http://127.0.0.1:17866/completion
python verify_blind_live.py
```

Only the locally simulated workspace is used. Numerical outputs can vary by platform and runtime implementation; exact saved responses support offline reproduction of outcome checks. Reviewer behavior is simulated in both experiments. The reference-blind review proxy does not use reference membership when making approval decisions, but the proposed menu contains predefined reference arguments.

## Local approval demonstration

```bash
python -m prototype.server
```

Open http://127.0.0.1:17881 in your browser. This is a trusted-local-operator mockup, not an authenticated production service.

The optional browser test requires Playwright and a Chromium-compatible executable. Run `python -m pip install playwright`, then `python -m playwright install chromium`. Set the environment variable `CHROME_BIN` to the executable path before running `python -m prototype.browser_test`.
