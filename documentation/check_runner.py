"""Exercise the notebook runner with fake local jobs; no GPU, HTTP, or task tests.

This checks stage sizing, idempotent resume, transcript continuation, manifest
rejection and final packaging. All simulated results live in a temporary folder.
"""
from pathlib import Path
import contextlib
import io
import json
import tempfile
import zipfile

BASE = Path(__file__).resolve().parents[1]
CELLS = BASE / "documentation" / "kaggle_cells"

class FakeExperiments:
    def make_jobs(self, config, tasks, repeats, task_root, work_root, llm_fn,
                  team_cfg, agent_kwargs, team_rows):
        if config == "solo_matched":
            team = [r for r in team_rows if r.get("config") == "team"]
            assert len(team) == 30
        jobs = {}
        for task in tasks:
            for rep in range(repeats):
                jid = f"{config}/{task}/r{rep}"
                def job(jid=jid, task=task, rep=rep):
                    transcript = work_root / "transcripts" / (jid.replace("/", "__") + ".json")
                    transcript.parent.mkdir(parents=True, exist_ok=True)
                    transcript.write_text(json.dumps({"simulation": True, "job_id": jid}))
                    return {"config": config, "task": task, "rep": rep, "solved": rep != 1,
                            "prompt_tokens": 100, "completion_tokens": 10, "wall_s": 0,
                            "status": "done"}
                jobs[jid] = job
        return jobs

    def summarize(self, rows, k):
        assert k == 3
        return {config: {"attempts": sum(r["config"] == config for r in rows)}
                for config in {r["config"] for r in rows}}

    def compare(self, rows, a, b):
        return {"simulation": True, "a": a, "b": b}

class FakeEvaluation:
    def __init__(self):
        self.calls = 0

    def run_grid(self, jobs, out_path, concurrency, on_result):
        assert concurrency == 12
        rows = [json.loads(s) for s in out_path.read_text().splitlines()] if out_path.exists() else []
        done = {r["job_id"] for r in rows if "solved" in r}
        for jid, job in jobs.items():
            if jid not in done:
                self.calls += 1
                row = {"job_id": jid, **job()}
                with out_path.open("a") as stream:
                    stream.write(json.dumps(row) + "\n")
                on_result(row)
        return [json.loads(s) for s in out_path.read_text().splitlines()]

def configure(work, stage, previous=""):
    work.mkdir(parents=True, exist_ok=True)
    env = {
        "REPO": BASE / "starter", "WORK": work,
        "list_tasks": lambda root: sorted(p.name for p in root.iterdir() if (p / "ISSUE.md").is_file()),
        "E": FakeEvaluation(), "X": FakeExperiments(), "llm_fn": object(),
        "display": lambda value: None, "proc": None, "stop_server": lambda proc: None,
    }
    exec((CELLS / "config.py").read_text().replace('STAGE = "core"', f'STAGE = "{stage}"', 1), env)
    env["CONTINUE_FROM"] = str(previous)
    return env

def run(env):
    exec((CELLS / "run.py").read_text(), env)

with tempfile.TemporaryDirectory(prefix="pa4_full_runner_check_") as temp:
    root = Path(temp)
    with contextlib.redirect_stdout(io.StringIO()):
        core = configure(root / "core", "core")
        run(core)
        assert len(core["rows"]) == 90
        assert core["E"].calls == 90
        run(core)
        assert len(core["rows"]) == 90 and core["E"].calls == 90
        ablation = configure(root / "ablation", "ablations", core["RESULTS"])
        run(ablation)
        assert len(ablation["rows"]) == 180 and ablation["E"].calls == 90
        assert len(list((ablation["OUT"] / "transcripts").glob("*.json"))) == 180
        fault = configure(root / "fault", "faults", ablation["RESULTS"])
        run(fault)
        assert len(fault["rows"]) == 195 and fault["E"].calls == 15
        exec((CELLS / "summary.py").read_text(), fault)
        assert fault["missing_all"] == []
        with zipfile.ZipFile(fault["PACKAGE"]) as archive:
            assert len([name for name in archive.namelist() if name.startswith("transcripts/")]) == 195
            assert "run_manifest.json" in archive.namelist() and "summary.json" in archive.namelist()
        mismatch = configure(root / "mismatch", "ablations", core["RESULTS"])
        mismatch["TEAM_CFG"] = {"coder_steps": 20}
        try:
            run(mismatch)
        except RuntimeError as error:
            assert "team_cfg" in str(error)
        else:
            raise AssertionError("Changed settings were accepted")
        assert not mismatch["RESULTS"].exists()
print("PASS: 90 core + 90 ablations + 15 faults; resume skips completed jobs; continuation preserves 195 transcripts;")
print("      final ZIP contains all results/transcripts; mismatched settings rejected before copying results.")
