# Revised manuscript analysis
The files THMS_review_gain.pdf and THMS_policy_failure_map.pdf are the exact vector assets from the compiled 9-page revised IEEE manuscript project. The full unpublished manuscript is distributed separately.

- THMS_reanalysis.py regenerates both figures and the paired two-sided t-test/Holm results using archived priority seed data. It supports the consolidated root as well as the earlier research-archive root.
- THMS_priority_holm.csv contains all 144 configurations, means, standard deviations, seed counts, nominal p-values and Holm-adjusted p-values.
- check_headlines.py reconciles the key rounded numbers in the manuscript with saved numerical outputs.

Run from the repository root:
```sh
python analysis/check_headlines.py
python analysis/THMS_reanalysis.py .
```
Use a disposable copy for regeneration. PDF creation dates may differ; numerical comparisons are checked within the pinned environment.
