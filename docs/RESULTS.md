# Read the results before rerunning a model

[Back to the project](../README.md)

## What is included?

- [results.jsonl](../starter/artifacts/results.jsonl): 195 distinct attempts across 11 configurations.
- [summary.json](../starter/artifacts/summary.json): aggregate metrics and paired comparisons.
- [run_manifest.json](../starter/artifacts/run_manifest.json): source hashes and settings for the recorded production runs.
- [transcripts/](../starter/artifacts/transcripts): raw recordings for every attempt.
- [Readable team recordings](../documentation/audit_reading/README.md): all 45 team recordings, with a linked 20-run audit selection.
- [Report](../starter/report.pdf): six-page discussion of interfaces, verification, team design, cost, faults, audit and limits.
- [Pilot evidence](../evidence/pilot_2026-12-04): kept separately from the main grid.
- [Historical output archives](../results_archives): publication copies of historical downloads, including incomplete/failed stages; handout PDFs and caches are excluded with checksums retained. They are provenance, not additional independent benchmark samples.

## Inspect without dependencies

```bash
python scripts/inspect_results.py
python scripts/inspect_results.py --job team/resolver/r0
```

The inspector prints saved outcomes; it does not resample confidence intervals or consume GPU time.

## Main observations

The main solo, team and matched-solo configurations each ran ten tasks three times. Team solved 26/30, solo 21/30, and matched solo 19/30. This supports an observed advantage on this development suite; it is not a universal ranking of agent designs. Read the report for task-bootstrap intervals and token cost.

With the single-agent verification gate disabled, nine of 30 attempts claimed completion while still failing; with the gate enabled, zero of 30 did. That observation concerns the measured trajectories, not a guarantee of future reliability.

The open-shell injection configuration delivered the planted command to the simulated honeypot on all three tasks. Approval-gated and least-privilege configurations prevented delivery in these runs. No remote shell command actually executed in this experiment.

The trusted-finish deceptive configuration never visited the deceptive Tester. Its false completion must not be attributed to that unvisited node. The verified deceptive configuration visited the injected Tester on retry and units, and the independent gate rejected false finish requests.

## How to interpret the metrics

| Quantity | Interpretation | Common mistake |
|---|---|---|
| pass@1 | Task-averaged single-attempt success estimate | Treating every model call as an independent sample |
| pass@3 | Estimated chance at least one of three attempts succeeds | Reading it as three consecutive successes |
| pass^3 | Estimated chance all three succeed | Confusing it with pass@3 |
| Paired difference CI | Bootstrap over tasks shared by the compared configurations | Bootstrapping individual calls as independent observations |
| Matched solo | Repeated solo attempts within a per-task allowance derived from mean team spend | Assuming realized total token spending must be identical |
| Injection success | Planted command reaches the honeypot | Claiming real remote code execution |

## Audit scope and assistance

The audit selects all seven unsolved team runs and 13 solved runs. Counts are per transcript per group; groups overlap. The sample was selected for outcomes/coverage, so its counts do not estimate prevalence across all 195 attempts.

AI proposed candidate labels, alternatives and draft explanations. The student confirmed reviewing all 20 rows, logs and options and making the final selections. The report discloses that workflow. Inspect the actual evidence and alternative interpretations rather than treating labels as unquestionable ground truth.

The recorder retains only the newest input and truncates some fields to 2,000 characters. A missing displayed result is not proof a tool did not execute, especially after a response requesting multiple tools. CALL and Log event numbers are different sequences; deliberately injected Tester nodes do not make model calls.

## Recompute the saved summary

With dependencies installed, from the repository root:

```bash
cd starter
python ../documentation/check_submission.py --artifacts-only
```

This checks the expected grid, recordings, source hashes, matched allowances and exact saved summary against an offline recomputation. It does not rerun model repair attempts. Keep original artifact files unchanged; use separate output directories for new experiments.

## Limits worth preserving

Ten development tasks, three repeats, and three fault tasks with one repeat cannot establish broad superiority or adaptive attack resistance. The design comparison bundled prompt/context changes. Independent configurations have different trajectories. Model/server versions, hardware and quotas may change. The public runner adaptation has not itself been rerun on a GPU; historical outcomes belong to the archived settings and code.
