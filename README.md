<div align="center">

# From Agent to Agent Team

**Build a coding agent. Give it tools. Add a team. Measure what improves—and what breaks.**

![Python](https://img.shields.io/badge/Python-3.10%E2%80%933.12-3776AB?logo=python&logoColor=white)
![Runs](https://img.shields.io/badge/Recorded_attempts-195-167d8d)
![Learning](https://img.shields.io/badge/Start_here-No_GPU_required-2ea44f)

[Quickstart](docs/QUICKSTART.md) · [Learning path](docs/LEARNING_PATH.md) · [Kaggle guide](docs/KAGGLE.md) · [Results](docs/RESULTS.md) · [Report](starter/report.pdf)

</div>

An educational implementation of a tool-using coding agent and a supervisor–coder–tester team. Learn how to design tools, expose them through MCP, verify completion, compare token budgets, and inspect prompt-injection failures—with source code, offline tests, notebooks and recorded trajectories.

The project grew out of CS5326 **Advanced Generative AI and Agents** coursework. The original package name `pa4` is retained for reproducibility. This is a study on a small development suite, not a claim that teams always outperform single agents. [Attribution and reuse](NOTICE.md).

## Choose your starting point

| You want to… | Start here | GPU / API key? |
|---|---|---|
| Understand a complete tool-use loop | [Run the scripted median repair](docs/QUICKSTART.md#run-a-scripted-repair) | Neither |
| Explore the measured results | [Inspect 195 saved attempts](docs/QUICKSTART.md#explore-the-published-results) | Neither; standard library only |
| Learn the implementation step by step | [Follow the six-part learning path](docs/LEARNING_PATH.md) | Neither for tests |
| Run a real model | [Use the Kaggle runner](notebooks/kaggle_runner.ipynb) and [setup guide](docs/KAGGLE.md) | GPU runtime |
| Investigate failure modes | [Read the audit guide](documentation/MAST_AUDIT_AI_REVIEW.md) and [transcripts](documentation/audit_reading/README.md) | Neither |

## A first run in a few commands

Use Python 3.11 or 3.12. The local dependency set targets Python 3.10–3.12; keep the GPU stack in its own environment.

```bash
git clone https://github.com/hassnainalimurtaza/from-agent-to-agent-team.git
cd from-agent-to-agent-team
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r starter/requirements.txt
python scripts/demo_offline.py
```

The demonstration repairs the median fixture using **predetermined model replies**, runs its actual tests, and prints `solved: true`. It teaches the control flow; it is not evidence of autonomous LLM performance. For Windows activation and troubleshooting, see the [quickstart](docs/QUICKSTART.md).

Then inspect the real saved results:

```bash
python scripts/inspect_results.py
python scripts/inspect_results.py --job team/resolver/r0
```

## What you will learn

1. **Agent loops:** parse tool calls, handle malformed arguments, limit budgets and decide when to stop.
2. **Tool design:** numbered file views, targeted edits, syntax rollback, path boundaries and hidden-test isolation.
3. **Context and MCP:** compact history without forgetting verification state; expose the same tools through MCP.
4. **Team orchestration:** route between a supervisor, a coder and a read-only tester using LangGraph.
5. **Evaluation:** distinguish pass@k from pass^k, bootstrap over tasks, and compare against a budget-matched baseline.
6. **Failure analysis:** challenge false completion claims, study injected instructions, and separate a blocked request from an executed action.

```mermaid
flowchart LR
    S[Supervisor] --> C[Coder]
    S --> T[Read-only tester]
    C --> S
    T --> S
    S --> G[Finish gate]
    G -->|Tests fail| S
    G -->|Tests pass| E[Done]
    C -->|Risky request| A[Approval boundary]
    A --> S
```

The standalone agent is plain Python. LangGraph is used for the team; MCP supplies an alternative tool transport. The deliberately exposed shell in fault experiments is a **honeypot that records requests without executing commands**.

## What happened in the recorded experiments?

The saved collection contains **195 attempts across 11 configurations**. The three main configurations each ran ten tasks three times:

| Configuration | Solved attempts | pass@1 | Tokens per solved attempt |
|---|---:|---:|---:|
| Solo | 21/30 | 70.0% | 264,099 |
| Team | 26/30 | 86.7% | 386,714 |
| Matched-budget solo | 19/30 | 63.3% | 376,770 |

![Observed success with confidence intervals and token cost](documentation/figures/core_success_and_cost.png)

The team had higher observed success and a higher token cost per solved attempt. These are historical observations from the included Qwen3.5-9B runs. The confidence intervals, matched-budget definition, fault-exposure caveats and other limitations matter: [read the results guide](docs/RESULTS.md) or the [six-page report](starter/report.pdf).

## Run the tests

From the project root, with the virtual environment active:

```bash
cd starter
python -m pytest tests -q
```

The public checkout passed **110 offline tests**; see [validation details](docs/VALIDATION.md). Tests use scripted models and need no model download or API credentials. The fixture test runner launches subprocesses, so the full suite can take several minutes. A test pass validates the harness contracts, not the real model's ability to repair every task.

## Repository map

```text
starter/
  pa4/                    Agent, tools, context, MCP, team, evaluation and runtime
  tasks/dev/              Ten small buggy repositories with scoring tests
  tests/                  Offline harness tests and a median fixture
  artifacts/              Results, summary, audit, manifests and 195 transcripts
  report.pdf              Final six-page experiment report
notebooks/
  kaggle_runner.ipynb     Public runner: configurable Git checkout and staged runs
  archive/                Original pilot, production and recovery notebooks
scripts/                  Scripted repair demo and saved-results inspector
docs/                     Setup, learning path, Kaggle and results interpretation
documentation/            Original analysis, readable team traces and report tooling
evidence/                 Separately preserved pilot and design-comparison evidence
results_archives/         Kaggle output ZIPs with handouts/caches removed
```

Archived notebooks and ZIPs preserve what happened; **start with the public runner**, not an old failed notebook. Historical documents may mention local paths or course-only PDFs; those references are context, not prerequisites for the quickstart.

## Reproduce a real-model run

Read [docs/KAGGLE.md](docs/KAGGLE.md) before enabling a GPU. Begin with one task; run the full grid only after checking the harness. Production stages are `core → ablations → faults`, with matched solo after the team. A continuation must preserve `results.jsonl`, `transcripts/` and `run_manifest.json` together.

The recorded GPU setup used Qwen3.5-9B, vLLM 0.33.0 and two T4s. Those are reproduction settings, not promises about current availability, compatibility, runtime or free GPU quotas. **No training or GPU rerun is needed to explore the published results.**

## Contribute

Good first contributions include clearer examples, a reproducible bug report, focused edge-case tests, additional task suites, alternative backends and carefully controlled evaluation runs. See [CONTRIBUTING.md](CONTRIBUTING.md). Preserve historical artifacts; put new experiments in a separate directory with their settings and provenance.

## Attribution, licensing and assistance

Maintained by **Hassnain Ali Murtaza**. Instructor-provided scaffolding and tasks are distinguished from student implementation work in [NOTICE.md](NOTICE.md). The maintainer confirmed permission to publish those materials; that does not imply a blanket relicensing of third-party content. [LICENSE](LICENSE) explains the scope of the MIT grant for original contributions.

AI assistance was used for implementation/documentation support and audit candidate explanations. The student confirmed reviewing all 20 audit rows and logs and making the final label selections; the report records that workflow. Do not treat the selected audit sample as an unbiased prevalence estimate.

Lecture PDFs, the assignment handout PDF, private chat history, credentials, environments and model weights are excluded from this public checkout. If using this project for coursework, follow your own institution's rules.
