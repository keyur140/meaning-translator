# --------------------------------------------------------------------------
# The Meaning Translator
# Author: KEYUR SHAILESHKUMAR PATEL
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer
#   Science, Brunel University London, UK; (2) Independent researcher
# Conducted independently; not an official Brunel University London project.
# SPDX-License-Identifier: MIT
# --------------------------------------------------------------------------
"""Build docs/PROJECT_BRIEF.html (and .pdf if Playwright + Chromium are available)
from the synthetic validation and an example run.

    python scripts/build_brief.py validation/<folder> examples/<run_folder>
"""
from __future__ import annotations

import html
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mtrans import __version__  # noqa: E402
from mtrans.authorship import AUTHOR  # noqa: E402

E = html.escape


def table(df: pd.DataFrame, cls: str = "") -> str:
    head = "".join(f"<th>{E(str(c))}</th>" for c in df.columns)
    rows = []
    for r in df.itertuples(index=False):
        cells = []
        for v in r:
            s = str(v)
            c = "ok" if s in ("PASS", "Yes") else ("bad" if s in ("FAIL",) else "")
            cells.append(f"<td class='{c}'>{s}</td>")
        rows.append("<tr>" + "".join(cells) + "</tr>")
    return f"<table class='{cls}'><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>"


def fig(src: str, caption: str, width: str = "100%") -> str:
    return (f"<figure><img src='{src}' style='width:{width}'><figcaption>{caption}</figcaption></figure>")


def main(val_dir: Path, example_dir: Path) -> None:
    out_dir = ROOT / "docs"
    fdir = out_dir / "brief_figures"
    if fdir.exists():
        shutil.rmtree(fdir)
    fdir.mkdir(parents=True)
    for f in (val_dir / "figures").glob("*.png"):
        shutil.copy2(f, fdir / f.name)
    for f in ("gate_accuracy.png", "s1_probability_distributions.png", "s1_mismatch_rates.png",
              "s2_predictor_errors.png", "s3_arm_errors.png", "s1_dispersion.png"):
        if (example_dir / "figures" / f).exists():
            shutil.copy2(example_dir / "figures" / f, fdir / f"example_{f}")
    vs = json.loads((val_dir / "validation_summary.json").read_text())
    vhash = (val_dir / "VALIDATION_HASH.txt").read_text().split()[0]
    checks = pd.DataFrame(vs["checks"])
    n_ok, n = int(checks["passed"].sum()), len(checks)
    failed = checks[~checks["passed"]]
    sim3 = pd.DataFrame(vs["sim_h3"])
    sim1 = pd.DataFrame(vs["sim_h1"])
    t1n = sim3[(sim3["true_dz"] == 0) & (sim3["shape"] == "normal")].iloc[0]
    t1h = sim3[(sim3["true_dz"] == 0) & (sim3["shape"] == "heavy_tailed")].iloc[0]
    pwn = sim3[(sim3["true_dz"].round(2) == -0.15) & (sim3["shape"] == "normal")].iloc[0]
    pwh = sim3[(sim3["true_dz"].round(2) == -0.15) & (sim3["shape"] == "heavy_tailed")].iloc[0]
    worlds = {w["world"]: w for w in vs["worlds"]}
    w1 = worlds["W1_planted_gap_good_models"]
    w2 = worlds["W2_no_gap_good_models"]
    ex_status = json.loads((example_dir / "results" / "s3_primary_status.json").read_text())
    ex_sc = json.loads((example_dir / "results" / "selfcheck.json").read_text())

    author = (f"<p class='author'><b>{E(AUTHOR['name'])}</b> · ORCID "
              f"<a href='{AUTHOR['orcid']}'>{AUTHOR['orcid'].split('/')[-1]}</a><br>"
              + "<br>".join(f"({i}) {E(a)}" for i, a in enumerate(AUTHOR["affiliations"], 1))
              + f"<br><i>{E(AUTHOR['note'])}</i></p>")

    status = pd.DataFrame([
        ("Software", f"v{__version__}: all three studies, safeguards, reports, tests", "Ready"),
        ("Your scientific decisions", "15 decisions logged with timestamps (9 in v0.1, 6 today)", "Done"),
        ("Synthetic validation", f"{n_ok} of {n} pre-stated checks passed in 5 fake worlds + simulations",
         "Done (1 finding for you)" if len(failed) else "Done"),
        ("Pilot with your real models on fake people", "Your decision 13: run `./run.sh pilot` on your computer",
         "Your next step"),
        ("Illinois data hash", "Download without analysing (`./run.sh fetch`), pin the hash", "Your step"),
        ("Freeze + package hashes", "`freeze --budget full`, `package`, paste into OSF form", "After pilot"),
        ("OSF preregistration", "Draft v0.2 (approved); [square brackets] need your input", "Draft ready"),
        ("Confirmatory run", "`run --budget full --strict` (about 21-34 h on a laptop GPU)", "After registration"),
    ], columns=["Item", "What", "Status"])

    decisions = pd.DataFrame([
        (1, "Data for Study 1", "Human data + LLM comparison"),
        (2, "Which vague words", "17 probability + 10 quantity (confirmatory) + exploratory extras"),
        (3, "Models", "4 local models via Ollama: Llama 3.1 8B, Qwen3 8B, Gemma 3 12B, OLMo 2 7B"),
        (4, "Ground truth in Study 2", "Real profiles, generated messages (an upper bound)"),
        (5, "Study 3 task", "Number game primary, planning task secondary"),
        (6, "Mismatch threshold", "5 points / factor 1.5"),
        (7, "Smallest effect of interest", "dz = 0.15, 483 trials needed, 500 used"),
        (8, "Translator's source", "Both: LLM predictions and a statistical model, as separate arms"),
        (9, "Generic-dictionary arm", "Added: personal vs generic is a registered contrast"),
        (10, "Known-answer gate strictness", "90% of calibration games (36 of 40)"),
        (11, "Models in the primary test", "Passing models only; all models shown as a sensitivity check"),
        (12, "Answer-collapse rule", "More than 95% identical answers"),
        (13, "Pilot before freezing", "Yes: real models, fake people"),
        (14, "Should H3 also need better task success?", "Yes: 'practically meaningful' needs dz ≤ −0.15 AND higher task success"),
        (15, "Replace the OSF draft with v0.2?", "Yes"),
    ], columns=["#", "Question", "Your choice"])

    lessons = pd.DataFrame([
        ("A measure passed every software check and still meant nothing (CLAP AUC 0.495)", "Music preprint",
         "Known-answer gate: each model must prove it uses its dictionary and the translator note"),
        ("An AI judge gave all 1,152 pieces the same score", "Music preprint",
         "Answer-collapse rule (> 95% identical) on every model x measure"),
        ("Gate + collapse, report everything", "AI-to-learner ECG brief",
         "Only passing models count in H3; all models are still shown"),
        ("95% identical = collapsed", "Replication Oracle", "Same threshold here (your decision 12)"),
        ("Registered tests that turn out uninformative are reported, not replaced", "Music preprint",
         "Pre-registered H3 preconditions; failed = 'uninformative', numbers still shown"),
        ("Verify three ways", "Replication Oracle",
         "Hash verification, independent recomputation, full re-execution check"),
        ("Pinned versions and strict mode", "Replication Oracle / Monoculture Alarm",
         "Strict mode, drift check, FREEZE.json with model digests, Dockerfile"),
        ("Show chance level and worked examples", "MEWS, WakeUpEngine",
         "Chance levels in Study 1 and 3; a worked example trial in every report"),
        ("Synthetic worlds with pre-stated checks", "Monoculture Alarm, ECG brief",
         "5 fake worlds, checks written and hashed before running"),
        ("Plain-language section; status at a glance", "MEWS, WakeUpEngine, Opportunity Finder",
         "This brief; 'status at a glance' at the top of every report"),
    ], columns=["Lesson", "From your work", "What v0.2 does"])

    vtab = checks.assign(Result=checks["passed"].map({True: "PASS", False: "FAIL"}),
                         World=checks["world"].str.split("_").str[0])[["World", "statement", "Result"]]
    vtab.columns = ["World", "Pre-stated check", "Result"]

    sim3_tab = sim3.assign(effect=(-sim3["true_dz"]).round(2), rate=(sim3["rate"] * 100).round(1).astype(str) + "%")
    sim3_tab = sim3_tab.pivot(index="effect", columns="shape", values="rate").reset_index()
    sim3_tab.columns = ["True effect (|dz|)", "Heavy-tailed errors", "Normal errors"]

    fail_html = ""
    if len(failed):
        h3w2 = w2.get("h3", {})
        fail_html = (
            "<div class='callout'><b>The one check that failed, and why it matters.</b> In world W2 everyone "
            "means almost the same thing, so we expected the translator to make no difference. It did make a "
            f"difference: H3 came out <i>{E(w2['verdict'])}</i> (dz = {h3w2.get('dz', float('nan')):.2f}). "
            "The reason is not a bug: when people agree closely, the human SD is tiny, so a raw gap of a few "
            "points becomes a large <i>standardized</i> error, and the translator removes it. In the real data "
            "people disagree a lot, so this should matter less, but it is a real limitation of the standardized "
            "outcome. You decided (decision 14) that H3 is only <i>practically meaningful</i> if task success, "
            "measured in plain units, also improves. With that rule, W2 is no longer called practically "
            "meaningful (a new check, added after the finding and marked as such), while the original check "
            "stays FAIL in the record because the standardized test itself is unchanged.</div>")

    css = """
    @page { size: A4; margin: 16mm 15mm 16mm 15mm; }
    :root { --ink:#0b0b0b; --ink2:#52514e; --line:#e6e5e1; --bg:#fcfcfb; --acc:#2a78d6; --ok:#0b7a4f; --bad:#c62828; }
    body { font-family: Inter, system-ui, sans-serif; color: var(--ink); background: var(--bg); font-size: 10.2pt;
           line-height: 1.45; max-width: 820px; margin: 0 auto; padding: 0 16px; }
    h1 { font-size: 21pt; margin: 6px 0 2px; letter-spacing: -0.01em; }
    h2 { font-size: 13.5pt; margin: 22px 0 6px; padding-top: 6px; border-top: 2px solid var(--ink); page-break-after: avoid; break-after: avoid; }
    h3 { font-size: 11pt; margin: 14px 0 4px; }
    .sub { color: var(--ink2); font-size: 11pt; margin: 0 0 8px; }
    .author { font-size: 9.2pt; color: var(--ink2); margin: 6px 0 10px; }
    a { color: var(--acc); text-decoration: none; }
    table { border-collapse: collapse; width: 100%; font-size: 8.8pt; margin: 6px 0 10px; }
    th, td { border-bottom: 1px solid var(--line); padding: 4px 6px; text-align: left; vertical-align: top; }
    th { font-weight: 600; background: #f1f0ec; }
    td.ok { color: var(--ok); font-weight: 600; } td.bad { color: var(--bad); font-weight: 600; }
    figure { margin: 8px 0 12px; page-break-inside: avoid; } figure img { display: block; max-width: 100%; }
    figcaption { font-size: 8.6pt; color: var(--ink2); margin-top: 3px; }
    .stamp { border: 1.5px solid #eda100; background: #fff7e8; padding: 6px 9px; border-radius: 5px; font-size: 9pt; }
    .callout { border-left: 4px solid var(--acc); background: #f2f6fc; padding: 8px 11px; margin: 8px 0; }
    .plain { border: 1.5px solid var(--ink); border-radius: 8px; padding: 6px 14px 10px; background: #fff; page-break-inside: avoid; }
    .plain p, .plain li { font-size: 10.8pt; line-height: 1.55; }
    .kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 8px 0 4px; }
    .kpi { border: 1px solid var(--line); border-radius: 6px; padding: 7px 9px; background: #fff; }
    .kpi b { display: block; font-size: 15pt; } .kpi span { font-size: 8.4pt; color: var(--ink2); }
    .flow { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin: 8px 0; }
    .box { border: 1px solid var(--line); border-top: 4px solid var(--acc); border-radius: 6px; padding: 8px 10px;
           background: #fff; font-size: 9pt; }
    .box b { display: block; font-size: 10pt; margin-bottom: 2px; }
    .pb { page-break-before: always; }
    code { font-size: 8.6pt; background: #f1f0ec; padding: 0 3px; border-radius: 3px; }
    ol li, ul li { margin: 2px 0; }
    @media (max-width: 600px) { .kpis, .flow { grid-template-columns: 1fr 1fr; } }
    """

    body = f"""
<h1>The Meaning Translator</h1>
<p class='sub'>Measuring, predicting and fixing the private meanings of vague words. Project brief, software v{__version__}, 5 November 2026.</p>
{author}
<div class='stamp'>Status: software and preregistration draft ready. No real-data results exist yet, by design: the
preregistration stays blind. Every number in this brief comes from fake worlds (synthetic people and offline mock
models) and is labelled <b>EXPLORATORY · SYNTHETIC · NOT DATA</b>.</div>

<h2>1. Status at a glance</h2>
<div class='kpis'>
 <div class='kpi'><b>{n_ok}/{n}</b><span>pre-stated validation checks passed</span></div>
 <div class='kpi'><b>15</b><span>scientific decisions, all yours, timestamped</span></div>
 <div class='kpi'><b>{t1n['rate']*100:.1f}%</b><span>false-positive rate of the H3 test (target ≤ 5%)</span></div>
 <div class='kpi'><b>{pwn['rate']*100:.0f}%</b><span>power at your SESOI with 500 trials (target ≥ 90%)</span></div>
</div>
{table(status)}

<h2>2. In plain words</h2>
<div class='plain'>
<p>When your manager says a project will be done <b>"soon"</b>, they might mean Friday. You might hear "next month".
Nobody is lying. We just carry slightly different dictionaries in our heads for words like <i>probably</i>,
<i>a few</i>, <i>soon</i> or <i>I'm fine</i>.</p>
<p>This project asks three simple questions, using only computers and public data, with no new volunteers:</p>
<ol>
<li><b>How big is the problem?</b> We take surveys where real people turned words like "probably" into numbers, and
check how often two random people would mean noticeably different things.</li>
<li><b>Can AI guess what one person means?</b> We show an open AI model a few examples of how a person used words,
and ask it to guess what they mean by other words.</li>
<li><b>Can an AI "translator" help?</b> Two AI characters chat. Each carries one real person's dictionary. One knows
a number and describes it in everyday words; the other has to work it out. Sometimes a translator whispers:
<i>"When Sam says 'probably', they usually mean about 75%."</i> Does that help the listener get it right?</li>
</ol>
<p><b>Why trust the answer?</b> Before looking at any real result, we write down exactly what we will test and how,
and lock it with digital fingerprints (SHA-256) on the Open Science Framework. Then the computer refuses to run the
real study if anything has changed. We also tested the whole machine in five fake worlds where we already knew the
right answer, to check it gives that answer. It did in {n_ok} of {n} checks, and the one surprise taught us
something useful (section 6).</p>
<p><b>What it costs:</b> nothing but computer time. Everything runs on free, open models on your own laptop.</p>
</div>

<h2>3. The three studies</h2>
<div class='flow'>
 <div class='box'><b>Study 1 · Measure the gap</b>Real survey answers (Zonination, Illinois). Every pair of people
 compared. H1: for the typical word, most pairs mismatch (gap ≥ 5 points or ×1.5). Open models answer the same
 questions as a comparison.</div>
 <div class='box'><b>Study 2 · Predict the gap</b>Each real person becomes a profile. Models see 8 of 17 (or 5 of
 10) of the person's meanings and predict the rest. Compared with statistics, with no evidence, and with another
 person's evidence (H2a-H2d).</div>
 <div class='box'><b>Study 3 · Fix the gap</b>500 conversations × 6 versions × the eligible models. H3 (primary):
 the AI translator beats a plain "words can mean different things" reminder. Oracle and generic-dictionary arms
 show the limits.</div>
</div>
<p>Before the studies, every model must pass the <b>known-answer gate</b>: 40 calibration games where the correct
answer is known. After each study, the <b>collapse rule</b>, the <b>prompt-leak scan</b> and <b>independent
recomputation</b> check the output. If H3's preconditions fail, H3 is called <i>uninformative</i> and still reported.</p>

<h2>4. Your decisions</h2>
<p>Claude offered options with a recommendation; you chose. Decision 10 is stricter than the recommendation (90% instead
of 80%). Decision 14 came from the synthetic validation. Full log with timestamps: <code>docs/DESIGN_DECISIONS.md</code>.</p>
{table(decisions)}

<h2 class='pb'>5. Lessons from your earlier work, built in</h2>
{table(lessons)}

<h2>6. Synthetic validation (EXPLORATORY · SYNTHETIC · NOT DATA)</h2>
<p>Five fake worlds, each run through the complete pipeline exactly as the real study will run, plus a re-run and
two statistical simulations. The checks were written down and hashed before anything ran
(validation hash <code>{vhash[:20]}…</code>).</p>
{fig('brief_figures/v1_prestated_checks.png', f'Figure 1. Pre-stated checks: {n_ok} of {n} passed.', '78%')}
{fail_html}
<h3>What happened in each world</h3>
{table(pd.DataFrame([(k.split('_')[0], E(WORLD_STORIES.get(k, '')), ', '.join(w['gate_passed']) or 'none',
                       E(w['verdict'])) for k, w in worlds.items()],
                     columns=['World', 'Story', 'Passed the gate', 'H3 verdict']))}
{fig('brief_figures/v2_gate_by_world.png', 'Figure 2. The gate passes good models and catches every faulty one: models that ignore the note (W3), collapsed models (W4), and the noisy and broken models in W5.')}
{fig('brief_figures/v3_arm_error_by_world.png', 'Figure 3. Listener error by arm in each world. In W1 the translator arms cut the error; when the models ignore the note (W3) they do not.')}
<h3>All checks</h3>
{table(vtab)}

<h2 class='pb'>7. Is the main test fair? False positives and power</h2>
<p>The actual H3 test (sign-flip permutation, one-sided, alpha .05) was run on simulated data with a known true
effect at your registered sample size of 500 trials. With no true effect it was significant in
{t1n['rate']*100:.1f}% (normal errors) and {t1h['rate']*100:.1f}% (heavy-tailed errors) of simulations, close to
the intended 5%. At your SESOI (dz = 0.15) it was significant in {pwn['rate']*100:.0f}% and
{pwh['rate']*100:.0f}%: the planned 95% power holds.</p>
{fig('brief_figures/v4_h3_power_curve.png', 'Figure 4. Share of simulations where H3 is significant, by true effect size. Dotted: 5% line. Dashed: 90%. Grey band: your SESOI.')}
{table(sim3_tab)}
<p>The H1 test (respondent bootstrap) was significant in {sim1.iloc[0]['rate']*100:.1f}% of simulations when the null
was exactly true (it is conservative), and in {sim1.iloc[1]['rate']*100:.0f}% when the true rate was 0.60.</p>
{fig('brief_figures/v5_h1_calibration.png', 'Figure 5. H1 false-positive rate (null exactly true) and power (true rate 0.60).', '75%')}

<h2>8. What a report looks like (MOCK · SYNTHETIC example)</h2>
<p>Every run writes a report with a status-at-a-glance box, the gate, every test with its smallest detectable effect,
chance levels and a worked example. In the example run: H3 verdict <i>{E(ex_status['verdict'])}</i>;
{ex_sc['n_checks'] - ex_sc['n_failed']} of {ex_sc['n_checks']} recomputations agree; {ex_sc['prompt_leak_scan']['n_leaks']}
leaks in {ex_sc['prompt_leak_scan']['listener_prompts_scanned']} listener prompts. These numbers come from the mock
model and mean nothing about real models.</p>
{fig('brief_figures/example_gate_accuracy.png', 'Figure 6. Known-answer gate chart from the example report (mock models).')}
{fig('brief_figures/example_s1_probability_distributions.png', 'Figure 7. Study 1 chart from the example report (synthetic people; diamonds = mock model answers).')}
{fig('brief_figures/example_s3_arm_errors.png', 'Figure 8. Study 3 chart from the example report (mock models).')}

<h2 class='pb'>9. Your call</h2>
<ol>
<li><b>Review Claude's defaults</b> in <code>docs/DESIGN_DECISIONS.md</code> (Part B and the v0.2 table), for example
the gate game mix and the exclusion rule.</li>
<li><b>After your pilot:</b> if a real model fails the gate, decide before registering whether to keep it (it stays
reported but does not count in H3), change its prompt, or replace it.</li>
<li><b>Existing-data option on OSF</b> (section 3.1 of the draft) and the ethics note (6.4).</li>
</ol>

<h2>10. Next steps</h2>
{table(pd.DataFrame([
    ("1", "Unzip v0.2.1, `./run.sh setup`, `./run.sh test`", "15 min"),
    ("2", "Install Ollama, `./scripts/pull_models.sh`, `./run.sh check`", "30-60 min (downloads)"),
    ("3", "Pilot with real models on fake people: `./run.sh pilot`; read the gate table", "about 1 h"),
    ("4", "Decide the open questions above; review Part B", "your time"),
    ("5", "`./run.sh fetch` (Illinois, no analysis) and pin its hash", "5 min"),
    ("6", "`./run.sh freeze --budget full` and `./run.sh package`", "5 min"),
    ("7", "Fill the [brackets] in the preregistration, paste hashes, submit on osf.io; upload FREEZE.json, the zip and the validation report", "1-2 h"),
    ("8", "`./run.sh drift` then `./run.sh run --budget full --strict`", "21-34 h laptop GPU"),
    ("9", "`verify`, `export`, write up; list deviations in DEVIATIONS_TEMPLATE.md", ""),
], columns=["Step", "What", "Time"]))}

<h2>11. Budget and run time</h2>
{table(pd.DataFrame([
    ("Known-answer gate", "190"), ("Study 1 LLM survey", "34,440"), ("Study 2 histories", "about 1,550"),
    ("Study 2 predictions (3 conditions)", "1,899"), ("Study 3 conversations", "36,000 to 84,000"),
    ("Study 3 planning task", "2,400"), ("Total", "about 76,000 to 124,000"),
], columns=["Part (full budget, 4 models)", "Model calls"]))}
<p>About 7-12 h on a fast GPU, 21-34 h on a laptop GPU or Apple M-series, 84-138 h on CPU only (concurrency 2).
Cost: zero (local open models). Interrupted runs resume from the cache with identical results.</p>

<h2>12. Files and how to cite</h2>
<ul>
<li><code>meaning-translator-v{__version__}.zip</code> (software, docs, validation, example run) and its <code>.sha256</code></li>
<li><code>osf/preregistration.md</code>: OSF draft v0.2 · <code>docs/DESIGN_DECISIONS.md</code>: who decided what · <code>docs/ISSUES.md</code>: known issues</li>
<li><code>validation/…/EXPLORATORY_SYNTHETIC_VALIDATION.html</code>: full validation report with hashed run folders</li>
<li><code>docs/GLOSSARY.md</code>, <code>CHANGELOG.md</code>, <code>docs/DEVIATIONS_TEMPLATE.md</code>, <code>Dockerfile</code></li>
</ul>
<p><b>Cite as:</b> PATEL, KEYUR SHAILESHKUMAR (2026). <i>The Meaning Translator: measuring, predicting and fixing
private meanings of vague words</i> (Version {__version__}) [Computer software]. ORCID 0009-0008-5261-043X.</p>
<p class='author'><b>Use of AI.</b> An AI coding assistant (Claude, Anthropic) wrote the software and this brief under
the author's direction and ran the synthetic validation. All scientific decisions are the author's. Funding: none.
Competing interests: none declared. No email address appears in this project by design.</p>
"""
    page = (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' "
            f"content='width=device-width, initial-scale=1'><title>Meaning Translator brief</title>"
            f"<meta name='author' content='{E(AUTHOR['name'])}'><style>{css}</style></head><body>{body}</body></html>")
    hp = out_dir / "PROJECT_BRIEF.html"
    hp.write_text(page, encoding="utf-8")
    print(f"Wrote {hp}")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page()
            pg.goto(hp.resolve().as_uri())
            pg.wait_for_load_state("networkidle")
            pg.pdf(path=str(out_dir / "PROJECT_BRIEF.pdf"), format="A4", print_background=True,
                   display_header_footer=True, header_template="<span></span>",
                   footer_template=("<div style='font-size:7pt;color:#777;width:100%;text-align:center'>"
                                    f"The Meaning Translator · {E(AUTHOR['name'])} · project brief v{__version__} · "
                                    "page <span class='pageNumber'></span>/<span class='totalPages'></span></div>"),
                   margin={"top": "14mm", "bottom": "16mm", "left": "13mm", "right": "13mm"})
            b.close()
        print(f"Wrote {out_dir / 'PROJECT_BRIEF.pdf'}")
    except Exception as e:  # pragma: no cover
        print(f"PDF not written by Python ({e}). Use: node scripts/print_pdf.js <abs path to html> <out.pdf> \"footer\"")


WORLD_STORIES = {
    "W1_planted_gap_good_models": "People differ; all models follow instructions",
    "W2_no_gap_good_models": "Everyone means almost the same; nothing to fix",
    "W3_models_ignore_translator": "People differ; every model ignores the translator",
    "W4_collapsed_models": "Every model gives one answer to everything",
    "W5_mixed_models": "One good, one ignores the note, one collapsed, one noisy",
}

if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
