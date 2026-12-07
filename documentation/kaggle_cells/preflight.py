# ---- Check continuation BEFORE starting the model server ----
import hashlib
import json
from pathlib import Path

if CONTINUE_FROM:
    supplied = Path(CONTINUE_FROM)
    if supplied.is_file():
        candidates = [supplied]
    elif supplied.is_dir():
        candidates = sorted(supplied.rglob("results.jsonl"))
    else:
        raise FileNotFoundError(
            f"Continuation input does not exist: {supplied}. Attach the previous full output "
            "and copy its path from the Kaggle input browser."
        )

    prerequisites = []
    if STAGE in {"ablations", "faults"}:
        prerequisites += STAGES["core"]
    if STAGE == "faults":
        prerequisites += STAGES["ablations"]
    required = {f"{config}/{task}/r{rep}" for config in prerequisites
                for task in TASKS for rep in range(REPEATS)}
    current_hashes = {
        str(p.relative_to(REPO)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted((REPO / "pa4").glob("*.py")) + [REPO / "submission_adapter.py"]
    }
    expected = {
        "kind": "full", "model": MODEL, "tasks": TASKS, "repeats": REPEATS,
        "fault_tasks": FAULT_TASKS, "fault_repeats": FAULT_REPEATS,
        "team_cfg": TEAM_CFG, "agent_kwargs": AGENT_KWARGS, "concurrency": CONCURRENCY,
        "source_sha256": current_hashes,
    }
    valid, problems = [], []
    for path in candidates:
        try:
            manifest_path = path.parent / "run_manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            mismatches = [key for key, value in expected.items() if manifest.get(key) != value]
            if mismatches:
                raise ValueError(f"Different settings/code: {mismatches}")
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
            done = [r["job_id"] for r in rows if "solved" in r]
            if len(done) != len(set(done)):
                raise ValueError("Duplicate completed job IDs")
            missing = required - set(done)
            if missing:
                raise ValueError(f"Missing {len(missing)} prerequisite jobs for {STAGE}")
            missing_files = [jid for jid in done if not (path.parent / "transcripts" /
                             (jid.replace("/", "__") + ".json")).is_file()]
            if missing_files:
                raise ValueError(f"Missing {len(missing_files)} transcripts")
            # Identical copies from a ZIP and an extracted folder are one continuation dataset.
            fingerprint = hashlib.sha256(path.read_bytes()).hexdigest()
            valid.append((path, len(done), fingerprint))
        except (OSError, ValueError, KeyError, TypeError) as error:
            problems.append(f"{path}: {error}")
    if not valid:
        raise RuntimeError(
            "No valid continuation results file found. The dataset must expose extracted "
            "results.jsonl, run_manifest.json and transcripts/.\n" + "\n".join(problems)
        )
    if len({fingerprint for _, _, fingerprint in valid}) != 1:
        raise RuntimeError("Multiple different valid result sets found. Set CONTINUE_FROM to one exact file:\n"
                           + "\n".join(str(path) for path, _, _ in valid))
    selected, completed_count, _ = valid[0]
    CONTINUE_FROM = str(selected)
    print("Resolved CONTINUE_FROM:", CONTINUE_FROM)
    print("Completed attempts:", completed_count)
    print("Manifest, settings, source hashes and all transcripts: OK")
    print("Continuation preflight passed. You may now start the model server.")
elif STAGE in {"ablations", "faults"}:
    local_results = OUT / "results.jsonl"
    if not local_results.is_file():
        raise RuntimeError(f"{STAGE} needs the previous full-run output. Set CONTINUE_FROM before model startup.")
    print("Using existing local results:", local_results)
else:
    print("Fresh core run; no continuation input required.")
