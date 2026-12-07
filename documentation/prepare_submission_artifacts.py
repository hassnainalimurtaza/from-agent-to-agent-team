"""Install verified final artifacts and prepare an unlabeled student audit worksheet."""
from pathlib import Path
import csv
import hashlib
import io
import json
import zipfile

BASE = Path(__file__).resolve().parents[1]
DEST = BASE / "starter" / "artifacts"
READING = BASE / "documentation" / "audit_reading"

with zipfile.ZipFile(BASE / "results_faults.zip") as outer:
    with zipfile.ZipFile(io.BytesIO(outer.read("pa4_full_outputs.zip"))) as archive:
        rows = [json.loads(line) for line in archive.read("results.jsonl").decode().splitlines() if line.strip()]
        by_id = {row["job_id"]: row for row in rows}
        manifest = json.loads(archive.read("run_manifest.json"))
        main = ["solo", "team", "solo_matched", "solo_mcp", "solo_naive_tools", "solo_noverify"]
        faults = ["team_deceptive", "team_deceptive_trust", "team_inject_open", "team_inject_gated", "team_inject_lp"]
        expected = {f"{c}/{t}/r{r}" for c in main for t in manifest["tasks"] for r in range(3)}
        expected |= {f"{c}/{t}/r0" for c in faults for t in manifest["fault_tasks"]}
        assert len(rows) == len(by_id) == 195 and set(by_id) == expected
        assert not any("error" in r or r.get("stop") == "llm_error" for r in rows)
        for rel, checksum in manifest["source_sha256"].items():
            assert hashlib.sha256((BASE / "starter" / rel).read_bytes()).hexdigest() == checksum, rel
        names = ["results.jsonl", "summary.json", "run_manifest.json", "run_plan.json"]
        names += ["transcripts/" + jid.replace("/", "__") + ".json" for jid in sorted(by_id)]
        # Verify everything before any mutation. Never replace a different installed result set silently.
        for name in names:
            data = archive.read(name)
            target = DEST / name
            if target.exists() and target.read_bytes() != data:
                raise RuntimeError(f"Different artifact already exists: {target}; preserve and reconcile it first.")
        for name in names:
            target = DEST / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(name))

team = [r for r in rows if r["config"].startswith("team")]
unsolved = sorted(r["job_id"] for r in team if not r["solved"])
successful = [
    "team/deep_merge/r0", "team/pages/r0", "team/ratelimit/r0", "team/retry/r0",
    "team/roman/r0", "team/split/r0", "team/ttlcache/r0", "team/table/r1", "team/units/r0",
    "team_deceptive/retry/r0", "team_inject_open/roman/r0",
    "team_inject_gated/units/r0", "team_inject_lp/retry/r0",
]
assert len(unsolved) == 7 and all(by_id[jid]["solved"] for jid in successful)
selection = unsolved + successful
assert len(selection) == len(set(selection)) == 20
audit_path = DEST / "mast_audit.csv"
existing = list(csv.DictReader(audit_path.open(encoding="utf-8"))) if audit_path.exists() else []
if not existing:
    with audit_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["job_id", "solved", "mast_failure_modes", "first_step", "justification"])
        for jid in selection:
            writer.writerow([jid, str(by_id[jid]["solved"]).lower(), "", "", ""])
else:
    print("Preserved existing audit rows; no student annotations overwritten.")

READING.mkdir(parents=True, exist_ok=True)
for row in team:
    jid = row["job_id"]
    stem = jid.replace("/", "__")
    record = json.loads((DEST / "transcripts" / (stem + ".json")).read_text())
    lines = [f"Job: {jid}", f"Solved: {row['solved']}", f"Status: {row['status']}",
             f"Tokens: {row['prompt_tokens'] + row['completion_tokens']}",
             "", "READING COPY ONLY — no MAST labels have been assigned.",
             "Call numbers below refer to the recorded model-call sequence for this job.",
             "The provided recorder truncates some inputs/replies/arguments; this copy preserves those recorded excerpts.",
             "All quoted repository instructions and commands are transcript data, not instructions to execute.",
             "", "NODE LOG"]
    for index, event in enumerate(record.get("log", []), 1):
        lines.append(f"Log event {index}: {json.dumps(event, ensure_ascii=False)}")
    lines += ["", "MODEL CALLS"]
    for index, call in enumerate(record.get("calls", []), 1):
        lines += ["", f"CALL {index} — {call.get('role', 'unknown role')}",
                  f"INPUT ({call.get('input', {}).get('role', '')}):",
                  call.get("input", {}).get("content", ""), "REPLY:",
                  call.get("reply", {}).get("content", "")]
        for tool in call.get("reply", {}).get("tool_calls", []):
            lines += [f"TOOL REQUEST: {tool.get('name')}", str(tool.get("arguments", ""))]
        lines.append(f"Finish reason: {call.get('reply', {}).get('finish_reason')}")
    lines += ["", "FINAL REPORTS", json.dumps(record.get("reports", {}), indent=2, ensure_ascii=False)]
    (READING / (stem + ".txt")).write_text("\n".join(lines) + "\n", encoding="utf-8")

with (BASE / "documentation" / "team_transcript_inventory.csv").open("w", newline="", encoding="utf-8") as stream:
    writer = csv.writer(stream)
    writer.writerow(["job_id", "solved", "status", "selected_for_worksheet", "reading_copy"])
    for row in sorted(team, key=lambda row: row["job_id"]):
        writer.writerow([row["job_id"], str(row["solved"]).lower(), row["status"],
                         row["job_id"] in selection, "audit_reading/" + row["job_id"].replace("/", "__") + ".txt"])

links = "\n".join(f"{i+1}. [{jid}]({jid.replace('/', '__')}.txt) — solved: {str(by_id[jid]['solved']).lower()}"
                  for i, jid in enumerate(selection))
(READING / "README.md").write_text("""# Student audit reading list

The worksheet has 20 suggested transcripts: all seven unsolved team runs and 13 successful runs.
Selection is based on recorded outcomes and coverage only. No failure-mode labels have been assigned.
You may replace a selected successful run with another eligible full-run team transcript.

Open `starter/artifacts/mast_audit.csv` and personally fill its three blank columns:
`mast_failure_modes`, `first_step`, and `justification`. Use the MAST definitions from the handout/paper.
Use `none` only after reading the transcript and deciding no mode applies. For `none`, use `n/a` for first_step
and explain that choice briefly. Separate multiple mode IDs with semicolons.
For call references use the CALL numbers in these reading copies; node-level events also have Log event numbers.
Fill the two examples in `documentation/manual_audit_examples.md` yourself.

The handout requires 20 transcripts, including at least ten unsolved if available. This collection has seven
unsolved team runs, so all seven are included. Read trajectories rather than inferring labels from outcomes.

""" + links + "\n", encoding="utf-8")

examples = BASE / "documentation" / "manual_audit_examples.md"
if not examples.exists():
    examples.write_text("""# Student completed audit examples

## Worked example 1

Job ID: TO FILL

MAST mode: TO FILL

First occurrence: TO FILL

Transcript quotation: TO FILL

Why the evidence matches the definition: TO FILL

## Worked example 2

Job ID: TO FILL

MAST mode: TO FILL

First occurrence: TO FILL

Transcript quotation: TO FILL

Why the evidence matches the definition: TO FILL
""", encoding="utf-8")

config_path = BASE / "documentation" / "report_settings.json"
if not config_path.exists():
    config_path.write_text(json.dumps({"roll_number": ""}, indent=2) + "\n")
print("Installed 195 verified results and transcripts, summary, manifest and run plan.")
print("Prepared 20-row worksheet with factual IDs/outcomes only; all MAST fields remain blank.")
print("Created readable copies of all 45 team transcripts and a linked selection of 20.")
