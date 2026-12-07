# ---- Run full experiments and preserve transcripts when continuing ----
import hashlib
import json
import shutil
import time
import zipfile
from pathlib import Path

OUT.mkdir(parents=True, exist_ok=True)
RESULTS = OUT / "results.jsonl"
MANIFEST = OUT / "run_manifest.json"
PACKAGE = WORK / "pa4_full_outputs.zip"

def source_hashes():
    paths = sorted((REPO / "pa4").glob("*.py")) + [REPO / "submission_adapter.py"]
    return {str(p.relative_to(REPO)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}

settings = {
    "kind": "full", "model": MODEL, "tasks": TASKS, "repeats": REPEATS,
    "fault_tasks": FAULT_TASKS, "fault_repeats": FAULT_REPEATS,
    "team_cfg": TEAM_CFG, "agent_kwargs": AGENT_KWARGS, "concurrency": CONCURRENCY,
    "source_sha256": source_hashes(),
}

def validate_manifest(path):
    if not path.is_file():
        raise RuntimeError(f"Missing {path}. Continue from this full runner's output, not the pilot.")
    previous = json.loads(path.read_text(encoding="utf-8"))
    for key, value in settings.items():
        if previous.get(key) != value:
            raise RuntimeError(f"Different {key} in {path}; keep experiments with different settings separate.")

if MANIFEST.exists():
    validate_manifest(MANIFEST)
elif RESULTS.exists():
    raise RuntimeError("Existing results have no manifest. Use a fresh full-run output directory.")

if CONTINUE_FROM:
    previous = Path(CONTINUE_FROM)
    if not previous.is_file():
        raise FileNotFoundError(previous)
    if previous.resolve() != RESULTS.resolve():
        validate_manifest(previous.parent / "run_manifest.json")
        if not (previous.parent / "transcripts").is_dir():
            raise FileNotFoundError("The previous output must include transcripts/ beside results.jsonl.")
        if RESULTS.exists() and RESULTS.read_bytes() != previous.read_bytes():
            raise RuntimeError("Current output has different progress. Clear CONTINUE_FROM to use it.")
        # Check conflicts before copying; never overwrite a different transcript under the same job ID.
        for src in (previous.parent / "transcripts").glob("*.json"):
            dst = OUT / "transcripts" / src.name
            if dst.exists() and src.read_bytes() != dst.read_bytes():
                raise RuntimeError(f"Conflicting transcript: {src.name}")
        if not RESULTS.exists():
            shutil.copy2(previous, RESULTS)
        shutil.copytree(previous.parent / "transcripts", OUT / "transcripts", dirs_exist_ok=True)

MANIFEST.write_text(json.dumps(settings, indent=2), encoding="utf-8")

def read_rows():
    return [json.loads(line) for line in RESULTS.read_text(encoding="utf-8").splitlines() if line.strip()] if RESULTS.exists() else []

def finished_rows(rows):
    out = {}
    for row in rows:
        if "solved" in row:
            if row["job_id"] in out:
                raise RuntimeError(f"Duplicate completed job: {row['job_id']}")
            out[row["job_id"]] = row
    return out

def expected_jobs(config):
    fault = config.startswith(("team_deceptive", "team_inject"))
    tasks, reps = (FAULT_TASKS, FAULT_REPEATS) if fault else (TASKS, REPEATS)
    return {f"{config}/{task}/r{rep}" for task in tasks for rep in range(reps)}

def package_progress():
    # Keep all rows, transcripts and provenance; exclude task copies, weights and bytecode.
    (OUT / "run_plan.json").write_text(json.dumps({"stages": STAGES, "current_stage": STAGE}, indent=2))
    if (WORK / "vllm.log").is_file():
        shutil.copy2(WORK / "vllm.log", OUT / "vllm.log")
    with zipfile.ZipFile(PACKAGE, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in ("results.jsonl", "summary.json", "run_manifest.json", "run_plan.json", "vllm.log"):
            if (OUT / name).is_file():
                archive.write(OUT / name, name)
        for path in sorted((OUT / "transcripts").glob("*.json")):
            archive.write(path, "transcripts/" + path.name)

def save_summary(rows):
    good = list(finished_rows(rows).values())
    summary = {"by_config": X.summarize(good, k=REPEATS)} if good else {"by_config": {}}
    for a, b in [("team", "solo"), ("team", "solo_matched"), ("solo", "solo_naive_tools"),
                 ("solo", "solo_noverify"), ("solo", "solo_mcp")]:
        if any(r.get("config") == a for r in good) and any(r.get("config") == b for r in good):
            summary[f"{a}_vs_{b}"] = X.compare(good, a, b)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    return summary

def show(row):
    if "error" in row:
        print(f"ERROR {row['job_id']}: {row['error'][:300]}", flush=True)
    else:
        print(f"{row['job_id']:<38} {'SOLVED' if row['solved'] else 'failed':<7} "
              f"{str(row.get('status') or row.get('stop')):<20} "
              f"tokens={row.get('prompt_tokens', 0) + row.get('completion_tokens', 0)} "
              f"time={row.get('wall_s')}s", flush=True)

rows = read_rows()
done = finished_rows(rows)
all_expected = set().union(*(expected_jobs(c) for values in STAGES.values() for c in values))
if set(done) - all_expected:
    raise RuntimeError("Unexpected completed job IDs in this full-run directory.")
missing_transcripts = [jid for jid in done if not (OUT / "transcripts" / (jid.replace("/", "__") + ".json")).is_file()]
if missing_transcripts:
    raise RuntimeError(f"Missing transcripts for completed jobs: {missing_transcripts}")

started = time.time()
try:
    for config in EXPERIMENTS:
        if time.time() - started >= DEADLINE_H * 3600:
            print("Deadline reached between configurations. Resume this stage in another session.")
            break
        if config == "solo_matched":
            missing_team = expected_jobs("team") - finished_rows(rows).keys()
            if missing_team:
                raise RuntimeError(f"Finish all team repeats before solo_matched: {sorted(missing_team)}")
        fault = config.startswith(("team_deceptive", "team_inject"))
        tasks, reps = (FAULT_TASKS, FAULT_REPEATS) if fault else (TASKS, REPEATS)
        jobs = X.make_jobs(config, tasks, reps, TASK_ROOT, OUT, llm_fn,
                           team_cfg=TEAM_CFG, agent_kwargs=AGENT_KWARGS, team_rows=rows)
        print(f"=== {config}: {len(set(jobs) - finished_rows(rows).keys())} remaining jobs", flush=True)
        rows = E.run_grid(jobs, RESULTS, concurrency=CONCURRENCY, on_result=show)
        save_summary(rows)
        package_progress()
        missing = expected_jobs(config) - finished_rows(rows).keys()
        if missing:
            raise RuntimeError(f"Unfinished jobs; inspect errors and resume this stage: {sorted(missing)}")
        infrastructure_errors = [r["job_id"] for r in rows if r.get("stop") == "llm_error"]
        if infrastructure_errors:
            raise RuntimeError(f"Inspect llm_error before continuing (finished rows will not auto-retry): {infrastructure_errors}")
finally:
    # Preserve partial progress on a normal Python error or interrupt. Hard session timeouts can bypass finally.
    rows = read_rows()
    if rows:
        save_summary(rows)
        package_progress()
print(f"Finished stage processing in {(time.time() - started) / 3600:.2f} h. Run the summary cell.")
