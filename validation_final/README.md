# Private research package (do not submit unchanged)
Extract at project root. This archive contains the recovered subset of original research code and result logs, prior upgrade simulations, six-model outputs, new independent algebra/oracle checks, stress experiments, targeted literature review, mock-review notes, and an updated working manuscript. The partial repository ZIP download was invalid and is deliberately excluded. Some original repository files and original external datasets/weights are absent. No claim of fully reproducible original inference without those inputs; saved-output verification is executable.

## Reproduce new result checks
Install the pinned dependencies in end_to_end_chat/requirements.txt and ijcai_upgrade/requirements.txt in a Python virtual environment (the historical environment used AgentDojo 0.1.35).
- python end_to_end_chat/analyze_six.py
- python validation_final/verify.py
- python validation_final/robustness.py
- python validation_final/sandbox_stress.py (requires AgentDojo)
- cd external/original; python -m unittest discover -s tests -v; python verify_priority.py; python verify_authority_stress.py; python verify_v2.py; python verify_live_agentdojo.py; python verify_blind_live.py

No API calls needed. Read the prior protocols and REPLAY_FIX before running the interactive runner. The scripted stress fixture differs from model inference. New synthetic analyses were conducted after the six-model pilot, not preregistered.

The previous working manuscript was updated in validation_final/manuscript. To recompile, use a standard IJCAI-compatible LaTeX installation and pdflatex paper.tex three times. Do not run update_manuscript.py twice: it patches a fresh copy of the historical draft. The PDF is an internal working artifact, not an eligible initial author-written paper. IJCAI 2027 requires author-written initial text; authors may polish their own writing using AI and use AI for research with local labels and a Use of AI statement. Authors must verify the results, citations, anonymity, reproducibility and submission checklist before uploading. The raw private archive may have paths and bibliographic metadata identifying authors; it must NOT be supplied to the double-blind reviewers without anonymization. 
