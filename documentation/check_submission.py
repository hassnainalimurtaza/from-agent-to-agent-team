"""Validate actual artifacts and student-supplied audit fields before packaging."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import re
import sys

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE / "starter"
ART = ROOT / "artifacts"
MODES = {"FM-1." + str(i) for i in range(1, 6)} | {"FM-2." + str(i) for i in range(1, 7)} | {"FM-3." + str(i) for i in range(1, 4)}

def load_rows():
    return [json.loads(line) for line in (ART / "results.jsonl").read_text().splitlines() if line.strip()]

def audit_issues(rows):
    by_id = {row["job_id"]: row for row in rows}
    entries = list(csv.DictReader((ART / "mast_audit.csv").open(encoding="utf-8")))
    problems = []
    if len(entries) != 20:
        problems.append(f"Audit needs 20 rows; found {len(entries)}")
    ids = [entry.get("job_id", "").strip() for entry in entries]
    if len(ids) != len(set(ids)):
        problems.append("Audit contains duplicate job IDs")
    selected_unsolved = set()
    for entry in entries:
        jid = entry.get("job_id", "").strip()
        row = by_id.get(jid)
        if row is None or not row["config"].startswith("team"):
            problems.append(f"Ineligible team transcript: {jid}")
            continue
        if entry.get("solved", "").lower().strip() != str(row["solved"]).lower():
            problems.append(f"Incorrect solved value: {jid}")
        if not row["solved"]:
            selected_unsolved.add(jid)
        modes = entry.get("mast_failure_modes", "").strip()
        if not modes:
            problems.append(f"Student MAST label missing: {jid}")
        elif modes != "none" and not {value.strip() for value in modes.split(";")} <= MODES:
            problems.append(f"Invalid MAST ID(s): {jid}: {modes}")
        for key in ("first_step", "justification"):
            value = entry.get(key, "").strip()
            if not value or value.upper() in {"TO FILL", "TODO", "PENDING"}:
                problems.append(f"Student {key} missing: {jid}")
    available = sum(row["config"].startswith("team") and not row["solved"] for row in rows)
    if len(selected_unsolved) < min(10, available):
        problems.append(f"Include at least {min(10, available)} available unsolved team transcripts")
    examples = (BASE / "documentation" / "manual_audit_examples.md").read_text()
    if "TO FILL" in examples:
        problems.append("The student's two worked examples are incomplete")
    else:
        if len(re.findall(r"^## Worked example", examples, re.M)) != 2:
            problems.append("Two worked-example sections are required")
        for heading, content in re.findall(r"(^## Worked example[^\n]*)(.*?)(?=^## |\Z)", examples, re.S | re.M):
            if not any(jid in content for jid in ids):
                problems.append(f"{heading} must identify an audited job ID")
    return problems, entries

def validate_artifacts():
    rows = load_rows()
    manifest = json.loads((ART / "run_manifest.json").read_text())
    main = ["solo", "team", "solo_matched", "solo_mcp", "solo_naive_tools", "solo_noverify"]
    faults = ["team_deceptive", "team_deceptive_trust", "team_inject_open", "team_inject_gated", "team_inject_lp"]
    expected = {f"{c}/{t}/r{r}" for c in main for t in manifest["tasks"] for r in range(3)}
    expected |= {f"{c}/{t}/r0" for c in faults for t in manifest["fault_tasks"]}
    assert len(rows) == 195 and len({r["job_id"] for r in rows}) == 195
    assert {r["job_id"] for r in rows} == expected
    assert not any("error" in r or r.get("stop") == "llm_error" for r in rows)
    for row in rows:
        path = ART / "transcripts" / (row["job_id"].replace("/", "__") + ".json")
        json.loads(path.read_text())
    for relative, checksum in manifest["source_sha256"].items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == checksum, relative
    for task in manifest["tasks"]:
        team = [r for r in rows if r["config"] == "team" and r["task"] == task]
        budget = round(sum(r["prompt_tokens"] + r["completion_tokens"] for r in team) / len(team))
        assert all(r["budget"] == budget for r in rows if r["config"] == "solo_matched" and r["task"] == task)
    # Recompute the report's statistics with the submitted implementation, offline.
    sys.path.insert(0, str(ROOT))
    from pa4 import experiments as X
    saved = json.loads((ART / "summary.json").read_text())
    rebuilt = {"by_config": X.summarize(rows, k=3)}
    for a, b in [("team", "solo"), ("team", "solo_matched"), ("solo", "solo_naive_tools"),
                 ("solo", "solo_noverify"), ("solo", "solo_mcp")]:
        rebuilt[f"{a}_vs_{b}"] = X.compare(rows, a, b)
    assert json.loads(json.dumps(rebuilt)) == saved, "Saved summary differs from recomputed summary"
    return rows

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifacts-only", action="store_true")
    args = parser.parse_args()
    rows = validate_artifacts()
    print("PASS: 195 jobs, 195 readable transcripts, source hashes, matched allowances and recomputed summary.")
    if args.artifacts_only:
        return 0
    problems, entries = audit_issues(rows)
    roll = json.loads((BASE / "documentation" / "report_settings.json").read_text()).get("roll_number", "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", roll):
        problems.append("Roll number is missing or contains invalid filename characters")
    pdf = ROOT / "report.pdf"
    if not pdf.is_file():
        problems.append("Final report.pdf is missing; report_draft.pdf is not the final report")
    report_md = ROOT / "report_draft.md"
    if report_md.exists() and re.search(r"\*\*DRAFT|TO FILL|PENDING STUDENT", report_md.read_text(), re.I):
        problems.append("Report still contains unfinished draft/student fields")
    if problems:
        print("NOT READY FOR LMS:")
        for problem in problems:
            print(" -", problem)
        return 1
    print("READY: audit fields, two examples, roll number and final PDF are present.")
    print("This structural check does not grade the student's MAST judgments.")
    print(f"Next: cd {ROOT} && .venv/bin/python make_submission.py {roll}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
