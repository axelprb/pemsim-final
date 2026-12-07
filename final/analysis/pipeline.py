"""Pipeline laporan akhir Soal 10-13 (Banks Bab 13, Example 1).

Menjalankan eksperimen JaamSim, mengolah data mentah menjadi tabel/grafik laporan, dan memverifikasi
keaslian data serta kesesuaiannya dengan soal. Semua angka di laporan berasal dari file yang ditulis
skrip ini (report/data/*.csv dan report/data/numbers.json).

Pemakaian (dari folder tugas-bab13):
    .venv\\Scripts\\python.exe final\\analysis\\pipeline.py run       # jalankan semua eksperimen JaamSim
    .venv\\Scripts\\python.exe final\\analysis\\pipeline.py analyze   # statistik, tabel, grafik
    .venv\\Scripts\\python.exe final\\analysis\\pipeline.py verify    # pemeriksaan otomatis
    .venv\\Scripts\\python.exe final\\analysis\\pipeline.py all       # ketiganya berurutan
"""
import csv
import datetime as dt
import hashlib
import json
import math
import platform
import re
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import matplotlib
import numpy as np
from scipy import stats

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

FINAL = Path(__file__).resolve().parents[1]
ROOT = FINAL.parent
JAAMSIM = Path(r"C:\Users\ACER\Downloads\setup_app\JaamSim2026-05.exe")
MODELS = FINAL / "models"
RAW = FINAL / "runs" / "raw"
PROC = FINAL / "runs" / "processed"
DATA = FINAL / "report" / "data"
FIG = FINAL / "report" / "figures"
MANIFEST = FINAL / "runs" / "run_manifest.json"
VERIFY_JSON = FINAL / "runs" / "verification.json"
for d in (RAW, PROC, DATA, FIG):
    d.mkdir(parents=True, exist_ok=True)

MAIN_CFG = "downtime_final.cfg"
REPS = 50
SEED = "101-104"  # RandomSeed E_IAT, E_Svc, E_TTF, E_TTR (progres: 1-4)
RUN_MIN = 100000.0
ALPHA = 0.05
COLS = ["case", "freq", "policy", "Lq", "Qmax", "Qend", "done", "scrap", "W", "Tsvc", "Tpure", "nDown",
        "nFail", "nBusyFail", "totDown", "util", "Wq", "PWait", "nGen"]
CASES = "ABCDEF"
FREQ = {1: "Low", 2: "High"}
POL = {1: "Resume", 2: "Reprocess", 3: "Scrap"}
BOOK = {"A": 2.31, "B": 3.26, "C": 4.11, "D": 3.24, "E": 0.52, "F": 1.13}  # Tabel 1 Banks (rata-rata 5 rep)

# Eksperimen pendukung: file include kecil yang hanya menimpa pengaturan Simulation.
AUX = {
    "warmup": ("exp_warmup.cfg",
               "# Cek bias inisialisasi (Banks Bab 11): Kasus C (skenario 13-18) dengan warm-up 5000 mnt.\n"
               "Include 'downtime_final.cfg'\n"
               "Simulation InitializationDuration { 5000  min }\n"
               "Simulation StartingScenarioNumber { 13 }\nSimulation EndingScenarioNumber { 18 }\n"),
    "trace": ("exp_trace_C_low.cfg",
              "# Soal 10(b): rekam antrean vs waktu, Kasus C frekuensi rendah resume (skenario 13), replikasi 1.\n"
              "Include 'downtime_final.cfg'\n"
              "Define ExpressionLogger { QTrace }\n"
              "QTrace DataSource { { '[MachineQ].QueueLength' } { '[Machine].down' } }\n"
              "QTrace ValueTraceList { { '[MachineQ].QueueLength' } { '[Machine].down' } }\n"
              "Simulation StartingScenarioNumber { 13 }\nSimulation EndingScenarioNumber { 13 }\n"
              "Simulation NumberOfReplications { 1 }\n"),
    "repro": ("exp_repro.cfg",
              "# Cek reproduksibilitas: jalankan ulang skenario 13-18 replikasi 1-3 secara terpisah.\n"
              "Include 'downtime_final.cfg'\n"
              "Simulation StartingScenarioNumber { 13 }\nSimulation EndingScenarioNumber { 18 }\n"
              "Simulation NumberOfReplications { 3 }\n"),
}


# ======================================================================================= util
def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rel(p):
    return Path(p).resolve().relative_to(ROOT).as_posix()


def fmt(x, d=2):
    """Angka gaya Indonesia: koma desimal, titik ribuan."""
    s = f"{x:,.{d}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def num(s):
    s = s.strip()
    return float(re.sub(r"\[.*\]$", "", s)) if s else float("nan")


def read_dat(path):
    """Kembalikan (header, reps[(scenario, rep)] -> list nilai, jaamsim_summary[scenario] -> (mean, hw))."""
    with open(path, newline="") as f:
        rows = list(csv.reader(f, delimiter="\t"))
    header = [h for h in rows[0][2:] if h.strip()]
    reps, summ = {}, {}
    for r in rows[1:]:
        if len(r) < 3:
            continue
        cells = r[2:] + [""] * (2 * len(header))
        # Setiap output menempati dua kolom: (nilai, kosong) di baris replikasi, (rata-rata, half-width)
        # di baris ringkasan JaamSim. Dibaca per posisi agar nilai kosong (NaN) tidak menggeser kolom.
        if r[1].strip():
            reps[(int(r[0]), int(r[1]))] = [num(cells[2 * i]) for i in range(len(header))]
        else:
            summ[int(r[0])] = [(num(cells[2 * i]), num(cells[2 * i + 1])) for i in range(len(header))]
    return header, reps, summ


def by_scenario(reps):
    out = defaultdict(list)
    for (sc, rp), v in sorted(reps.items()):
        out[sc].append(dict(zip(COLS, v)))
    return out


def key_of(row):
    return int(row["case"]), int(row["freq"]), int(row["policy"])


def ci(x):
    x = np.asarray(x, dtype=float)
    n = len(x)
    m = x.mean()
    s = x.std(ddof=1) if n > 1 else 0.0
    hw = stats.t.ppf(1 - ALPHA / 2, n - 1) * s / math.sqrt(n) if n > 1 else 0.0
    return m, s, hw


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


# ======================================================================================= run
def run_cfg(cfg):
    """Jalankan JaamSim mode batch tanpa GUI, pindahkan output ke runs/raw, catat sidik jarinya."""
    base = cfg.stem
    for f in list(MODELS.glob(base + ".dat")) + list(MODELS.glob(base + ".log")) + list(MODELS.glob(base + "-*.log")):
        f.unlink()
    cmd = [str(JAAMSIM), str(cfg), "-b", "-h"]
    ps = (f"$p = Start-Process -FilePath '{JAAMSIM}' -ArgumentList '\"{cfg}\"','-b','-h' "
          f"-Wait -PassThru -WorkingDirectory '{MODELS}'; exit $p.ExitCode")
    start = dt.datetime.now().astimezone()
    t0 = time.time()
    proc = subprocess.run(["powershell", "-NoProfile", "-Command", ps])
    dur = time.time() - t0
    outputs = []
    for f in [MODELS / (base + ".dat"), MODELS / (base + ".log")] + sorted(MODELS.glob(base + "-*.log")):
        if f.exists():
            dst = RAW / f.name
            shutil.move(str(f), str(dst))
            outputs.append({"file": rel(dst), "bytes": dst.stat().st_size, "sha256": sha256(dst)})
    log = RAW / (base + ".log")
    # JaamSim hanya menulis .log jika ada pesan; tanpa file log berarti tidak ada error.
    errors = log.read_text(errors="ignore").count("ERROR") if log.exists() else 0
    print(f"{cfg.name}: exit={proc.returncode}, {dur:.1f} s, outputs={len(outputs)}, log errors={errors}")
    return {"config": rel(cfg), "config_sha256": sha256(cfg), "command": " ".join(cmd),
            "started": start.isoformat(timespec="seconds"), "duration_s": round(dur, 1),
            "exit_code": proc.returncode, "log_error_count": errors, "outputs": outputs}


def stage_run():
    for name, (fname, text) in AUX.items():
        (MODELS / fname).write_text(text, encoding="utf-8", newline="\n")
    manifest = {
        "created": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "host": platform.node(), "os": platform.platform(), "python": sys.version.split()[0],
        "jaamsim": {"path": str(JAAMSIM), "bytes": JAAMSIM.stat().st_size, "sha256": sha256(JAAMSIM)},
        "settings": {"replications": REPS, "RandomSeed": SEED, "run_length_min": RUN_MIN},
        "experiments": {},
    }
    manifest["experiments"]["main"] = run_cfg(MODELS / MAIN_CFG)
    for name, (fname, _) in AUX.items():
        manifest["experiments"][name] = run_cfg(MODELS / fname)
    MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print("manifest ->", rel(MANIFEST))


# ======================================================================================= analyze
def load_main():
    header, reps, summ = read_dat(RAW / "downtime_final.dat")
    return header, reps, summ, by_scenario(reps)


def summarize(sc_rows, path_summary, path_reps):
    out = []
    with open(path_reps, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "rep"] + COLS)
        for sc, rows in sc_rows.items():
            for i, r in enumerate(rows, 1):
                w.writerow([sc, i] + [f"{r[c]:.10g}" for c in COLS])
    for sc, rows in sc_rows.items():
        rec = {"scenario": sc}
        for c in COLS:
            m, s, hw = ci([r[c] for r in rows])
            rec.update({c: m, c + "_sd": s, c + "_hw": hw,
                        c + "_min": min(r[c] for r in rows), c + "_max": max(r[c] for r in rows)})
        rec["n"] = len(rows)
        out.append(rec)
    keys = list(out[0].keys())
    write_csv(path_summary, keys, [[f"{r[k]:.10g}" if isinstance(r[k], float) else r[k] for k in keys] for r in out])
    return {key_of(r): r for r in out}


def read_trace(path):
    lines = path.read_text().splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith("this.SimTime"))
    arr = np.array([[float(x) for x in l.split("\t")] for l in lines[i + 1:] if l.strip()])
    return arr[:, 0] * 60.0, arr[:, 1], arr[:, 2]  # jam -> menit


def trace_analysis(t, q, down):
    iv, s = [], None
    for ti, d in zip(t, down):
        if d == 1 and s is None:
            s = ti
        elif d == 0 and s is not None:
            iv.append((s, ti))
            s = None
    rec, peak = [], []
    for a, b in iv:
        k = np.searchsorted(t, b)
        if k >= len(t):
            continue
        j = k
        while j < len(t) and q[j] > 2:
            j += 1
        if j < len(t):
            rec.append(t[j] - b)
        peak.append(q[np.searchsorted(t, a):k + 1].max(initial=0))
    # rata-rata antrean terhadap waktu dari trace (untuk dicocokkan dengan output JaamSim)
    tt = np.append(t, RUN_MIN)
    lq = float(np.sum(q * np.diff(tt)) / RUN_MIN)
    return iv, np.array(rec), np.array(peak), lq


def plot_trace(t, q, iv, path):
    plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 300, "savefig.bbox": "tight"})
    fig, axes = plt.subplots(2, 1, figsize=(3.5, 3.4))
    for ax, (a, b) in zip(axes, [(0, RUN_MIN), (20000, 30000)]):
        m = (t >= a) & (t <= b)
        ax.step(t[m], q[m], where="post", lw=0.5, color="#2a5d9f")
        for s, e in iv:
            if e >= a and s <= b:
                ax.axvspan(max(s, a), min(e, b), color="#c0392b", alpha=0.25, lw=0)
        ax.set_xlim(a, b)
        ax.set_ylabel("Parts in queue")
    axes[0].set_title("Case C, low-frequency failures (shaded = machine down)", fontsize=8)
    axes[1].set_xlabel("Simulation time (min)")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_lq(S, path):
    fig, ax = plt.subplots(figsize=(3.5, 2.2))
    x = np.arange(6)
    for k, (f, col, name) in enumerate([(1, "#2a5d9f", "Low-frequency"), (2, "#c0392b", "High-frequency")]):
        m = [S[(c, f, 1)]["Lq"] for c in range(1, 7)]
        h = [S[(c, f, 1)]["Lq_hw"] for c in range(1, 7)]
        ax.bar(x + (k - 0.5) * 0.38, m, 0.38, yerr=h, color=col, alpha=0.85, label=name,
               error_kw={"lw": 0.6, "capsize": 1.5})
    ax.set_xticks(x, [f"Case {c}" for c in CASES])
    ax.set_ylabel("Avg. parts in queue")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)


def min_reps(s0, eps):
    r = max(2, math.ceil((stats.norm.ppf(1 - ALPHA / 2) * s0 / eps) ** 2))
    while (stats.t.ppf(1 - ALPHA / 2, r - 1) * s0 / eps) ** 2 > r:
        r += 1
    return r


def stage_analyze():
    _, reps, _, sc_rows = load_main()
    S = summarize(sc_rows, PROC / "summary.csv", PROC / "reps.csv")
    R = {key_of(rows[0]): rows for rows in sc_rows.values()}  # replikasi per (case,freq,policy)
    col = lambda k, c: np.array([r[c] for r in R[k]])
    N = {"reps": str(REPS), "seed": str(SEED), "runs": str(len(reps))}

    # --- Cek input
    rows = []
    for c in range(1, 7):
        k = (c, 1, 1)
        iat = RUN_MIN / col(k, "nGen")
        rows.append([CASES[c - 1], fmt(iat.mean(), 3), "10,000", fmt(col(k, "Tpure").mean(), 3),
                     "8,000" if c == 2 else "7,500"])
    write_csv(DATA / "t_input_check.csv", ["Case", "Avg. interarrival", "E[A]", "Avg. service", "E[S]"], rows)

    # --- Soal 10: Lq per kasus
    rows = []
    for c in range(1, 7):
        lo, hi = S[(c, 1, 1)], S[(c, 2, 1)]
        rows.append([CASES[c - 1], fmt(BOOK[CASES[c - 1]]), f"{fmt(lo['Lq'])} ± {fmt(lo['Lq_hw'])}",
                     f"{fmt(lo['Lq_min'])}-{fmt(lo['Lq_max'])}", f"{fmt(hi['Lq'])} ± {fmt(hi['Lq_hw'])}"])
        N[f"lq_{CASES[c - 1]}_low"] = fmt(lo["Lq"])
        N[f"lq_{CASES[c - 1]}_high"] = fmt(hi["Lq"])
        N[f"lqhw_{CASES[c - 1]}_low"] = fmt(lo["Lq_hw"])
        N[f"lqrange_{CASES[c - 1]}_low"] = f"{fmt(lo['Lq_min'])}-{fmt(lo['Lq_max'])}"
    write_csv(DATA / "t10_lq.csv", ["Case", "Book", "Low freq.", f"Range ({REPS} reps)", "High freq."], rows)

    # --- Ukuran kinerja antrean (resume)
    rows = []
    for c in range(1, 7):
        for f in (1, 2):
            k = (c, f, 1)
            busy = S[k]["util"]
            down = S[k]["totDown"] / RUN_MIN
            rows.append([f"{CASES[c - 1]}-{FREQ[f]}", fmt(S[k]["Wq"]), fmt(S[k]["PWait"], 3), fmt(busy, 3),
                         fmt(down, 3), fmt(max(0.0, 1 - busy - down), 3), fmt(S[k]["W"], 1)])
    write_csv(DATA / "t_queue.csv", ["Case-freq.", "Avg. wait Wq (min)", "P(wait)", "Busy", "Down", "Idle", "W (min)"], rows)
    N["wq_C_low"] = fmt(S[(3, 1, 1)]["Wq"], 1)
    N["wq_A_low"] = fmt(S[(1, 1, 1)]["Wq"], 1)
    N["busy_C_low"] = fmt(S[(3, 1, 1)]["util"])

    # --- Soal 11
    rows = []
    for c in range(1, 7):
        for f in (1, 2):
            k = (c, f, 1)
            per = col(k, "nBusyFail") / col(k, "done")
            nf = col(k, "nFail")
            avgd = (col(k, "totDown") / nf).mean() if nf.min() > 0 else None
            rows.append([f"{CASES[c - 1]}-{FREQ[f]}", fmt(per.mean(), 3), "-" if avgd is None else fmt(avgd),
                         fmt(S[k]["Tsvc"] - S[k]["Tpure"]), fmt(S[k]["Tsvc"]),
                         fmt(100 * S[k]["totDown"] / RUN_MIN), fmt(S[k]["W"], 1), fmt(S[k]["Lq"])])
            if c == 3:
                N[f"dpp_C_{FREQ[f].lower()}"] = fmt(per.mean(), 3)
                N[f"dur_C_{FREQ[f].lower()}"] = fmt(avgd)
                N[f"delay_C_{FREQ[f].lower()}"] = fmt(S[k]["Tsvc"] - S[k]["Tpure"])
                N[f"tsvc_C_{FREQ[f].lower()}"] = fmt(S[k]["Tsvc"], 1)
                N[f"pdown_C_{FREQ[f].lower()}"] = fmt(100 * S[k]["totDown"] / RUN_MIN)
                N[f"cycles_C_{FREQ[f].lower()}"] = fmt(nf.mean(), 0)
    write_csv(DATA / "t11_freq.csv", ["Case-freq.", "Downtimes / part", "Avg. downtime (min)", "Delay / part (min)",
                                      "Service compl. (min)", "% down", "W (min)", "Lq"], rows)

    # --- Uji t berpasangan (CRN) terhadap Kasus C, Bonferroni K = 5
    K = 5
    tq = stats.t.ppf(1 - ALPHA / (2 * K), REPS - 1)
    rows, paired = [], {}
    for f in (1, 2):
        base = col((3, f, 1), "Lq")
        for c in (1, 2, 4, 5, 6):
            d = col((c, f, 1), "Lq") - base
            hw = tq * d.std(ddof=1) / math.sqrt(REPS)
            lo, hi = d.mean() - hw, d.mean() + hw
            rel_ = 100 * d.mean() / base.mean()
            sig = lo > 0 or hi < 0
            rows.append([f"{CASES[c - 1]} - C ({FREQ[f]})", fmt(d.mean()), f"[{fmt(lo)}, {fmt(hi)}]",
                         ("0%" if abs(rel_) < 0.5 else f"{rel_:+.0f}%"), "yes" if sig else "no"])
            paired[(c, f)] = (d.mean(), lo, hi, rel_, sig)
    write_csv(DATA / "t_paired.csv", ["Comparison", "Mean diff. Lq", "Bonferroni 95% CI", "Relative", "Significant"], rows)
    N["bonf_t"] = fmt(tq)
    low_rel = [paired[(c, 1)][3] for c in (1, 2, 4, 5, 6)]
    N["paired_low_range"] = f"{fmt(-max(low_rel), 0)}-{fmt(-min(low_rel), 0)}"
    N["paired_low_allsig"] = "ya" if all(paired[(c, 1)][4] for c in (1, 2, 4, 5, 6)) else "tidak"
    N["paired_B_high_rel"] = f"{paired[(2, 2)][3]:+.0f}".replace("-", "−")
    N["paired_D_high_sig"] = "signifikan secara statistik" if paired[(4, 2)][4] else "tidak signifikan"
    N["paired_D_high_diff"] = fmt(paired[(4, 2)][0])
    N["paired_D_high_rel"] = f"{paired[(4, 2)][3]:+.1f}".replace(".", ",")
    N["paired_B_high_sig"] = "signifikan" if paired[(2, 2)][4] else "tidak signifikan"

    # --- Soal 12-13
    rows = []
    for c in range(1, 7):
        for f in (1, 2):
            for p in (1, 2, 3):
                k = (c, f, p)
                done, scrap, qend = S[k]["done"], S[k]["scrap"], S[k]["Qend"]
                arrived = done + scrap + qend
                unstable = qend > 100
                lq = f"{fmt(S[k]['Lq'], 0)} (growing)" if unstable else fmt(S[k]["Lq"])
                w = "∞ (unstable)" if unstable else ("-" if done == 0 else fmt(S[k]["W"], 1))
                ts = "-" if done == 0 else fmt(S[k]["Tsvc"])
                rows.append([f"{CASES[c - 1]}-{FREQ[f]}", POL[p], lq, w, ts, fmt(60 * done / RUN_MIN),
                             fmt(100 * scrap / max(arrived, 1), 1)])
    write_csv(DATA / "t12_policy.csv", ["Case-freq.", "Policy", "Lq", "W (min)", "Service compl. (min)",
                                        "Good parts / h", "% scrapped"], rows)
    N["lq_C_high_reproc"] = fmt(S[(3, 2, 2)]["Lq"])
    N["lq_C_high_resume"] = fmt(S[(3, 2, 1)]["Lq"])
    scrap_hi = [100 * S[(c, 2, 3)]["scrap"] / (S[(c, 2, 3)]["done"] + S[(c, 2, 3)]["scrap"] + S[(c, 2, 3)]["Qend"])
                for c in (3, 4, 5, 6)]
    good_hi = [60 * S[(c, 2, 3)]["done"] / RUN_MIN for c in (3, 4, 5, 6)]
    scrap_lo = [100 * S[(c, 1, 3)]["scrap"] / (S[(c, 1, 3)]["done"] + S[(c, 1, 3)]["scrap"] + S[(c, 1, 3)]["Qend"])
                for c in (3, 4, 6)]
    N["scrap_high_range"] = f"{fmt(min(scrap_hi), 0)}-{fmt(max(scrap_hi), 0)}"
    N["good_high_range"] = f"{fmt(min(good_hi))}-{fmt(max(good_hi))}"
    N["scrap_low_range"] = f"{fmt(min(scrap_lo), 1)}-{fmt(max(scrap_lo), 1)}"
    N["good_resume_low"] = fmt(60 * S[(3, 1, 1)]["done"] / RUN_MIN)
    N["qend_F_high_reproc"] = fmt(S[(6, 2, 2)]["Qend"], 0)
    N["qend_E_high_reproc"] = fmt(S[(5, 2, 2)]["Qend"], 0)
    N["done_E_high_reproc"] = fmt(S[(5, 2, 2)]["done"], 0)
    N["tsvc_F_high_reproc"] = fmt(S[(6, 2, 2)]["Tsvc"], 0)
    N["hit_low"] = fmt(100 * (col((3, 1, 1), "nBusyFail") / col((3, 1, 1), "done")).mean(), 1)

    # --- Validasi Kasus A terhadap M/M/1
    a = col((1, 1, 1), "Lq")
    t0 = (a.mean() - 2.25) / (a.std(ddof=1) / math.sqrt(len(a)))
    tc = stats.t.ppf(1 - ALPHA / 2, len(a) - 1)
    p = 2 * (1 - stats.t.cdf(abs(t0), len(a) - 1))
    N.update({"valA_mean": fmt(a.mean()), "valA_t0": fmt(t0), "valA_tcrit": fmt(tc, 3), "valA_p": fmt(p),
              "valA_reject": "ditolak" if abs(t0) > tc else "tidak ditolak", "valA_df": str(len(a) - 1)})

    # --- Jumlah replikasi
    rows = []
    for c in range(1, 7):
        for f in (1, 2):
            x = col((c, f, 1), "Lq")
            s0 = x.std(ddof=1)
            hw = stats.t.ppf(1 - ALPHA / 2, REPS - 1) * s0 / math.sqrt(REPS)
            r2 = "1" if s0 < 1e-9 else str(min_reps(s0, 0.2))
            r1 = "1" if s0 < 1e-9 else str(min_reps(s0, 0.1))
            rows.append([f"{CASES[c - 1]}-{FREQ[f]}", fmt(s0, 3), fmt(hw, 3), r2, r1])
            if (c, f) == (3, 1):
                N["R_C_low_02"] = r2
                N["hw_C_low"] = fmt(hw)
    write_csv(DATA / "t_samplesize.csv", ["Case-freq.", f"S0 ({REPS} reps)", f"Half-width (R={REPS})",
                                          "R for e=0.2", "R for e=0.1"], rows)

    # --- Warm-up
    _, wreps, _ = read_dat(RAW / "exp_warmup.dat")
    W = summarize(by_scenario(wreps), PROC / "warmup_summary.csv", PROC / "warmup_reps.csv")
    rows, diffs = [], []
    for k in sorted(W):
        b, w = S[k], W[k]
        d = w["Lq"] - b["Lq"]
        diffs.append(d)
        rows.append([f"C-{FREQ[k[1]]}", POL[k[2]], f"{fmt(b['Lq'])} ± {fmt(b['Lq_hw'])}",
                     f"{fmt(w['Lq'])} ± {fmt(w['Lq_hw'])}", f"{d:+.2f}".replace(".", ",")])
    write_csv(DATA / "t_warmup.csv", ["Case-freq.", "Policy", "Lq, no warm-up", "Lq, 5000-min warm-up", "Difference"], rows)
    sgn = lambda x: "0,00" if abs(x) < 0.005 else f"{x:+.2f}".replace(".", ",")
    N["warm_min"] = sgn(min(diffs))
    N["warm_max"] = sgn(max(diffs))

    # --- Trace (Soal 10b)
    t, q, down = read_trace(RAW / "exp_trace_C_low-QTrace.log")
    iv, rec, peak, _ = trace_analysis(t, q, down)
    dur = np.array([b - a for a, b in iv])
    plot_trace(t, q, iv, FIG / "trace_C_low.png")
    N.update({"tr_n": str(len(iv)), "tr_rep": fmt(dur.mean(), 0), "tr_maxrep": fmt(dur.max(), 0),
              "tr_peak_mean": fmt(peak.mean(), 0), "tr_peak_max": fmt(peak.max(), 0),
              "tr_rec_med": fmt(np.median(rec), 0), "tr_rec_mean": fmt(rec.mean(), 0),
              "tr_rec_p90": fmt(np.percentile(rec, 90), 0),
              "tr_corr": fmt(np.corrcoef(dur[:len(rec)], rec)[0, 1])})

    plot_lq(S, FIG / "lq_cases.png")
    (DATA / "numbers.json").write_text(json.dumps(N, indent=2, ensure_ascii=False), encoding="utf-8")
    print("analyze: tables ->", sorted(p.name for p in DATA.glob("*.csv")))


# ======================================================================================= verify
def stage_verify():
    man = json.loads(MANIFEST.read_text())
    header, reps, jsumm, sc_rows = load_main()
    S = {key_of(rows[0]): rows for rows in sc_rows.values()}
    checks = []

    def add(cid, what, criterion, ok, detail):
        checks.append({"id": cid, "check": what, "criterion": criterion, "pass": bool(ok), "detail": detail})

    # V1 keaslian: sidik jari output masih sama dengan saat run
    bad = [o["file"] for e in man["experiments"].values() for o in e["outputs"] if sha256(ROOT / o["file"]) != o["sha256"]]
    nfiles = sum(len(e["outputs"]) for e in man["experiments"].values())
    add("V1", "Keaslian data mentah", "SHA-256 setiap file output = nilai saat run", not bad,
        f"{nfiles} file dicek, {len(bad)} berubah")
    jbad = sha256(JAAMSIM) != man["jaamsim"]["sha256"]
    add("V2", "Program simulasi", "SHA-256 JaamSim2026-05.exe = nilai saat run", not jbad,
        man["jaamsim"]["sha256"][:16] + "...")
    exits = [e["exit_code"] for e in man["experiments"].values()]
    errs = [e["log_error_count"] or 0 for e in man["experiments"].values()]  # None = tidak ada file log
    add("V3", "Run JaamSim berhasil", "exit code 0 dan 0 ERROR di log untuk 4 eksperimen",
        all(x == 0 for x in exits) and all(x == 0 for x in errs), f"exit={exits}, error={errs}")

    # V4 kelengkapan
    combos = {key_of(r) for rows in sc_rows.values() for r in rows}
    ok = len(reps) == 36 * REPS and len(combos) == 36 and all(len(v) == REPS for v in sc_rows.values())
    add("V4", "Kelengkapan eksperimen", f"36 skenario × {REPS} replikasi, semua kombinasi Kasus×frekuensi×kebijakan",
        ok, f"{len(reps)} baris replikasi, {len(combos)} kombinasi")

    # V4b replikasi independen: kasus acak harus punya nilai Lq yang berbeda antar-replikasi
    random_keys = [k for k in S if k[0] in (1, 2, 3, 4)]
    distinct = min(len({round(r["Lq"], 9) for r in S[k]}) for k in random_keys)
    add("V4b", "Replikasi independen", f"Setiap skenario acak punya {REPS} nilai Lq berbeda (tidak ada replikasi kembar)",
        distinct == REPS, f"jumlah nilai berbeda terkecil = {distinct} dari {REPS}")

    # V5 ringkasan kita = ringkasan yang ditulis JaamSim sendiri. Rata-rata harus identik; setengah lebar CI
    # boleh beda <= 0,1% karena JaamSim memakai nilai t tabel yang dibulatkan.
    worst_m, ratios = 0.0, []
    for sc, rows in sc_rows.items():
        for i, c in enumerate(COLS):
            m, _, hw = ci([r[c] for r in rows])
            jm, jhw = jsumm[sc][i]
            if any(math.isnan(v) for v in (m, hw, jm, jhw)):
                continue
            worst_m = max(worst_m, abs(m - jm) / max(1.0, abs(jm)))
            if jhw > 1e-9:
                ratios.append(hw / jhw)
    rmax = max(abs(r - 1) for r in ratios)
    add("V5", "Perhitungan statistik", "Rata-rata = ringkasan bawaan JaamSim (selisih < 1e-9); setengah lebar CI beda <= 0,1% (tabel t dibulatkan)",
        worst_m < 1e-9 and rmax < 1e-3,
        f"rata-rata: selisih maks {worst_m:.0e}; CI: rasio {min(ratios):.6f}-{max(ratios):.6f}")

    # V6 kesesuaian model dengan soal (dibaca dari file konfigurasi)
    cfg = (MODELS / MAIN_CFG).read_text()
    need = {
        "Run 100.000 mnt": "RunDuration { 100000  min }",
        "36 skenario (6×2×3)": "ScenarioIndexDefinitionList { 6  2  3 }",
        f"{REPS} replikasi": f"NumberOfReplications {{ {REPS} }}",
        "Stream acak baru (RandomSeed 101-104)": "E_IAT RandomSeed { 101 }",
        "Stream acak baru (E_Svc)": "E_Svc RandomSeed { 102 }",
        "Stream acak baru (E_TTF)": "E_TTF RandomSeed { 103 }",
        "Stream acak baru (E_TTR)": "E_TTR RandomSeed { 104 }",
        "Kedatangan Exp(10), konstan di E,F": "ScenarioIndex(1) >= 5 ? 10[min] : 10[min] * [E_IAT].Value",
        "Proses Exp(7,5); B Exp(8,0); E,F konstan": "ScenarioIndex(1) >= 5 ? 7.5[min] : ([Simulation].ScenarioIndex(1) == 2 ? 8.0[min] : 7.5[min]) * [E_Svc].Value",
        "TTF 1000 / 2 mnt": "ScenarioIndex(2) == 1 ? 1000[min] : 2[min]",
        "TTR 50 / 0,1 mnt": "ScenarioIndex(2) == 1 ? 50[min] : 0.1[min]",
        "Breakdown konstan di D,E": "ScenarioIndex(1) == 4 || [Simulation].ScenarioIndex(1) == 5) ? 1 : [E_TTF].Value",
        "Tanpa breakdown di A,B": "ScenarioIndex(1) <= 2 ? 1e12[min]",
        "Resume: part ditahan lalu dilanjutkan": "Machine ImmediateThresholdList { ThrResume }",
        "Proses ulang/scrap: part dikeluarkan": "Machine ImmediateReleaseThresholdList { ThrRelease }",
        "Distribusi eksponensial": "Define ExponentialDistribution { E_IAT  E_Svc  E_TTF  E_TTR }",
    }
    flat = re.sub(r"\s+", " ", cfg)
    missing = [k for k, v in need.items() if re.sub(r"\s+", " ", v) not in flat]
    add("V6", "Parameter model sesuai soal", f"{len(need)} pengaturan kunci ditemukan di file model",
        not missing, "semua ada" if not missing else "hilang: " + ", ".join(missing))

    # V7 input yang dibangkitkan sesuai nilai harapan
    get = lambda k, c: np.array([r[c] for r in S[k]])
    iat = np.concatenate([RUN_MIN / get((c, f, p), "nGen") for c in (1, 2, 3, 4) for f in (1, 2) for p in (1, 2, 3)])
    svc = {c: get((c, 1, 1), "Tpure").mean() for c in (1, 2, 3, 4)}
    e_svc = {1: 7.5, 2: 8.0, 3: 7.5, 4: 7.5}
    dev = max(abs(iat.mean() - 10) / 10, *[abs(svc[c] - e_svc[c]) / e_svc[c] for c in svc])
    add("V7", "Input acak sesuai distribusi", "Rata-rata antar-kedatangan dan waktu proses dalam ±1% dari 10 dan 7,5/8,0",
        dev < 0.01, f"deviasi maksimum {100 * dev:.2f}%")
    ngen_EF = np.concatenate([get((c, f, p), "nGen") for c in (5, 6) for f in (1, 2) for p in (1, 2, 3)])
    add("V8", "Kedatangan konstan (E, F)", "Tepat 10.000 kedatangan per 100.000 mnt (±1)",
        np.all(np.abs(ngen_EF - 10000) <= 1), f"min {ngen_EF.min():.0f}, max {ngen_EF.max():.0f}")
    exp_n = {f: math.floor((RUN_MIN - ttf) / (ttf + ttr)) + 1 for f, (ttf, ttr) in {1: (1000, 50), 2: (2, 0.1)}.items()}
    nf_DE = {f: np.concatenate([get((c, f, p), "nFail") for c in (4, 5) for p in (1, 2, 3)]) for f in (1, 2)}
    ok = all(np.all(np.abs(nf_DE[f] - exp_n[f]) <= 1) for f in (1, 2))
    add("V9", "Breakdown konstan (D, E)", f"Jumlah kerusakan = {exp_n[1]} (rendah) dan {exp_n[2]} (tinggi), ±1",
        ok, f"rendah {nf_DE[1].min():.0f}-{nf_DE[1].max():.0f}, tinggi {nf_DE[2].min():.0f}-{nf_DE[2].max():.0f}")
    pdown_hi = np.mean([get((c, 2, p), "totDown").mean() / RUN_MIN for c in (3, 4, 5, 6) for p in (1, 2, 3)])
    pdown_lo = np.mean([get((c, 1, p), "totDown").mean() / RUN_MIN for c in (3, 4, 5, 6) for p in (1, 2, 3)])
    th = 50 / 1050
    add("V10", "Fraksi waktu rusak", "Frekuensi tinggi dalam ±0,05 poin % dari 4,76%; rendah dalam ±0,5 poin %",
        abs(pdown_hi - th) < 0.0005 and abs(pdown_lo - th) < 0.005,
        f"tinggi {100 * pdown_hi:.3f}%, rendah {100 * pdown_lo:.3f}%, teori {100 * th:.3f}%")

    # V11 konservasi part per replikasi
    gap = np.concatenate([get(k, "nGen") - get(k, "done") - get(k, "scrap") - get(k, "Qend") for k in S])
    add("V11", "Konservasi part", "Datang - selesai - scrap - sisa antrean ∈ {0, 1} (1 = sedang di mesin), semua replikasi",
        np.all((gap >= 0) & (gap <= 1)), f"{len(gap)} replikasi, selisih min {gap.min():.0f}, max {gap.max():.0f}")

    # V12 semantik kebijakan
    res = [S[k] for k in S if k[2] == 1]
    rep = [S[k] for k in S if k[2] == 2]
    scr = [S[k] for k in S if k[2] == 3]
    noB = [S[k] for k in S if k[0] <= 2]
    ok = (all(r["scrap"] == 0 and r["nDown"] == 0 for rows in res for r in rows)
          and all(r["scrap"] == 0 for rows in rep for r in rows)
          and all(r["nDown"] == 0 or (math.isnan(r["nDown"]) and r["done"] == 0) for rows in scr for r in rows)
          and all(r["nFail"] == 0 for rows in noB for r in rows)
          and get((3, 2, 2), "nDown").mean() > 0 and get((3, 2, 3), "scrap").mean() > 0)
    add("V12", "Perilaku kebijakan", "Resume: 0 scrap & 0 proses ulang; proses ulang: 0 scrap; scrap: 0 proses ulang (atau tidak ada part selesai); A,B: 0 kerusakan",
        ok, "semua sesuai" if ok else "ada yang menyimpang")

    # V13 validasi teori
    a = get((1, 1, 1), "Lq")
    t0 = (a.mean() - 2.25) / (a.std(ddof=1) / math.sqrt(len(a)))
    tc = stats.t.ppf(1 - ALPHA / 2, len(a) - 1)
    add("V13", "Validasi teori M/M/1", "Kasus A: H0 E[Lq] = 2,25 tidak ditolak (uji t, α = 0,05)",
        abs(t0) <= tc, f"rata-rata {a.mean():.3f}, t0 = {t0:.2f}, t kritis = {tc:.3f}")

    # V14 validasi kualitatif terhadap buku
    L = {c: get((c + 1, 1, 1), "Lq").mean() for c in range(6)}
    order_ok = (L[2] == max(L.values()) and L[4] == min(L.values()) and L[0] < min(L[1], L[2], L[3]) and L[5] < L[0]
                and L[4] < L[5])
    add("V14", "Kesimpulan buku (Tabel 1)", "Frekuensi rendah: C terbesar, E terkecil, A < B,C,D, E < F < A",
        order_ok, " ".join(f"{CASES[c]}={L[c]:.2f}" for c in range(6)))

    # V15 reproduksibilitas
    _, rreps, _ = read_dat(RAW / "exp_repro.dat")
    same = sum(1 for k, v in rreps.items() if reps.get(k) == v)
    add("V15", "Reproduksibilitas", "Run terpisah skenario 13-18 replikasi 1-3 identik dengan run utama",
        same == len(rreps) == 18, f"{same} dari {len(rreps)} baris identik")

    # V16 trace = run utama
    t, q, down = read_trace(RAW / "exp_trace_C_low-QTrace.log")
    lq_trace = trace_analysis(t, q, down)[3]
    lq_main = reps[(13, 1)][COLS.index("Lq")]
    add("V16", "Konsistensi trace Soal 10(b)", "Lq dari rekaman antrean = Lq replikasi 1 skenario 13 di run utama",
        abs(lq_trace - lq_main) < 1e-6 * max(1, lq_main), f"trace {lq_trace:.6f}, utama {lq_main:.6f}")

    # V17 tabel laporan berasal dari data ini
    t10 = list(csv.reader(open(DATA / "t10_lq.csv", encoding="utf-8")))[1:]
    want = [fmt(np.mean([r["Lq"] for r in S[(c, 1, 1)]])) for c in range(1, 7)]
    got = [r[2].split(" ± ")[0] for r in t10]
    add("V17", "Tabel laporan dari data mentah", "Nilai Lq di tabel laporan = rata-rata yang dihitung ulang dari .dat",
        got == want, "cocok" if got == want else f"tabel {got} vs data {want}")

    n_pass = sum(c["pass"] for c in checks)
    VERIFY_JSON.write_text(json.dumps({"passed": n_pass, "total": len(checks), "checks": checks}, indent=2,
                                      ensure_ascii=False), encoding="utf-8")
    write_csv(DATA / "t_verify.csv", ["ID", "Pemeriksaan", "Kriteria", "Hasil", "Status"],
              [[c["id"], c["check"], c["criterion"], c["detail"], "LULUS" if c["pass"] else "GAGAL"] for c in checks])

    # Keterlacakan soal -> bukti
    v = {c["id"]: c["pass"] for c in checks}
    trace_rows = [
        ["10", "Model Example 1, Kasus A-F, run 100.000 mnt", "Tabel I-II, Gbr. 2-4", ["V6", "V8", "V9"]],
        ["10(a)", "Apakah model mendukung kesimpulan buku?", "Tabel VI, Gbr. 5", ["V13", "V14"]],
        ["10(b)", "Plot antrean vs waktu; kapan rusak; waktu kembali normal", "Gbr. 6", ["V16"]],
        ["11", "TTF Exp(2), TTR Exp(0,1)", "Tabel I, file model", ["V6"]],
        ["11", "Downtime per part, durasi, waktu service, % down", "Tabel VIII", ["V10", "V12"]],
        ["11", "% down identik atau dekat; efek run lebih panjang", "Bag. V-C", ["V10"]],
        ["11", "Kesimpulan sama dengan buku? Rekomendasi", "Tabel IX, Bag. VI", ["V5"]],
        ["12", "Part diproses ulang (draw baru / mulai ulang)", "Tabel X, Bag. V-D", ["V12"]],
        ["13", "Part di-scrap; pengaruh rendah vs tinggi; rekomendasi", "Tabel X, Bag. V-D, VI", ["V11", "V12"]],
    ]
    write_csv(DATA / "t_trace.csv", ["Soal", "Yang diminta", "Bukti di laporan", "Pemeriksaan", "Status"],
              [[s, req, ev, ", ".join(ids), "LULUS" if all(v[i] for i in ids) else "GAGAL"] for s, req, ev, ids in trace_rows])

    # Data mentah dan sidik jarinya
    prov = []
    for name, e in man["experiments"].items():
        for o in e["outputs"]:
            prov.append([name, Path(o["file"]).name, fmt(o["bytes"] / 1024, 0) + " KB", o["sha256"][:16]])
    write_csv(DATA / "t_provenance.csv", ["Eksperimen", "File", "Ukuran", "SHA-256 (16 karakter awal)"], prov)

    N = json.loads((DATA / "numbers.json").read_text(encoding="utf-8"))
    N.update({"verify_pass": str(n_pass), "verify_total": str(len(checks)),
              "jaamsim_sha": man["jaamsim"]["sha256"][:16], "main_dat_sha": man["experiments"]["main"]["outputs"][0]["sha256"][:16],
              "main_runtime": fmt(man["experiments"]["main"]["duration_s"], 0), "run_date": man["created"][:10]})
    (DATA / "numbers.json").write_text(json.dumps(N, indent=2, ensure_ascii=False), encoding="utf-8")
    for c in checks:
        print(f"{c['id']:>4} {'LULUS' if c['pass'] else 'GAGAL'}  {c['check']}: {c['detail']}")
    print(f"verify: {n_pass}/{len(checks)} lulus")
    return n_pass == len(checks)


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage in ("run", "all"):
        stage_run()
    if stage in ("analyze", "all"):
        stage_analyze()
    if stage in ("verify", "all"):
        sys.exit(0 if stage_verify() else 1)
