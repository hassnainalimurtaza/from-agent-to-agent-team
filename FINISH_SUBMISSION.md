> Course-project history and explanations. New learners: begin with the [project README](README.md), [quickstart](docs/QUICKSTART.md) and [learning path](docs/LEARNING_PATH.md). Course PDF references are not bundled.

# PA4 submission files for 25280069

The submission archive has been generated and checked. No additional Kaggle run is needed.

## Submit

1. Open [report.pdf](starter/report.pdf), especially R6 on page 5. Confirm your roll number, the audit explanations and the results.
2. Review [mast_audit.csv](starter/artifacts/mast_audit.csv) and the [two selected examples](documentation/manual_audit_examples.md). The examples are row 1 option A (`team/resolver/r0`, FM-3.3, call 22) and row 2 option A (`team/resolver/r2`, FM-3.3, call 14).
3. Open your LMS course and its PA4 assignment submission page.
4. Attach [25280069_pa4.zip](starter/25280069_pa4.zip), then use the LMS submission/confirmation control.
5. Confirm the LMS shows the correct filename and submitted status; retain the receipt if offered.

Upload the ZIP as specified in handout section 9, page 17. Its contents include the code, adapter, all 195 results, summary, the 20-row audit, exactly its 20 raw transcripts and the six-page report. The notebook, Kaggle archives and this documentation are not separate required uploads under that specification.

## Verification completed

- Artifact/source checks: all 195 expected jobs, raw transcripts, source hashes, matched allowances and recomputed summary passed.
- Both selected quotations exactly match their archived replies.
- The supplied packaging helper reported `smoke tests: pass`.
- Final PDF: six A4 pages; the R6 page was visually checked.
- ZIP: integrity checked, 20 audited transcripts, and packaged results/CSV/summary/PDF match their local sources.
- [SHA-256 checksum](starter/25280069_pa4.zip.sha256) retained beside the archive.

## Audit provenance and assignment requirement

The student confirms personally reviewing the transcript logs, all 20 audit rows and the AI-proposed options, and making the final label selections based on that evidence. AI assistance was used to propose candidate labels, alternative interpretations and draft explanations; the final audit judgments were reviewed and selected by the student. The student also selected the two worked examples below. This workflow is disclosed in report R6. The handout section 6, page 15, specifies the manual-audit requirement; technical checks do not grade the judgments or guarantee marks.

## If you change the audit or examples

Regenerate the report and ZIP before uploading:

```bash
cd <project-root>/starter
.venv/bin/python ../documentation/finalize_submission.py
```

This reruns validation, PDF export, offline tests and archive inspection. Avoid rebuilding unless you change a submission input.
