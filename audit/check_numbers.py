"""Cross-check every benchmark number quoted in the report against the project's own result files (reports/*.json).
Usage: check_numbers.py REPO"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
R = Path(sys.argv[1]) / "reports"
load = lambda f: json.load(open(R / f, encoding="utf-8"))
wm, wr = load("nlu_eval_weather_main.json")["results"], load("nlu_eval_weather_retrained.json")["results"]
cm, cr = load("context_eval.json"), load("context_eval_retrained.json")
am, ar = load("nlu_eval_all_main.json")["results"], load("nlu_eval_all_retrained.json")["results"]
nz = load("normalizer_eval.json")
svm = load("dialect_id/svm_report.json")["report"]
pct = lambda x: round(100 * x, 1) if x <= 1.0 else round(x, 1)

checks = []  # (claim in report, expected, actual)
for label, res, sysname, want in [
    ("Table II rules", wr, "rules", (86.7, 67.8, 87.3, 64.3)),
    ("Table II MuRIL standard only", wm, "muril_std", (93.3, 76.3, 92.7, 79.8)),
    ("Table II MuRIL + dialect (original)", wm, "muril_dialect", (97.2, 81.8, 95.8, 88.7)),
    ("Table II MuRIL + dialect (deployed)", wr, "muril_dialect_retrained", (97.3, 81.1, 94.9, 86.8)),
]:
    a = res[sysname]["ALL"]
    got = tuple(pct(a[k]) for k in ("intent_acc", "slot_f1", "canon_f1", "frame_acc"))
    checks.append((label, want, got))
checks.append(("Haryanvi intent std vs dialect", (84.6, 98.1),
               (pct(wm["muril_std"]["hi:haryanvi"]["intent_acc"]), pct(wm["muril_dialect"]["hi:haryanvi"]["intent_acc"]))))
hi = [g for g in wm["muril_std"] if g.startswith("hi:ALL")][0]
checks.append((f"Hindi frame std -> std+norm ({hi})", (74.1, 86.6),
               (pct(wm["muril_std"][hi]["frame_acc"]), pct(wm["muril_std+norm"][hi]["frame_acc"]))))
gain = [round(100 * (wm["muril_dialect"][g]["slot_f1"] - wm["muril_std"][g]["slot_f1"]), 1) for g in wm["muril_std"]
        if g.startswith("ta:") and "ALL" not in g and "standard" not in g]
checks.append(("Tamil dialect span-F1 gain 4.5-6.6 (chennai, kongu, madurai, nellai)", (6.2, 4.9, 4.5, 6.6), tuple(gain)))
gap = max(abs(pct(wm["muril_dialect"]["ALL"][k]) - pct(wr["muril_dialect_retrained"]["ALL"][k]))
          for k in ("intent_acc", "slot_f1", "canon_f1", "frame_acc"))
gap_ctx = abs(pct(cm["muril_dialect"]["ALL"]["jga"]) - pct(cr["muril_dialect_retrained"]["ALL"]["jga"]))
checks.append(("Deployed within about 2.5 points of original (weather, follow-up JGA)", (1.9, 2.5), (round(gap, 1), round(gap_ctx, 1))))
for cond, label, want in [("ALL", "All", (70.7, 83.2, 80.7)), ("same-standard", "Same std", (72.4, 82.2, 81.1)),
                          ("cross-standard", "Cross std", (71.0, 78.8, 77.8)), ("same-dialect", "Same dia", (72.0, 84.3, 81.6)),
                          ("cross-dialect", "Cross dia", (69.6, 84.8, 81.4))]:
    checks.append((f"Table III {label} (rules/original/deployed)", want,
                   (pct(cr["rules"][cond]["jga"]), pct(cm["muril_dialect"][cond]["jga"]), pct(cr["muril_dialect_retrained"][cond]["jga"]))))
checks.append(("Table III oracle first turn (original/deployed)", (96.6, 95.2),
               (pct(cm["muril_dialect/oracle-turn1"]["ALL"]["jga"]), pct(cr["muril_dialect_retrained/oracle-turn1"]["ALL"]["jga"]))))
nc_orig = cm.get("muril_dialect/no-context", {}).get("ALL", {}).get("jga")
checks.append(("Table III no state (original/deployed)", (9.2, 6.7),
               (pct(nc_orig) if nc_orig is not None else "not in context_eval.json", pct(cr["muril_dialect_retrained/no-context"]["ALL"]["jga"]))))
checks.append(("All-60 intent: deployed vs standard-only", (68.0, 79.7),
               (pct(ar["muril_dialect_retrained"]["ALL"]["intent_acc"]), pct(am["muril_std"]["ALL"]["intent_acc"]))))
checks.append(("Haryanvi follow-up JGA deployed (71.8%)", 71.8, pct(cr["muril_dialect_retrained"]["L2=hi:haryanvi"]["jga"])))
checks.append(("Dialect ID macro-F1 0.913 (n=5,669)", (0.913, 5669), (round(svm["macro avg"]["f1-score"], 3), int(svm["macro avg"]["support"]))))
hi_f1 = [svm[k]["f1-score"] for k in svm if k.startswith("hi:")]
checks.append(("Hindi labels F1 within 0.95-0.99", True, all(0.945 <= f < 0.995 for f in hi_f1)))
checks.append(("Chennai 0.78 / Madurai 0.79", (0.78, 0.79), (round(svm["ta:chennai"]["f1-score"], 2), round(svm["ta:madurai"]["f1-score"], 2))))
checks.append(("Seq2seq vs lexicon exact match (73.0 vs 78.9)", (73.0, 78.9),
               (pct(nz["seq2seq/gold-dialect"]["exact"]), pct(nz["lexicon/gold-dialect"]["exact"]))))
for label, want, got in checks:
    ok = "" if want is None else ("OK " if (str(want) == str(got) or (isinstance(want, tuple) and tuple(want) == tuple(got))) else "CHECK")
    print(f"{ok:5} {label}: report={want} files={got}")
