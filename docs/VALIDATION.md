# Public checkout validation

These checks were run locally during preparation of this public checkout. They do not claim a fresh Kaggle GPU run.

| Check | Result |
|---|---|
| Full offline harness suite, Python 3.12, existing project dependency environment | **110 passed in 248.88 seconds** |
| New scripted median-repair demo | Solved, final_answer, four steps, three tool calls |
| New saved-results inspector | 195 attempts and 11 configurations; individual-job inspection works |
| Staged-runner orchestration simulation | 90 core + 90 ablations + 15 faults; idempotent resume, transcript preservation and mismatch rejection passed |
| Saved production artifact validator | Expected jobs/transcripts, matched allowances and exact recomputed summary passed |
| Recorded source hashes | All 15 package/adapter files match the production manifest |
| Public Kaggle runner | Every Python code cell compiles; bootstrap adapted to this repository's starter/ layout |
| Local Markdown links | All referenced local file targets resolve |
| Targeted credential-pattern scan | No matches in scanned text files and text entries of downloaded archives |
| Publication archive integrity | Retained ZIP entries are byte-identical to original downloads; removed handouts/caches and checksums recorded in publication_manifest.json |

The first attempt inside a restricted sandbox timed out on three MCP tests because its stream/process environment was blocked. The unrestricted full suite passed. A fresh dependency installation on every supported platform and a GPU execution of the adapted public notebook remain separate reproduction steps.

No source implementation or archived outcome was changed to create these public guides. The public runner is an adaptation; original notebooks are retained in notebooks/archive. The aggregate validation does not grade audit interpretations or establish performance beyond the included development suite.
