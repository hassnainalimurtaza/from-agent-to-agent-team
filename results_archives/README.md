# Kaggle output downloads — publication copies

These ZIPs are publication copies of the historical downloads. Course handout PDFs and cache directories were removed; every retained entry is byte-identical to its original. Original/published checksums and the excluded paths are recorded in [publication_manifest.json](publication_manifest.json). They retain results, transcripts, logs and copied runtime code. They are historical evidence, not dependencies to install and not additional independent experimental samples.

| Archive | Role |
|---|---|
| `results (3).zip` | Earlier pilot output |
| `results_5h.zip` | Core-stage output |
| `results_version4.zip` | Later cumulative output including ablations |
| `results_failed.zip` | Failed recovery session; retained to explain the workflow |
| `results_faults.zip` | Final cumulative output used to install the 195-row artifact collection |

For normal learning and analysis, use [starter/artifacts](../starter/artifacts) and the [results guide](../docs/RESULTS.md). Avoid extracting a historical archive over your current source checkout or pooling repeated cumulative rows as extra attempts. All 195 production attempts are already collected once in `results.jsonl`.
