# Local quickstart

[Back to the project](../README.md)

## What you need

- Git and Python 3.11 or 3.12 recommended; the supplied requirements target Python 3.10–3.12.
- Internet for the initial dependency installation. Once installed, the scripted demo and tests run without an LLM service.
- No GPU, API key, Kaggle account or model weights for this page.

## Install

```bash
git clone https://github.com/hassnainalimurtaza/from-agent-to-agent-team.git
cd from-agent-to-agent-team
python3 -m venv .venv
```

Activate the environment:

```bash
# Linux / macOS
source .venv/bin/activate
```

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install the harness dependencies using the active environment:

```bash
python -m pip install -r starter/requirements.txt
```

Use `py -3.11 -m venv .venv` on Windows if needed. The Python environment must contain `mcp`, `openai` and `langgraph` even for tests whose individual path does not make a model call: the adapter imports those modules.

## Run a scripted repair

From the repository root:

```bash
python scripts/demo_offline.py
python scripts/demo_offline.py --show-messages
```

Expected result:

```json
{"solved": true, "stop": "final_answer", "steps": 4, "tool_calls": 3}
```

The demo creates a temporary copy of the median fixture, inspects `src/stats.py`, replaces the faulty even-length calculation, runs real fixture tests and reports completion. The four model replies are scripted; no autonomous model is called. Temporary files are removed afterward, leaving the pristine fixture unchanged.

Read [demo_offline.py](../scripts/demo_offline.py), then [the agent loop](../starter/pa4/agent.py) to connect messages to actions.

## Explore the published results

This command needs only the standard library and can run before installing the harness dependencies:

```bash
python scripts/inspect_results.py
python scripts/inspect_results.py --job team/resolver/r0
```

Expected inventory: 195 attempts, 11 configurations. The script displays saved outcomes; it does not recompute confidence intervals or run a model. Use [docs/RESULTS.md](RESULTS.md) to interpret the numbers.

## Run offline tests

```bash
cd starter
python -m pytest tests -q
```

For a first focused check:

```bash
python -m pytest tests/test_smoke_a.py::test_agent_fixes_the_fixture -q
```

Return to the root with `cd ..`. The suite exercises subprocess-based task tests and may take several minutes.

## Common problems

| Symptom | What to check |
|---|---|
| `No module named mcp` | Activate the environment and rerun `python -m pip install -r starter/requirements.txt` from the root. |
| `No module named pa4` or `submission_adapter` during tests | Run pytest from `starter/`, not the repository root. |
| Python/dependency incompatibility | Create a fresh Python 3.11/3.12 environment; do not mix the local harness and vLLM installations. |
| No generated token output in the demo | Expected: it uses scripted replies. The `--show-messages` flag prints the trace. |
| Old notebooks refer to a Kaggle dataset you do not have | Use [the public runner](../notebooks/kaggle_runner.ipynb), which clones this repository. |

## Optional report and figure tooling

```bash
# Run from repository root
python -m pip install -r requirements-dev.txt
python documentation/plot_final_results.py
python documentation/build_full_report.py --final
```

The report builder uses Markdown; PDF conversion additionally needs a local LibreOffice installation and `pdfinfo` from Poppler. Those system utilities are not required for the demo, tests or reading the already-generated PDF. Report rebuilding reflects the included audit, not an automatic independent re-annotation.

Continue with the [learning path](LEARNING_PATH.md), or move to [Kaggle](KAGGLE.md) when ready to use a real model.
