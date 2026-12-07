> Historical course workflow. For a new public run, start with [docs/KAGGLE.md](docs/KAGGLE.md) and [notebooks/kaggle_runner.ipynb](notebooks/kaggle_runner.ipynb).

# PA4 Kaggle experiment history and completion

**All planned Kaggle stages are complete. Do not rerun the stages below.** `results_faults.zip` contains the final 195-job collection. Those results, the verified summary, source manifest and all 195 transcripts are now installed in `starter/artifacts/`. The six-page report draft uses full results and roll number 25280069. Follow [FINISH_SUBMISSION.md](FINISH_SUBMISSION.md) for the remaining manual audit and final packaging. The earlier stage/recovery instructions are retained below as history.

The pilot is complete: 17 attempts across all 11 configurations, with results and transcripts preserved in `evidence/pilot_2026-12-04/`. The existing prompt/context change and the saved original runs supply a small R3 before/after comparison. Keep the current code and `TEAM_CFG = {}` for the full experiments. No new code dataset upload is needed.

## Current status and fault stage recovery

`results_version4.zip` has 180 completed attempts and all 180 transcripts: core and ablations are complete. The subsequent `results_failed.zip` contains no results file because its notebook stopped before any fault experiment. Its `CONTINUE_FROM` still named the dataset directory, and the old runner required an exact file path.

For the next run, keep `STAGE = "faults"` and the version 4 input attached. Add [preflight.py](documentation/kaggle_cells/preflight.py) as a code cell immediately after configuration and **before model startup**. It accepts either a results file or a dataset directory, locates valid extracted results, checks the 180 prerequisite jobs, code/settings and every transcript, then sets `CONTINUE_FROM` to the selected exact file. Run through this cell first and confirm `Completed attempts: 180` and `Continuation preflight passed` before launching model startup or a committed run.

Alternatively, use [pa4_faults_recovery.ipynb](notebooks/archive/pa4_faults_recovery.ipynb), prepared from the failed notebook with this preflight in the correct position. No implementation or experiment settings were changed. If the preflight cannot find input files, correct the dataset attachment/path or expose the extracted files; do not start the server until it passes. Only the 15 planned fault jobs remain on Kaggle. The stage instructions below are retained as the full workflow reference.

## Update the notebook already on Kaggle

Your executed notebook has two configuration cells. The later one overrides the earlier one. Delete the earlier original configuration cell, and make the following replacements in the existing notebook:

1. Replace the later configuration cell (`MODEL = "qwen3.5-9b"`, currently setting `TASKS = ["roman", "units"]`) with the entire contents of [config.py](documentation/kaggle_cells/config.py).
2. Replace **Run the experiments** with [run.py](documentation/kaggle_cells/run.py).
3. Replace **Summarise and package the outputs** with [summary.py](documentation/kaggle_cells/summary.py).
4. Keep the installation, dataset-copy, imports, and model-server cells. Keep your working dataset path. Leave both individual-task demonstrations skipped (`TRY_TASK = ""`). The reload cell is unnecessary when the code has not changed.
5. In the smoke-test cell, replace its failure warning with `raise RuntimeError("Offline tests failed; fix them before running experiments.")`. Continue only after the tests pass.
6. Add [preflight.py](documentation/kaggle_cells/preflight.py) immediately after configuration and before the model-server cell. This checks continuation without spending model startup time on a bad input path.

Alternatively, import [pa4_full_runs.ipynb](notebooks/archive/pa4_full_runs.ipynb), which already contains these replacements and your latest working dataset path. Keep the same private dataset, GPU T4 ×2, and Internet On. This is an optional convenience; the existing notebook can be edited in place.

## First commit core comparison

In the replacement configuration cell set:

```python
STAGE = "core"
CONTINUE_FROM = ""
```

This schedules 90 new attempts: 10 tasks × 3 repeats for each of `solo`, `team`, and `solo_matched`, in that order. The fresh output folder is `/kaggle/working/pa4_full`; pilot observations remain separate.

Choose **Save Version → Save & Run All**. When finished, verify the summary says `core: 90/90 completed`. Download `pa4_full_outputs.zip` and save it as `pa4_full_core_outputs.zip`. Preserve the complete raw Output directory too if a session ends during a configuration.

## Second commit interface and verification

Attach the preceding core commit's **Output** as notebook input. In the input browser locate the extracted `pa4_full/results.jsonl` and verify its sibling `transcripts/` directory and `run_manifest.json` are present. Set:

```python
STAGE = "ablations"
CONTINUE_FROM = "/kaggle/input/<actual-input-path>/pa4_full/results.jsonl"
```

Use the actual path shown in Kaggle; the angle-bracket example is not a literal path. Attaching a ZIP alone does not expose the extracted files. If necessary, unpack the archive in a preparatory cell and point `CONTINUE_FROM` to the extracted results file.

This adds 90 attempts: `solo_mcp`, `solo_naive_tools`, and `solo_noverify`, each on all 10 tasks × 3 repeats. Save and run all. Verify `core: 90/90` and `ablations: 90/90`. Download the cumulative archive as `pa4_full_ablations_outputs.zip`.

## Third commit fault configurations

Attach the preceding **ablations** output, then set:

```python
STAGE = "faults"
CONTINUE_FROM = "/kaggle/input/<actual-ablations-input-path>/pa4_full/results.jsonl"
```

This adds 15 attempts: the five supplied fault configurations on Roman, retry, and units, with one repeat. Save and run all. The final summary should report:

```text
core: 90/90 completed
ablations: 90/90 completed
faults: 15/15 completed
FULL GRID COMPLETE
```

Download the final cumulative archive as `pa4_full_final_outputs.zip` and provide it for report completion. Keep all three stage archives as backups.

## Resume and error handling

- In the same session, keep the same output directory and clear `CONTINUE_FROM` after its first copy. Re-running the experiment cell skips completed jobs, including valid unsolved attempts.
- In a new session, attach the latest partial full-run output, use the same `STAGE`, and set `CONTINUE_FROM` to that output's extracted results file.
- Never point this full runner at the pilot output. Source hashes/settings must match across full-run stages. Do not change prompts, code, model, budgets, or repeats during collection.
- Job exceptions are retained and can be retried by rerunning after the cause is fixed. `llm_error` is recorded as a finished attempt by the provided harness; the runner stops for review rather than silently deleting or replacing it. Preserve the log and results before making a recovery decision.
- A task ending at `max_steps`, `token_budget`, `out_of_rounds`, or `out_of_budget` is a valid observation, not automatically an infrastructure problem. Do not rerun selectively until it succeeds.
- The deadline only checks between configurations. Leave time below the notebook session limit for the longest remaining configuration and packaging. Check your actual remaining Kaggle quota before each stage; a pilot on two tasks cannot predict full-grid wall time precisely.
- The summary cell shuts down vLLM. End any interactive GPU session while reviewing downloaded results.

## Work after the final download

1. Verify the 195 expected full-run jobs and their transcripts. Extract the final full-run results, summary and transcripts into `starter/artifacts/`; retain the pilot evidence separately.
2. Update the main tables and conclusions in `starter/report_draft.md` using the full-run summary. Keep the R3 before/after discussion, clearly identified as a separate small design comparison.
3. Personally label 20 team transcripts in `starter/artifacts/mast_audit.csv`, including at least 10 unsolved if available. Complete R6 counts and two worked examples. The CSV is intentionally still unlabeled.
4. Fill your roll number, remove draft/pending markers, export the final PDF as `starter/report.pdf`, and keep it within six pages plus appendix.
5. From `starter/`, run `.venv/bin/python make_submission.py <roll_number>`. Resolve missing-file/transcript warnings, inspect the ZIP contents, then upload `<roll_number>_pa4.zip` to LMS.
