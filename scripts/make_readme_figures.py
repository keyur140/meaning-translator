"""Charts for README/paper, drawn only from run files (no typed-in numbers). Okabe-Ito colour-blind-safe palette.
Usage: python scripts/make_readme_figures.py <explore_run_dir> <s2_rescore_run_dir> <groq_gate_run_dir> <out_dir>"""
import sys, pathlib
import pandas as pd, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUN, S2RUN, GATE, OUT = map(pathlib.Path, sys.argv[1:5]); OUT.mkdir(parents=True, exist_ok=True)
OI = {"blue": "#0072B2", "orange": "#E69F00", "green": "#009E73", "verm": "#D55E00", "sky": "#56B4E9",
      "purple": "#CC79A7", "yellow": "#F0E442", "grey": "#7a7a7a"}
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150})
NAMES = {"gpt-oss-120b": "gpt-oss-120b", "qwen3.8-27b": "Qwen 3.8 27B", "llama3.1-8b": "Llama 3.1 8B",
         "qwen3-8b": "Qwen3 8B", "olmo2-7b": "OLMo 2 7B", "gemma3-12b": "Gemma 3 12B"}
NEG = ["we doubt", "improbable", "unlikely", "probably not", "little chance", "almost no chance", "highly unlikely", "chances are slight"]
foot = "Exploratory: real 20% of respondents (33 people), run 2026-11-20."

def save(fig, name):
    fig.tight_layout(); fig.savefig(OUT / f"{name}.png", bbox_inches="tight"); fig.savefig(OUT / f"{name}.svg", bbox_inches="tight"); plt.close(fig)

# 1 gate leaderboard
g = pd.concat([pd.read_csv(RUN / "results/gate_summary.csv").assign(host="local"),
               pd.read_csv(GATE / "results/gate_summary.csv").assign(host="hosted")]).sort_values("accuracy")
fig, ax = plt.subplots(figsize=(7.5, 3.6))
ax.barh([NAMES[m] for m in g.model_id], g.accuracy * 100, color=[OI["blue"] if h == "hosted" else OI["orange"] for h in g.host])
ax.axvline(90, color=OI["verm"], ls="--", lw=2); ax.text(90.5, -0.6, "pass line 90%", color=OI["verm"], fontsize=9)
for y, v in enumerate(g.accuracy * 100): ax.text(v - 1, y, f"{v:.1f}%", va="center", ha="right", color="white", fontsize=9, weight="bold")
ax.set_xlim(0, 100); ax.set_xlabel("known-answer games correct (of 40)")
ax.set_title("Known-answer gate: only the larger models pass", loc="left", weight="bold")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=OI["blue"], label="hosted (Groq)"), Patch(color=OI["orange"], label="local (Ollama)")], loc="lower right", frameon=False)
save(fig, "gate_leaderboard")

# 2 negative vs positive word gaps
d = pd.read_csv(RUN / "results/s1_llm_vs_human_dispersion.csv"); d = d[d.domain == "probability"].copy()
d["gap"] = d.llm_median - d.human_median; d["neg"] = d.word.isin(NEG)
m = d.groupby(["model_id", "neg"]).gap.mean().unstack()
order = list(m.index); x = np.arange(len(order)); w = 0.38
fig, ax = plt.subplots(figsize=(7.5, 3.8))
ax.bar(x - w / 2, m[True], w, color=OI["verm"], label="8 negative words (\"unlikely\", \"probably not\" ...)")
ax.bar(x + w / 2, m[False], w, color=OI["green"], label="8 positive words")
for i, (a, b) in enumerate(zip(m[True], m[False])):
    ax.text(i - w / 2, a + 0.8, f"+{a:.0f}", ha="center", fontsize=9); ax.text(i + w / 2, max(b, 0) + 0.8, f"{b:+.0f}", ha="center", fontsize=9)
ax.axhline(10, color=OI["grey"], ls=":", lw=1.5, label="H4 threshold (+10 points)"); ax.set_ylim(-3, 52)
ax.set_xticks(x, [NAMES[i] for i in order]); ax.set_ylabel("model median − people median (points)")
ax.set_title("Small models read \"no\" words as far more likely than people do", loc="left", weight="bold")
ax.legend(frameon=False, fontsize=8.5, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0)); ax.text(0, -0.2, foot, transform=ax.transAxes, fontsize=8, color=OI["grey"])
save(fig, "negative_words_gap")

# 3 H1
h = pd.read_csv(RUN / "results/s1_primary_H1_domain_tests.csv")
lab = [f"{r.dataset.capitalize()} · {r.domain} (n={r.n_respondents})" for r in h.itertuples()]
fig, ax = plt.subplots(figsize=(7.5, 2.8))
y = np.arange(len(h))[::-1]
ax.barh(y, h.median_mismatch_rate * 100, color=[OI["blue"] if s else OI["grey"] for s in h.supported])
ax.errorbar(h.median_mismatch_rate * 100, y, xerr=[(h.median_mismatch_rate - h.ci_lo) * 100, (h.ci_hi - h.median_mismatch_rate) * 100], fmt="none", ecolor="black", capsize=4)
ax.axvline(50, color=OI["verm"], ls="--", lw=2); ax.set_yticks(y, lab); ax.set_xlim(0, 100)
ax.set_xlabel("median share of pairs of people who disagree on a word (95% CI)")
ax.set_title("People disagree on probability words", loc="left", weight="bold")
save(fig, "h1_disagreement")

# 4 Study 3 arms
a = pd.read_csv(RUN / "results/s3_trials_scored.csv")
arms = ["no_help", "generic_clarify", "mediator_stat", "mediator_generic", "mediator_predicted", "mediator_oracle"]
lbl = ["No help", "Please\nclarify", "Stat\nnote", "Dictionary\nnote", "Predicted\nnote", "Oracle\nnote"]
err = a.groupby("arm").abs_err_std.mean().reindex(arms); suc = a.groupby("arm").success.mean().reindex(arms) * 100
fig, ax = plt.subplots(figsize=(7.5, 3.6)); x = np.arange(len(arms))
ax.bar(x, err, color=[OI["verm"]] + [OI["purple"]] * 5)
for i, v in enumerate(err): ax.text(i, v + 0.02, f"{v:.2f}", ha="center", fontsize=9)
ax2 = ax.twinx(); ax2.plot(x, suc, "o-", color=OI["green"], lw=2); ax2.set_ylim(0, 100); ax2.set_ylabel("task success %", color=OI["green"])
ax2.spines["top"].set_visible(False)
ax.set_xticks(x, lbl); ax.set_ylabel("listener error (lower is better)")
ax.set_title("Study 3: any help beats no help", loc="left", weight="bold")
ax.text(0, -0.28, foot + " 32 trials per arm, 4 local models pooled.", transform=ax.transAxes, fontsize=8, color=OI["grey"])
save(fig, "study3_arms")
print("figures written to", OUT)
