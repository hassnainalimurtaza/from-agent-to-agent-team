"""Export a static scientific comparison for the printable report."""
from pathlib import Path
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parents[1]
s = json.loads((BASE / "starter/artifacts/summary.json").read_text())["by_config"]
configs = ["solo", "team", "solo_matched"]
labels = ["Solo", "Team", "Matched solo"]
colors = ["#6b7f93", "#167d8d", "#9c7852"]
y = np.arange(3)
fig, axes = plt.subplots(1, 2, figsize=(7.0, 1.65), constrained_layout=True)
values = np.array([100 * s[c]["pass@1"] for c in configs])
low = values - np.array([100 * s[c]["pass@1_ci95"][0] for c in configs])
high = np.array([100 * s[c]["pass@1_ci95"][1] for c in configs]) - values
axes[0].barh(y, values, color=colors, xerr=np.vstack([low, high]), capsize=3, error_kw={"linewidth": .8})
axes[0].set(yticks=y, yticklabels=labels, xlim=(0, 105), xlabel="pass@1 (%) with task-bootstrap 95% CI")
cost = [s[c]["tokens_per_solved"] / 1000 for c in configs]
axes[1].barh(y, cost, color=colors)
axes[1].set(yticks=y, yticklabels=labels, xlim=(0, 450), xlabel="Tokens per solved attempt (thousands)")
for i, value in enumerate(cost):
    axes[1].text(value + 6, i, f"{value:.1f}", va="center", fontsize=8)
for ax in axes:
    ax.invert_yaxis()
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=8)
    ax.xaxis.label.set_size(8)
    ax.grid(axis="x", color="#dddddd", linewidth=.5)
    ax.set_axisbelow(True)
out = BASE / "documentation" / "figures"
out.mkdir(exist_ok=True)
fig.savefig(out / "core_success_and_cost.png", dpi=240)
fig.savefig(out / "core_success_and_cost.pdf")
print("Created printable success/CI and cost chart.")
