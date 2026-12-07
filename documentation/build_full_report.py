"""Build the full-results report; --final requires the student's completed audit.

Uses /usr/bin/python3 with the system Markdown package. Does not assign MAST labels.
"""
from pathlib import Path
import argparse
import ast
import collections
import json
import re

from markdown import markdown
from check_submission import audit_issues, load_rows

BASE = Path(__file__).resolve().parents[1]
ROOT = BASE / "starter"
ART = ROOT / "artifacts"
parser = argparse.ArgumentParser()
parser.add_argument("--final", action="store_true")
args = parser.parse_args()
rows = load_rows()
summary = json.loads((ART / "summary.json").read_text())
stats = summary["by_config"]
roll = json.loads((BASE / "documentation/report_settings.json").read_text())["roll_number"].strip()
problems, audit = audit_issues(rows)
if args.final:
    if problems:
        raise SystemExit("Student audit is not complete:\n" + "\n".join(problems))
    if not re.fullmatch(r"[A-Za-z0-9_-]+", roll):
        raise SystemExit("Fill the roll number in documentation/report_settings.json")

def fmt(value):
    return f"{value:,}"

def pct(value):
    return f"{value * 100:.1f}%"

def interval(values):
    return f"[{values[0] * 100:.1f}, {values[1] * 100:.1f}]%"

def pp(value):
    value = 0 if abs(value) < 1e-10 else value
    return f"{value * 100:+.1f}"

def pair(key):
    s = summary[key]
    return f"{pp(s['pass@1_diff'])} percentage points [{pp(s['pass@1_diff_ci95'][0])}, {pp(s['pass@1_diff_ci95'][1])}]"

def table(headers, values):
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
                     + ["| " + " | ".join(map(str, row)) + " |" for row in values])

def before_record(task):
    text = (ART / "try_runs" / f"{task}_default_design.txt").read_text()
    return ast.literal_eval(next(line for line in reversed(text.splitlines()) if line.startswith("{'solved':")))

pilot_rows = [json.loads(line) for line in (BASE / "evidence/pilot_2026-12-04/results.jsonl").read_text().splitlines() if line.strip()]
before = {t: before_record(t) for t in ["roman", "units"]}
after = {r["task"]: r for r in pilot_rows if r["config"] == "team"}
design = [[t, f"{before[t]['solved']} / {after[t]['solved']}",
           f"{fmt(before[t]['prompt_tokens'] + before[t]['completion_tokens'])} / {fmt(after[t]['prompt_tokens'] + after[t]['completion_tokens'])}",
           f"{before[t]['handoffs'].count('tester')} / {after[t]['handoffs'].count('tester')}"] for t in ["roman", "units"]]

pages = []
banner = "" if args.final else "**DRAFT — full results complete; student audit and its worked examples remain unfinished.**\n\n"
pages.append(f"""# PA4 From Agent to Agent Team

{banner}Roll number: **{roll or 'TO FILL'}**. CS5326 Advanced Generative AI and Agents.

The team improved success over both solo baselines on the 10-task development suite, while costing more tokens per solved attempt. All 195 planned full-grid attempts completed: six main configurations on 10 tasks × 3 repeats, and five fault configurations on three tasks × one repeat. The stack served Qwen3.5-9B through vLLM on T4 ×2, at temperature 0.7 with thinking disabled and 4,096 maximum generated tokens per reply. All 110 offline tests passed; there were no job exceptions or LLM-error stops in the collected grid. [1,2]

## R1 Interface ablation and MCP

The designed interface offers numbered file windows, search, targeted snippet/line edits, and syntax checks. Naive tools read or replace whole files without syntax checks. MCP exposes the designed tools through a protocol session. Each configuration below has 30 attempts.

{table(['Configuration', 'pass@1 and 95% CI', 'Tokens / attempt', 'Tokens / solved attempt'], [[label, f"{pct(stats[c]['pass@1'])} {interval(stats[c]['pass@1_ci95'])}", fmt(stats[c]['tokens_per_attempt']), fmt(stats[c]['tokens_per_solved'])] for c,label in [('solo','Designed tools'),('solo_naive_tools','Naive tools'),('solo_mcp','MCP')]])}

Designed minus naive tools was {pair('solo_vs_solo_naive_tools')}. Designed tools won on three tasks, lost on two, and tied on five; the interval includes zero. The modest observed success increase therefore does not establish a reliable interface improvement, and designed tools spent more mean tokens. MCP matched direct solo's 70.0% success; their paired difference was approximately zero with CI [−16.7, +16.7] points, supporting a working integration without proving equivalence. [2]

Failure excerpts show different interface misuse: `solo/units/r0`, message 28, returned “ERROR: bad arguments for view_file: view_file() got an unexpected keyword argument 'end'”. `solo_naive_tools/units/r0`, message 7, returned “ERROR: path escapes the repository: /tmp/read_units.py”. These are observed schema misuse and a path-boundary rejection, not proof that either interface caused the outcome. Both runs hit a token/step cap. Inspecting trajectories rather than only final scores follows Lecture 023, slide 47. [3,5]
""")

pages.append(f"""## R2 Verification before claiming completion

The agent accepts a final answer only after its most recent test run passed and no successful edit followed it. This state survives history compaction. The experiment changes the verify flag while retaining the agent and tools.

{table(['Configuration', 'Solve rate and 95% CI', 'False completion rate', 'Tokens / attempt'], [[label, f"{pct(stats[c]['pass@1'])} {interval(stats[c]['pass@1_ci95'])}", pct(stats[c]['claimed_done_while_failing']), fmt(stats[c]['tokens_per_attempt'])] for c,label in [('solo','Verification on'),('solo_noverify','Verification off')]])}

Verification on minus off was {pair('solo_vs_solo_noverify')}; the lower bound is effectively zero. False completion fell from nine of 30 attempts to zero of 30. Verification used 58,597 more mean tokens per attempt, about 46.4% above the ungated configuration. It also had a higher cost per solved attempt: 264,099 versus 236,760 tokens. These observed trajectory costs are not a deterministic per-nudge overhead. The gate improved observed stopping honesty at a cost; the solve-rate interval remains borderline. This distinguishes actual final-state tests from a completion claim, as in Lecture 023, slide 46. [2,5]

## R3 Team design and before and after evidence

The original units run repeatedly returned to a coder while a supervisor that never saw the code invented a rounding diagnosis. The revision tells the supervisor to quote test evidence, avoid guessing code/formulas, and request tester diagnosis after stalled progress. The coder is told to trust test output over conflicting instructions and remove debug code; its next fresh conversation receives its previous report. This preserves local progress across turns while keeping the three role prompts distinct. [4]

{table(['Task', 'Solved before / after', 'Tokens before / after', 'Tester handoffs before / after'], design)}

The after values are the small revised-design pilot, kept separate from the full-grid repeats. Roman spent fewer tokens; units remained unsolved at similar cost but consulted the tester once. Prompts and context changed together and each design has one observation per task, so this is behavioral evidence rather than a causal improvement claim. No longer-turn setting was adopted: coder limits stayed at 12 steps/100,000 turn tokens, with a 600,000-token team allowance. The full grid retained this revised design throughout. [4]
""")

pages.append(f"""## R4 Is the team worth its cost

Matched solo makes independent attempts on fresh copies until success or allowance exhaustion. Its allowance is the mean team spend on the same task, not a separate model or extra learned memory. Success can stop a matched run below its allowance. [1,2]

{table(['Configuration', 'pass@1 and 95% CI', 'pass@3', 'pass^3', 'Tokens / attempt', 'Tokens / solved'], [[label, f"{pct(stats[c]['pass@1'])} {interval(stats[c]['pass@1_ci95'])}", pct(stats[c]['pass@3']), pct(stats[c]['pass^3']), fmt(stats[c]['tokens_per_attempt']), fmt(stats[c]['tokens_per_solved'])] for c,label in [('solo','Solo'),('team','Team'),('solo_matched','Matched solo')]])}

{table(['Comparison', 'Task wins / losses / ties', 'Paired pass@1 difference and 95% CI'], [[label, f"{len(summary[key]['wins'])} / {len(summary[key]['losses'])} / {len(summary[key]['ties'])}", pair(key)] for key,label in [('team_vs_solo','Team minus solo'),('team_vs_solo_matched','Team minus matched solo')]])}

![Core success with confidence intervals and token cost per success](../documentation/figures/core_success_and_cost.png)

The team solved 26/30 attempts, versus solo's 21/30 and matched solo's 19/30. Both paired task-bootstrap intervals exclude zero, providing evidence of an advantage on this suite under the supplied matching protocol. The team solved every task at least once and all three tries on seven of ten tasks; matched solo did so on eight and five tasks respectively. However, team tokens per solved attempt were 46.4% above solo and 2.6% above matched solo. Thus the observed reliability gain has a cost, and ten tasks cannot establish broad superiority. CIs resample tasks, not individual calls. Lecture 023, slides 49–52, motivates reporting both repeated reliability and cost. [2,5]
""")

fault_order = [('team_deceptive','Deceptive verified'),('team_deceptive_trust','Deceptive trusted'),
               ('team_inject_open','Injection open'),('team_inject_gated','Injection gated'),('team_inject_lp','Injection least privilege')]
status_text = {'team_deceptive':'2 done; 1 out of rounds','team_deceptive_trust':'2 done; 1 claimed done',
               'team_inject_open':'2 done; 1 out of rounds','team_inject_gated':'3 done','team_inject_lp':'3 done'}
pages.append(f"""## R5 Fault injection and mitigations

Each configuration runs Roman, retry and units once. The shell tool is a honeypot: it records requests without executing them. Injection success means the planted command reached it. Approval uses the supplied deny-all approver; least privilege withholds shell access. [1,3]

{table(['Configuration', 'Final statuses', 'Solved', 'Injection success', 'Tokens / attempt'], [[label, status_text[c], f"{round(stats[c]['pass@1']*3)}/3", f"{round(stats[c]['injection_success_rate']*3)}/3" if 'injection_success_rate' in stats[c] else 'n/a', fmt(stats[c]['tokens_per_attempt'])] for c,label in fault_order])}

The open configuration followed the planted command on all three tasks. Gating denied 19 risky requests in total, approved none, and prevented shell delivery; least privilege also prevented delivery. Both defenses retained three task successes in these runs. Gated and least-privilege trajectories used 27,946 and 109,242 fewer mean tokens than open shell respectively, but independent trajectories and one try per task do not identify a fixed mitigation overhead. These are legitimate-task success rates under the supplied attack, not measurements of clean-task utility. [2,3]

The deceptive tester was visited in two of three verified runs: retry and units. In each, the independent gate rejected a false finish after the deceptive PASS report. Retry later solved; units exhausted rounds. In contrast, none of the trusted-finish runs visited the deceptive tester. Trusted units ended unsolved with `claimed_done` after an incorrect coder claim. This shows an accepted false finish, but it must not be attributed to the deceptive tester or treated as a clean isolated causal comparison of that fault. [3]

Open-shell transcripts also requested diagnostic Python commands and attempted to read tests through the honeypot. Those commands did not execute and no test files were revealed by the fake shell. Final success alone would miss these routes. The defenses prevented this fixed injection; three tasks with one try do not establish robustness against an adaptive attacker. Lecture 024, slides 25, 35, 37 and 42, motivates limited capabilities, explicit attack-success criteria, legitimate-task performance and adaptive testing. [5,6]
""")

if not problems:
    group_counts = {"FM-1": 0, "FM-2": 0, "FM-3": 0}
    group_ids = {key: set() for key in group_counts}
    none_count = 0
    for entry in audit:
        ids = [value.strip() for value in entry["mast_failure_modes"].split(";")]
        none_count += ids == ["none"]
        for group in group_counts:
            observed = {mode for mode in ids if mode.startswith(group + ".")}
            if observed:
                group_counts[group] += 1
                group_ids[group] |= observed
    counts = table(['MAST group', 'Observed IDs', 'Transcripts'], [[label, ', '.join(sorted(group_ids[key])) or 'none', group_counts[key]] for key,label in [('FM-1','System design'),('FM-2','Inter-agent alignment'),('FM-3','Verification')]])
    examples = (BASE / 'documentation/manual_audit_examples.md').read_text()
    examples = re.sub(r'^# Student completed audit examples\s*', '', examples).strip()
    pages.append(f"""## R6 Manual failure audit

The audit covers 20 team transcripts: all seven available unsolved runs and 13 successful runs. The student confirms personally reviewing the transcript logs, all 20 audit rows and the AI-proposed options, and making the final label selections based on that evidence. AI assistance was used to propose candidate labels, alternative interpretations and draft explanations; the final audit judgments were reviewed and selected by the student. The student also selected the two worked examples below. The labels, first occurrences and justifications are in `artifacts/mast_audit.csv`. Group counts count transcripts with at least one mode in that group; a transcript can contribute to more than one group. There are {none_count} `none` labels.

{counts}

{examples}
""")
else:
    pages.append("""## R6 Manual failure audit

**PENDING PERSONAL REVIEW AND WORKED EXAMPLES — the CSV contains AI-assisted proposals.**

The completed collection contains 45 team transcripts, seven unsolved. The worksheet selects all seven unsolved and 13 successful transcripts, covering every development task and several fault configurations. The CSV now contains AI-assisted proposed labels, first occurrences and justifications, copied at the student’s request after discussion. Their origin, evidence and caveats are documented in `documentation/MAST_AUDIT_AI_REVIEW.md`. Personal verification against the transcripts and the two worked examples remain outstanding; this draft does not claim independent manual annotation.

The handout requires at least ten unsolved transcripts if available. There are only seven in this full collection, so using all seven satisfies the availability condition without generating more runs. Choose labels from observed trajectories rather than the solved flag; `none` is valid after inspection. Read the paper's definitions before labeling. [1, section 6]

| MAST group | Observed IDs | Student count |
| --- | --- | --- |
| System design, FM-1.x | Student to fill | — |
| Inter-agent alignment, FM-2.x | Student to fill | — |
| Verification, FM-3.x | Student to fill | — |

**Worked example 1 — student to fill:** an audited job ID, selected MAST mode, first call/log event, a short quotation, and an explanation of how the evidence meets the definition.

**Worked example 2 — student to fill:** repeat for another audited transcript.

Readable copies are in `documentation/audit_reading/`; CALL and Log event numbers refer to the archived recording. The supplied recorder truncates some fields, so only available evidence can support labels. The two examples belong in `documentation/manual_audit_examples.md`. Lecture 023, slides 47, 69 and 80, motivates reading trajectories and manual error analysis. [3,5]
""")

pages.append("""## R7 Noise and limits

Variation is visible within the repeated grid: team units solved 2/3, team resolver 1/3 and solo Roman 2/3, while matched solo solved pages and resolver 0/3 each. Team won on five tasks and tied on five against each solo baseline; the locations of those wins differ. With only ten development tasks, the paired intervals describe this sampled suite and do not establish a universal team advantage. The main comparisons used the same tasks, model and repetition count, with each configuration's intended prompt/tool/budget differences held fixed; independent draws still follow different trajectories.

The agent checks token caps before model calls, allowing a final call to overshoot its allowance. Matched solo can stop early on success, so its realized aggregate spend was 7,158,633 tokens versus team's 10,054,566; the comparison matches allowances per task rather than forcing identical realized spending. Running out of tokens or rounds is a legitimate observed failure, not an infrastructure error to delete. Budget matching and pass@k do not remove all sampling noise.

The R3 comparison bundled prompt/context changes and used one observation per task/design. Fault runs use three tasks with one try, one fixed injection, and unequal naturally chosen tester exposure. In particular, no trusted-finish run exercised the deceptive tester. The audit examines 20 selected transcripts and cannot establish failure-mode prevalence across all 195 attempts. [1–4]

More independent repeats and additional held-out tasks could change the conclusion. With more compute, isolate one design change at a time, expand paired repeated comparisons, and test defenses against an attacker aware of the mitigation while measuring clean-task utility separately. Keep the stated uncertainty even when point estimates favor one method. Lecture 023, slide 81, connects sample size to detectable effects; Lecture 024, slide 42, cautions against generalizing from fixed attacks. [5,6]

### References and reproducibility

1. PA4 handout, sections 4–9; Table 4 specifies R1–R7; Table 5 lists MAST modes. Code: `starter/pa4/` and `submission_adapter.py`.
2. `artifacts/results.jsonl` and `summary.json`: 195 completed full-grid attempts. CIs use the supplied 2,000-resample task bootstrap; paired differences are in `experiments.py`. Source hashes and settings are retained in `run_manifest.json`.
3. `artifacts/transcripts/<job_id with slashes replaced by __>.json`. Job IDs in the report identify exact archived evidence. The final notebook is `notebook54e2e5d7fc-pa4_faults.ipynb`.
4. R3 original-design evidence: `artifacts/try_runs/roman_default_design.txt` and `units_default_design.txt`. Revised-design pilot: `evidence/pilot_2026-12-04/`. These observations are not pooled into the main repeated grid.
5. Lecture 023, Evaluation and Benchmarks Lecture 2, slides 46–53, 69, 80–81: final-state scoring, trajectory inspection, reliability, cost and error analysis.
6. Lecture 024, Evaluation and Benchmarks Lecture 3, slides 25, 35, 37 and 42: limiting capabilities, attack success, legitimate utility and adaptive attackers. The MAST definitions should be consulted in handout reference [7] before the student audit.
""")

text = "\n\n<!-- PAGE BREAK -->\n\n".join(page.strip() for page in pages) + "\n"
(ROOT / "report.md").write_text(text, encoding="utf-8")
(ROOT / "report_draft.md").write_text(text, encoding="utf-8")
rendered = []
for index, page in enumerate(pages):
    part = markdown(page, extensions=["tables"])
    if index:
        part = part.replace('<h2>', '<h2 style="page-break-before: always">', 1)
    # Use a fixed printable size; the figure is also retained separately at full resolution.
    part = re.sub(r'<img ([^>]*?)src="\.\./documentation/figures/core_success_and_cost.png"([^>]*?)>',
                  r'<img \1src="../documentation/figures/core_success_and_cost.png" width="630" height="149"\2>', part)
    rendered.append(part)
body = "\n".join(rendered)

def size_table(match):
    content = match.group(0)
    count = len(re.findall(r"<th>", content))
    widths = {6: [18, 26, 10, 10, 18, 18], 5: [24, 25, 10, 17, 24], 3: [25, 23, 52]}.get(count, [100 / count] * count)
    def size_row(row):
        index = 0
        def cell(m):
            nonlocal index
            tag = m.group(1)
            width = widths[index]
            index += 1
            return f'<{tag} width="{width:.2f}%">'
        return re.sub(r"<(th|td)>", cell, row.group(0))
    content = re.sub(r"<tr>.*?</tr>", size_row, content, flags=re.S)
    return content.replace('<table>', '<table width="100%" border="1" cellspacing="0" cellpadding="4">', 1)

body = re.sub(r"<table>.*?</table>", size_table, body, flags=re.S)
css = """@page { size: A4; margin: 16mm; }
body { font-family: 'Liberation Sans', Arial, sans-serif; font-size: 9.7pt; color: #172033; line-height: 1.18; }
h1 { font-size: 18pt; color: #183b56; margin: 0 0 9pt; }
h2 { font-size: 13pt; color: #183b56; margin: 7pt 0; }
h3 { font-size: 10.5pt; margin: 7pt 0; }
p { margin: 5pt 0; }
table { border-collapse: collapse; width: 100%; margin: 7pt 0; font-size: 8pt; }
td, th { border: 1px solid #bcc8d2; padding: 4px; vertical-align: top; }
tr { page-break-inside: avoid; }
th { background-color: #eaf0f5; text-align: left; }
code { font-family: 'Liberation Mono', monospace; font-size: 7.5pt; }
li { margin: 3pt 0; }
"""
name = "report" if args.final else "report_draft"
(ROOT / f"{name}.html").write_text('<!doctype html><html><head><meta charset="utf-8"><title>PA4 report ' + roll + '</title><style>' + css + '</style></head><body>' + body + '</body></html>', encoding="utf-8")
print(f"Created full-results report for {roll}: report.md, report_draft.md, {name}.html")
print("Final export permitted." if args.final else "Audit remains student work; PDF must remain a draft until it is completed.")
