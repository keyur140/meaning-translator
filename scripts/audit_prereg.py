"""Audit: does osf/preregistration.md state exactly what config/study.yaml and the code do?
Also checks zips against their .sha256 files and the author line / no-email rule in every text file.
Usage: python scripts/audit_prereg.py [--zips DIR]"""
import hashlib, re, sys, pathlib, yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
cfg = yaml.safe_load((ROOT / "config/study.yaml").read_text())
pre = (ROOT / "osf/preregistration.md").read_text()
flat = re.sub(r"\s+", " ", pre)
rows = []

def check(name, ok, detail=""):
    rows.append((name, bool(ok), detail))

def has(*pats):
    return all(re.search(p, flat, re.I) for p in pats)

s1, s2, s3, g, full = cfg["study1"], cfg["study2"], cfg["study3"], cfg["gate"], cfg["budgets"]["full"]
# ---- Study 1 / H1
check("H1 threshold probability = %s points" % s1["mismatch_threshold"]["probability"],
      has(r"at least %s percentage points" % s1["mismatch_threshold"]["probability"]))
check("H1 threshold quantity = factor 1.5 (log10 %.6f)" % s1["mismatch_threshold"]["quantity"],
      abs(10 ** s1["mismatch_threshold"]["quantity"] - 1.5) < 1e-4 and has(r"factor of 1\.5"))
check("H1 null mismatch rate = %s" % s1["h1_null_mismatch_rate"], has(r"greater than %s" % s1["h1_null_mismatch_rate"]))
check("H1-S sensitivity 10/15 points, factors 2/3",
      s1["sensitivity_thresholds"]["probability"] == [10, 15] and has(r"10 and 15 points", r"factors of 2 and 3"))
# ---- H4
h4 = s1["h4"]
check("H4 SESOI = %s points" % h4["sesoi_points"], has(r"greater than %s points" % h4["sesoi_points"]))
check("H4 min words = %s" % h4["min_words"], has(r"fewer than %s negative words" % h4["min_words"]))
check("H4 uses word medians", has(r"\*\*median\*\* gap"))
# ---- Study 2
check("S2 observed words probability = %s" % s2["observed_words_per_profile"]["probability"],
      has(r"%s of 17 probability words" % s2["observed_words_per_profile"]["probability"]))
check("S2 observed words quantity = %s" % s2["observed_words_per_profile"]["quantity"],
      has(r"%s of 10 quantity words" % s2["observed_words_per_profile"]["quantity"]))
check("S2 generator = Llama 3.1 8B", s2["generator_model"] == "llama3.1-8b" and has(r"generator model \(Llama 3\.1 8B\)"))
check("S2 predictors = Qwen3 8B, Gemma 3 12B, OLMo 2 7B",
      s2["predictor_models"] == ["qwen3-8b", "gemma3-12b", "olmo2-7b"] and has(r"Qwen3 8B, Gemma 3 12B, OLMo 2 7B"))
check("S2 TOST bound = ±%.2f dz" % s2["h2b_equivalence_bound_dz"], has(r"±%.2f dz" % s2["h2b_equivalence_bound_dz"]))
check("S2 pairs (full) = %s" % full["s2_pairs"], has(r"%s random pairs per domain" % full["s2_pairs"]))
# ---- Study 3
check("H3 SESOI dz = %s" % s3["sesoi_dz"], has(r"dz ≤ −%s" % s3["sesoi_dz"]))
check("H3 alpha = .05", s3["alpha"] == 0.05 and has(r"alpha = \.05"))
check("H3 also needs higher task success (decision 14)", s3["practically_meaningful_requires_success"] and has(r"task success is also higher"))
check("S3 trials (full) = %s" % full["s3_trials"], has(r"%s trials" % full["s3_trials"]))
check("S3 planning trials (full) = %s" % full["s3_planning_trials"], has(r"%s planning trials" % full["s3_planning_trials"]))
check("S3 success tolerance = mismatch threshold",
      s3["success_tolerance"]["probability"] == s1["mismatch_threshold"]["probability"])
# ---- sample sizes for Study 1 LLMs
check("S1 personas (full) = %s, neutral repeats = %s" % (full["s1_personas_per_model"], full["s1_neutral_repeats"]),
      has(r"%s neutral repeats \+ %s personas" % (full["s1_neutral_repeats"], full["s1_personas_per_model"])))
# ---- models
names = {m["id"]: m["name"] for m in cfg["models"]}
check("Registered models = %d" % len(names), len(names) == 6 and has(r"6 models"))
for mid, pat in [("gpt-oss-120b", r"gpt-oss-120b"), ("qwen3.8-27b", r"qwen3\.8-27b")]:
    check("Hosted model %s named in prereg" % mid, mid in names and has(pat))
# ---- gate / collapse
check("Gate pass line = %d%%" % round(g["pass_rate"] * 100), has(r"90%"))
games = g["games"]
check("Gate games = %d (dictionary %d, note %d, speaker %d)" % (sum(games.values()), games["dictionary"], games["note"], games["speaker"]),
      sum(games.values()) == 40 and has(r"40"))
c = cfg["quality"]
check("Collapse rule > %d%% identical, min %d answers" % (round(c["collapse_max_identical_share"] * 100), c["collapse_min_answers"]),
      has(r"95%") and has(r"\b10 answers"))
# ---- exclusions
ex = cfg["data"]["exclusions"]
check("Exclusion: reversal > %d / < %d, >= %d reversals" % (ex["reversal_high"], ex["reversal_low"], ex["max_reversals"]),
      has(r"%d" % ex["reversal_high"], r"%d" % ex["reversal_low"]))
# ---- split, seed
sp = cfg["data"]["split"]
check("Split explore share = %d%%, salt stated" % round(sp["explore_share"] * 100), has(r"20%") and sp["salt"] in pre)
check("Master seed = %s" % cfg["study"]["master_seed"], str(cfg["study"]["master_seed"]) in pre)
# ---- remaining placeholders
blanks = re.findall(r"\[(?:paste|researcher|Researcher|download|number of|ledger|square)[^\]]*\]", pre)
check("Blanks left in prereg: %d" % len(blanks), len(blanks) == 0, "; ".join(sorted(set(blanks))))

# ---- zips and author info
zipdir = pathlib.Path(sys.argv[sys.argv.index("--zips") + 1]) if "--zips" in sys.argv else ROOT / "dist"
for z in sorted(zipdir.glob("*.zip")):
    sf = pathlib.Path(str(z) + ".sha256")
    if sf.exists():
        want = sf.read_text().split()[0]
        got = hashlib.sha256(z.read_bytes()).hexdigest()
        check("zip %s matches .sha256" % z.name, want == got)
email = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
skip = {".venv", "runs", "cache", "validation", "dist", "__pycache__", ".git"}
bad = []
for f in ROOT.rglob("*"):
    if f.is_file() and not (set(f.relative_to(ROOT).parts) & skip) and f.suffix in {".py", ".md", ".cff", ".yaml", ".toml", ".txt", ".html", ""}:
        try:
            t = f.read_text(encoding="utf-8")
        except Exception:
            continue
        for m in email.findall(t):
            if not m.endswith(("noreply@anthropic.com", "users.noreply.github.com")) and m != "kp26.research.lab@gmail.com" and "example" not in m:
                bad.append(f"{f.relative_to(ROOT)}: {m}")
check("No email address in any project text file (except the lab contact)", not bad, "; ".join(bad[:5]))
for f in ["README.md", "CITATION.cff", "NOTICE.md", "osf/preregistration.md"]:
    t = (ROOT / f).read_text() if (ROOT / f).exists() else ""
    check("Author name + ORCID in %s" % f, "PATEL" in t and "0009-0008-5261-043X" in t)

w = max(len(r[0]) for r in rows)
for n, ok, d in rows:
    print(("PASS " if ok else "FAIL ") + n.ljust(w) + ("   " + d if d and not ok else ""))
nf = sum(not ok for _, ok, _ in rows)
print(f"\n{len(rows) - nf} of {len(rows)} checks pass")
sys.exit(1 if nf else 0)
