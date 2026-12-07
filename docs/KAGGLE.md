# Reproduce a real-model run on Kaggle

[Back to the project](../README.md) · [Offline setup](QUICKSTART.md)

## Start with a small run

1. Complete the local scripted demo and tests first. A harness error discovered after model startup wastes GPU time.
2. Create a Kaggle notebook and import [notebooks/kaggle_runner.ipynb](../notebooks/kaggle_runner.ipynb).
3. The archived model setup used **two T4 GPUs**, Internet enabled, Qwen3.5-9B and vLLM 0.33.0. Confirm that your runtime offers suitable GPUs and access to the model. Availability and install compatibility can change.
4. In **Get the code**, leave the public `GIT_URL` set to this repository. The cell clones the repository and uses its `starter/` subdirectory. No private dataset or GitHub credential is required. Optionally set `GIT_REF` to a commit for a pinned run.
5. Run installation, code loading and offline preflight. Do not start the server after a failed preflight.
6. In the configuration cell, begin with `STAGE = "core"`, `TASKS = ["roman"]`, `REPEATS = 1`, `FAULT_TASKS = ["roman"]`, `CONTINUE_FROM = ""`. Keep the core configurations in their default order: solo, team, matched solo. This is a small demonstration, not the published ten-task experiment.
7. Start the model server once. The archived setup took about ten minutes to load/profile; actual time varies.
8. Run the experiment and summary cells. The summary may correctly report that other stages are incomplete. Download the generated output ZIP.

The notebook's numbered list of cells can shift when edited; identify cells by headings rather than historical cell numbers.

## Reproduce the production grid

Start a new production output after the demonstration. Restore all ten tasks and three repeats. Do not mix a tiny pilot with the published-size run.

| Stage | Configurations | New attempts | Cumulative attempts |
|---|---|---:|---:|
| `core` | solo, team, solo_matched | 90 | 90 |
| `ablations` | solo_mcp, solo_naive_tools, solo_noverify | 90 | 180 |
| `faults` | Five team fault configurations on roman/retry/units, once each | 15 | 195 |

`solo_matched` runs after `team` because it needs each task's mean team token expenditure. Do not reorder them or match budgets per lucky individual repeat.

For a fresh full core stage:

```python
STAGE = "core"
CONTINUE_FROM = ""
TASKS = list_tasks(TASK_ROOT)
REPEATS = 3
FAULT_TASKS = ["roman", "retry", "units"]
FAULT_REPEATS = 1
```

Keep `TEAM_CFG`, prompts, model settings and code fixed across production continuation unless deliberately starting a new experiment. The recorded production settings are in [run_manifest.json](../starter/artifacts/run_manifest.json).

## Continue between stages

1. Download and extract the previous stage ZIP.
2. Upload its complete output directory as a Kaggle input dataset and attach it to the next notebook run.
3. Change `STAGE` to the next stage.
4. Set `CONTINUE_FROM` to the exact path of its **results.jsonl file**, not just the dataset directory.
5. Verify that `transcripts/` and `run_manifest.json` sit beside that file. The runner checks configuration/source compatibility and preserves prior evidence.
6. Run the next stage and download its cumulative output ZIP.

```text
previous_output/
  results.jsonl
  summary.json
  run_manifest.json
  transcripts/
```

Continuing faults from an old core-only output would omit newer ablations. Always use the latest complete cumulative output. Never resume from pilot data or edit old result rows to make a grid look complete.

## Compute and stopping

The notebook uses concurrent jobs and token caps. Difficult team attempts can run for a long time and repeat work. `DEADLINE_H` prevents starting another configuration; it cannot terminate an already-running configuration. Token caps are checked before model calls and can overshoot on the last call. Treat wall-clock estimates as observations, not guarantees.

Use Kaggle's committed/background run mode for long runs and confirm the run was actually submitted before leaving the interactive session. Keep downloaded archives as well as Kaggle versions. Check the current Kaggle UI and quotas in your own account.

## Common recovery issues

| Symptom | Action |
|---|---|
| Import error for `mcp` | Confirm installation ran in the notebook's active Python environment; rerun dependency setup and offline preflight. |
| Continuation path is a directory | Point to the extracted `results.jsonl` file. |
| Missing transcripts/manifest | Attach the complete output, not a CSV/JSONL alone. |
| Manifest mismatch | Use matching code/settings, or start a separately named experiment. Do not bypass the check to combine incompatible runs. |
| Old archived notebook uses a personal dataset path | Use the public runner or replace that historical path with your attached input. |

This public runner was adapted locally from the staged runner. Its Python cells and orchestration are checked offline; a fresh GPU execution of the adapted public checkout is a separate validation step. The historical 195 attempts are preserved evidence, not a claim that the newly adapted notebook was rerun on Kaggle.
