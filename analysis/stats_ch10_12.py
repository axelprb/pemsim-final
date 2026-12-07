"""Analisis statistik tambahan mengikuti Banks Ch10-Ch12 dan Lecture 4.

Membaca runs/downtime_summary.csv, runs/downtime_summary_reps.csv, dan runs/warmup_summary.csv,
menulis tabel ke report/data/ dan angka ringkas ke runs/stats_ch10_12.json.

Pemakaian: .venv\\Scripts\\python.exe analysis\\stats_ch10_12.py
"""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
OUT = ROOT / "report" / "data"
RUN_MIN = 100000.0
CASES = "ABCDEF"
ALPHA = 0.05


def load(name):
    return list(csv.DictReader(open(RUNS / name)))


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def f2(x, d=2):
    return f"{x:.{d}f}"


summ = load("downtime_summary.csv")
idx = {(int(float(r["case"])), int(float(r["freq"])), int(float(r["policy"]))): r for r in summ}

# replikasi per skenario: key (case,freq,policy) -> dict kolom -> array
reps_raw = defaultdict(lambda: defaultdict(list))
sc_key = {int(r["scenario"]): (int(float(r["case"])), int(float(r["freq"])), int(float(r["policy"]))) for r in summ}
for r in load("downtime_summary_reps.csv"):
    k = sc_key[int(r["scenario"])]
    for col, v in r.items():
        if col not in ("scenario", "rep"):
            reps_raw[k][col].append(float(v))
reps = {k: {c: np.array(v) for c, v in d.items()} for k, d in reps_raw.items()}
result = {}

# ---------- Ch10: validasi Kasus A terhadap teori M/M/1 (uji t satu sampel)
a = reps[(1, 1, 1)]["Lq"]
n = len(a)
t0 = (a.mean() - 2.25) / (a.std(ddof=1) / math.sqrt(n))
tcrit = stats.t.ppf(1 - ALPHA / 2, n - 1)
pval = 2 * (1 - stats.t.cdf(abs(t0), n - 1))
result["validation_caseA"] = {"n": n, "mean": a.mean(), "sd": a.std(ddof=1), "mu0": 2.25,
                              "t0": t0, "tcrit": tcrit, "p": pval, "reject": bool(abs(t0) > tcrit)}

# ---------- Cek input (Lecture 4): rata-rata antar-kedatangan dan waktu proses vs nilai harapan
rows = []
for c in range(1, 7):
    r = reps[(c, 1, 1)]
    iat = RUN_MIN / r["nGen"]
    exp_svc = 8.0 if c == 2 else 7.5
    rows.append([CASES[c - 1], f2(iat.mean(), 3), "10.000", f2(r["Tpure"].mean(), 3), f2(exp_svc, 3)])
write("t_input_check.csv", ["Case", "Avg. interarrival", "E[A]", "Avg. service", "E[S]"], rows)

# ---------- Ukuran kinerja ala Lecture 4 (kebijakan resume)
rows = []
for c in range(1, 7):
    for f, nm in ((1, "Low"), (2, "High")):
        r = reps[(c, f, 1)]
        busy = r["util"].mean()                 # JaamSim: fraksi waktu benar-benar memproses
        down = r["totDown"].mean() / RUN_MIN    # fraksi waktu mesin rusak (sibuk maupun idle)
        rows.append([f"{CASES[c - 1]}-{nm}", f2(r["Wq"].mean()), f2(r["PWait"].mean(), 3),
                     f2(busy, 3), f2(down, 3), f2(max(0.0, 1 - busy - down), 3), f2(r["W"].mean(), 1)])
write("t_lecture4.csv", ["Case-freq.", "Avg. wait Wq (min)", "P(wait)", "Busy", "Down", "Idle", "W (min)"], rows)

# ---------- Ch12: uji t berpasangan (CRN) tiap kasus vs Kasus C, koreksi Bonferroni (K = 5)
K = 5
tq = stats.t.ppf(1 - ALPHA / (2 * K), n - 1)
rows = []
paired = {}
for f, nm in ((1, "Low"), (2, "High")):
    base = reps[(3, f, 1)]["Lq"]
    for c in (1, 2, 4, 5, 6):
        d = reps[(c, f, 1)]["Lq"] - base
        hw = tq * d.std(ddof=1) / math.sqrt(n)
        lo, hi = d.mean() - hw, d.mean() + hw
        sig = "yes" if (lo > 0 or hi < 0) else "no"
        rel = 100 * d.mean() / base.mean()
        rows.append([f"{CASES[c - 1]} - C ({nm})", f2(d.mean()), f"[{f2(lo)}, {f2(hi)}]", f"{rel:+.0f}%", sig])
        paired[f"{CASES[c - 1]}-{nm}"] = {"diff": d.mean(), "lo": lo, "hi": hi, "rel_pct": rel}
write("t_paired.csv", ["Comparison", "Mean diff. Lq", "Bonferroni 95% CI", "Relative", "Significant"], rows)
result["paired"] = paired
result["bonferroni"] = {"K": K, "alpha_each": ALPHA / K, "t": tq}

# ---------- Ch11: jumlah replikasi minimum untuk presisi epsilon (Banks eq. 11.x)
def min_reps(s0, eps):
    r = max(2, math.ceil((stats.norm.ppf(1 - ALPHA / 2) * s0 / eps) ** 2))
    while (stats.t.ppf(1 - ALPHA / 2, r - 1) * s0 / eps) ** 2 > r:
        r += 1
    return r


rows = []
for c in range(1, 7):
    for f, nm in ((1, "Low"), (2, "High")):
        x = reps[(c, f, 1)]["Lq"]
        s0 = x.std(ddof=1)
        hw = tcrit * s0 / math.sqrt(n)
        if s0 < 1e-9:
            rows.append([f"{CASES[c - 1]}-{nm}", f2(s0, 3), f2(hw, 3), "1", "1"])
            continue
        rows.append([f"{CASES[c - 1]}-{nm}", f2(s0, 3), f2(hw, 3), str(min_reps(s0, 0.2)), str(min_reps(s0, 0.1))])
write("t_samplesize.csv", ["Case-freq.", "S0 (10 reps)", "Half-width (R=10)", "R for e=0.2", "R for e=0.1"], rows)

# ---------- Ch11: bias inisialisasi (Kasus C, tanpa vs dengan warm-up 5000 mnt)
wp = RUNS / "warmup_summary.csv"
if wp.exists():
    wrows = load("warmup_summary.csv")
    rows = []
    pol = {1: "Resume", 2: "Reprocess", 3: "Scrap"}
    for r in wrows:
        k = (int(float(r["case"])), int(float(r["freq"])), int(float(r["policy"])))
        b = idx[k]
        rows.append([f"C-{'Low' if k[1] == 1 else 'High'}", pol[k[2]],
                     f"{f2(float(b['Lq']))} ± {f2(float(b['Lq_hw']))}",
                     f"{f2(float(r['Lq']))} ± {f2(float(r['Lq_hw']))}",
                     f"{float(r['Lq']) - float(b['Lq']):+.2f}"])
    write("t_warmup.csv", ["Case-freq.", "Policy", "Lq, no warm-up", "Lq, 5000-min warm-up", "Difference"], rows)

(RUNS / "stats_ch10_12.json").write_text(json.dumps(result, indent=2, default=float))
print(json.dumps(result, indent=2, default=float))
