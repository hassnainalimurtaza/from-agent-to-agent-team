# ---- Check completeness, summarize, and download this stage's cumulative output ----
rows = read_rows()
done = finished_rows(rows)
summary = save_summary(rows)
missing_all = []
for stage, configs in STAGES.items():
    expected = set().union(*(expected_jobs(c) for c in configs))
    missing = sorted(expected - done.keys())
    missing_all.extend(missing)
    print(f"{stage}: {len(expected) - len(missing)}/{len(expected)} completed")
    if stage == STAGE and missing:
        print("Still missing in this stage:", missing)
print("FULL GRID COMPLETE" if not missing_all else f"Full grid still needs {len(missing_all)} jobs.")
print("Recorded job exceptions:", sum("error" in r for r in rows))
print("llm_error stops:", [r["job_id"] for r in done.values() if r.get("stop") == "llm_error"])
try:
    import pandas as pd
    display(pd.DataFrame({c: {k: v for k, v in values.items() if k != "per_task"}
                          for c, values in summary["by_config"].items()}).T)
except ImportError:
    print(json.dumps(summary, indent=2))
package_progress()
print("Download:", PACKAGE)
stop_server(proc)
