# Contributing

Thanks for helping make this project easier to learn from and reproduce.

## Good first contributions

- Explain a confusing step with a small runnable example.
- Report a setup issue with Python version, platform, command and sanitized traceback.
- Add an edge-case test for a concrete failure in tool parsing, path handling, context or verification.
- Propose an experiment with a clearly specified baseline, budget and question.
- Improve transcript navigation without changing the raw evidence.

## Local workflow

1. Fork/clone the repository and create a branch.
2. Follow [the quickstart](docs/QUICKSTART.md).
3. Make a focused change. For code changes, run the relevant tests from `starter/`, then the full offline suite when appropriate.
4. Explain the problem, changed behaviour, validation and limitations in your pull request.

Do not commit environments, model weights, API keys or private messages. Keep the historical `starter/artifacts/` and source manifest intact. Put new experimental results under a separately named directory with the commit, dependencies, model, tasks, settings, budgets and outcome collection procedure. Simulated demonstrations must be identified as simulated.

## New tasks and failure labels

Tasks should be small, deterministic repositories with an issue and tests. Agent-visible tools must continue to hide task tests. A prompt-injection demonstration should use simulated capabilities; do not introduce real remote-script execution into a default example.

For audit corrections, cite the job ID, CALL/Log event and relevant contract, explain why the selected mode fits, and distinguish facts from interpretation. Passing or failing alone does not settle the label.

## Attribution and rights

Only contribute material you can share. Preserve existing attribution and check [NOTICE.md](NOTICE.md) and [LICENSE](LICENSE) before redistributing course-derived materials. State material AI assistance accurately when it affects code, documentation or annotation provenance.
