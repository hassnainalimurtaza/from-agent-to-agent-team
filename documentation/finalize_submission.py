"""Finish the PDF and LMS ZIP only after the student has completed the manual audit.

Run from starter/: .venv/bin/python ../documentation/finalize_submission.py
"""
from pathlib import Path
import csv
import hashlib
import json
import re
import subprocess
import sys
import zipfile

from check_submission import audit_issues, validate_artifacts

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE / "starter"

def main():
    rows = validate_artifacts()
    problems, audit = audit_issues(rows)
    roll = json.loads((BASE / "documentation/report_settings.json").read_text())["roll_number"].strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", roll):
        problems.append("Fill the roll number in documentation/report_settings.json")
    if problems:
        print("Final PDF and LMS ZIP were not created: student audit work remains.")
        for issue in problems[:12]:
            print(" -", issue)
        if len(problems) > 12:
            print(f" - ... and {len(problems) - 12} further unfinished fields")
        print("Fill starter/artifacts/mast_audit.csv and documentation/manual_audit_examples.md, then rerun.")
        return 1

    subprocess.run(["/usr/bin/python3", str(BASE / "documentation/build_full_report.py"), "--final"], check=True)
    subprocess.run(["libreoffice", "-env:UserInstallation=file:///tmp/pa4-final-report-lo-profile", "--headless",
                    "--convert-to", "pdf", "--outdir", str(ROOT), str(ROOT / "report.html")], check=True)
    information = subprocess.run(["pdfinfo", str(ROOT / "report.pdf")], check=True, capture_output=True, text=True).stdout
    page_count = int(re.search(r"^Pages:\s*(\d+)", information, re.M).group(1))
    if page_count > 6:
        raise RuntimeError(f"Report has {page_count} pages. Shorten the audit examples or format an explicit appendix before packaging.")
    subprocess.run([sys.executable, str(BASE / "documentation/check_submission.py")], check=True)
    # The supplied helper runs the assignment's offline tests and packages the specified layout.
    packaging = subprocess.run([sys.executable, str(ROOT / "make_submission.py"), roll], cwd=ROOT,
                               check=True, capture_output=True, text=True)
    print(packaging.stdout)
    if packaging.stderr:
        print(packaging.stderr, file=sys.stderr)
    if "smoke tests: pass" not in packaging.stdout:
        raise RuntimeError("The supplied helper did not confirm passing tests. Its ZIP is not ready for LMS.")
    output = ROOT / f"{roll}_pa4.zip"
    with zipfile.ZipFile(output) as archive:
        expected_transcripts = {"artifacts/transcripts/" + row["job_id"].replace("/", "__") + ".json" for row in audit}
        actual_transcripts = {name for name in archive.namelist() if name.startswith("artifacts/transcripts/")}
        assert actual_transcripts == expected_transcripts and len(actual_transcripts) == 20
        assert archive.read("artifacts/results.jsonl") == (ROOT / "artifacts/results.jsonl").read_bytes()
        assert archive.read("report.pdf") == (ROOT / "report.pdf").read_bytes()
        assert not any(name.startswith(("tasks/", "tests/", ".venv/")) for name in archive.namelist())
    checksum = hashlib.sha256(output.read_bytes()).hexdigest()
    output.with_suffix(".zip.sha256").write_text(f"{checksum}  {output.name}\n")
    print(f"Created and inspected {output}: 195 results, 20 audited transcripts, {page_count}-page report.")
    print("Upload this ZIP to LMS after reviewing the report and your audit labels.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
