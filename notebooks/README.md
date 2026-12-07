# Notebook index

Start with [kaggle_runner.ipynb](kaggle_runner.ipynb) and [the Kaggle guide](../docs/KAGGLE.md). The public runner clones this repository and resolves its `starter/` code directory. Its adaptation is locally checked; no new GPU-run outcome is claimed.

## Historical notebooks

The [archive/](archive) directory preserves the original files, including personal dataset paths and saved output where present:

- `notebook54e2e5d7fc-pa4.ipynb` and `(2)`: original/pilot sessions.
- `_5h`: core-stage evidence.
- `_version4`: cumulative core plus ablations.
- `_failed`: interrupted recovery evidence, not a recommended starting point.
- `_faults`: final fault-stage notebook associated with the cumulative full results.
- `pa4_full_runs.ipynb`: original staged production runner.
- `pa4_faults_recovery.ipynb`: fault recovery workflow.
- `pa4_reviewed_runner.ipynb`: superseded earlier proposal; not the production settings used for the main statistics.

Use [results.jsonl](../starter/artifacts/results.jsonl), its manifest and transcripts as the machine-readable evidence. Not every downloaded notebook contains saved outputs. Do not treat a failed notebook or an earlier design proposal as the current recommended configuration.
