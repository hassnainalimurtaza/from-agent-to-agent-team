# ---- Full experiment configuration: edit STAGE for each committed run ----
MODEL = "qwen3.5-9b"
STAGE = "core"  # core, ablations, faults
CONTINUE_FROM = ""  # Prior FULL run's extracted results.jsonl; leave empty for the first core run

TASK_ROOT = REPO / "tasks" / "dev"
TASKS = list_tasks(TASK_ROOT)
REPEATS = 3
FAULT_TASKS = ["roman", "retry", "units"]
FAULT_REPEATS = 1
CONCURRENCY = 12
AGENT_KWARGS = {"max_steps": 30}
TEAM_CFG = {}  # Keep the prompts/context already evaluated in the pilot; no new tuning
TRY_TASK = ""  # Skip individual demonstrations in the existing notebook
DEADLINE_H = 8.0  # Only checked BETWEEN configurations; this is not a hard job timeout
OUT = WORK / "pa4_full"

STAGES = {
    "core": ["solo", "team", "solo_matched"],
    "ablations": ["solo_mcp", "solo_naive_tools", "solo_noverify"],
    "faults": ["team_deceptive", "team_deceptive_trust", "team_inject_open",
               "team_inject_gated", "team_inject_lp"],
}
if STAGE not in STAGES:
    raise ValueError(f"Unknown STAGE: {STAGE}")
EXPERIMENTS = STAGES[STAGE]
print("Stage:", STAGE, "Configurations:", EXPERIMENTS, "Output:", OUT)
