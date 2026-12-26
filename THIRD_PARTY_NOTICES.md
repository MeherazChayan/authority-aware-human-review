# Third-party notices

- AgentDojo: benchmark and workspace runtime from https://github.com/ethz-spylab/agentdojo. The upstream copyright and MIT license are copied in `docs/AgentDojo_LICENSE.txt`. Derived benchmark metadata and recorded sandbox traces are included for research reproducibility. The traces contain benchmark-defined synthetic workspace records.
- Qwen2.5 Instruct GGUF model artifacts: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF and https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF. Download from the original repositories under their applicable terms; weights are not included.
- llama.cpp: https://github.com/ggml-org/llama.cpp. External local inference executable; binaries are not included.
- Python dependencies are installed separately under their own licenses.

No new license for the authors' original research code is granted by this notice.

## Human-AI Interactions Dataset
Source: https://github.com/kailas-v/human-ai-interactions, revision 24881cc7586180a9c9742a7dd838aea97d008235.
Vodrahalli, Daneshjou, Gerstenberg, Zou (AIES 2022), DOI 10.1145/3514094.3534150. The source repository provides an MIT licence. V2 includes only newly calculated aggregates; the original records are obtained separately via fetch_haiid.py.

## Consolidated additions
The chat relay contains normalized, user-provided model responses to simulated benchmark prompts, and frozen tool contexts generated from AgentDojo. Model labels and provider settings are user-reported. Do not use benchmark-supplied synthetic contact strings outside the sandbox. Review data/outputs and applicable provider terms before public redistribution. The author-selected project-wide code license is still pending.
