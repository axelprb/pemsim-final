"""Grafik untuk laporan: antrean vs waktu (No. 10b), dan grafik ringkasan No. 10-14.

Pemakaian: .venv\\Scripts\\python.exe analysis\\plots.py
"""
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "report" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "savefig.dpi": 300, "savefig.bbox": "tight",
})
BLUE, RED, GREY = "#2a5d9f", "#c0392b", "#888888"


def read_trace(path):
    """Kembalikan array (t_menit, queue, down) dari ExpressionLogger."""
    lines = path.read_text().splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith("this.SimTime"))
    data = np.array([[float(x) for x in l.split("\t")] for l in lines[i + 1:] if l.strip()])
    t = data[:, 0] * 60.0  # jam -> menit
    return t, data[:, 1], data[:, 2]


def down_intervals(t, down):
    iv, start = [], None
    for ti, d in zip(t, down):
        if d == 1 and start is None:
            start = ti
        elif d == 0 and start is not None:
            iv.append((start, ti))
            start = None
    return iv


def recovery_stats(t, q, iv, normal):
    """Waktu sejak repair selesai sampai antrean kembali <= level normal."""
    rec, peak = [], []
    for s, e in iv:
        k = np.searchsorted(t, e)
        if k >= len(t):
            continue
        j = k
        while j < len(t) and q[j] > normal:
            j += 1
        if j < len(t):
            rec.append(t[j] - e)
        peak.append(q[np.searchsorted(t, s):k + 1].max(initial=0))
    return np.array(rec), np.array(peak)


def plot_trace(sc, label, fname, window):
    t, q, down = read_trace(ROOT / "runs" / "trace" / f"trace_sc{sc}-QTrace.log")
    iv = down_intervals(t, down)
    fig, axes = plt.subplots(2, 1, figsize=(3.5, 3.4))
    for ax, (a, b) in zip(axes, [(0, 100000), window]):
        m = (t >= a) & (t <= b)
        ax.step(t[m], q[m], where="post", lw=0.5, color=BLUE)
        for s, e in iv:
            if e >= a and s <= b:
                ax.axvspan(max(s, a), min(e, b), color=RED, alpha=0.25, lw=0)
        ax.set_xlim(a, b)
        ax.set_ylabel("Parts in queue")
    axes[0].set_title(label, fontsize=8)
    axes[1].set_xlabel("Simulation time (min)")
    fig.tight_layout()
    fig.savefig(FIG / fname)
    plt.close(fig)
    return t, q, iv


def main():
    stats_out = {}
    # No. 10b: Kasus C low-frequency
    t, q, iv = plot_trace(13, "Case C, low-frequency failures (shaded = machine down)",
                          "trace_C_low.png", (20000, 30000))
    # level 'normal' = rata-rata antrean tanpa breakdown (Kasus A, ~2.3) dibulatkan ke 2
    rec, peak = recovery_stats(t, q, iv, normal=2)
    dur = np.array([e - s for s, e in iv])
    stats_out["low"] = {
        "n_failures": len(iv), "mean_repair": float(dur.mean()),
        "mean_peak_queue": float(peak.mean()), "max_peak_queue": float(peak.max()),
        "mean_recovery": float(rec.mean()), "median_recovery": float(np.median(rec)),
        "p90_recovery": float(np.percentile(rec, 90)),
    }
    # Hubungan durasi repair vs waktu pemulihan
    fig, ax = plt.subplots(figsize=(3.5, 2.2))
    n = min(len(rec), len(dur))
    ax.scatter(dur[:n], rec[:n], s=6, color=BLUE)
    ax.set_xlabel("Repair duration (min)")
    ax.set_ylabel("Time to recover (min)")
    ax.set_title("Case C low-frequency: recovery after each repair", fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "recovery_C_low.png")
    plt.close(fig)
    stats_out["low"]["corr_repair_recovery"] = float(np.corrcoef(dur[:n], rec[:n])[0, 1])

    # Kasus C high-frequency
    t, q, iv = plot_trace(16, "Case C, high-frequency failures (shaded = machine down)",
                          "trace_C_high.png", (20000, 20500))
    stats_out["high"] = {"n_failures": len(iv),
                         "mean_repair": float(np.mean([e - s for s, e in iv]))}

    # Grafik Lq per kasus, low vs high (policy resume) dari ringkasan No. 10/11
    rows = list(csv.DictReader(open(ROOT / "runs" / "downtime_summary.csv")))
    cases = "ABCDEF"
    fig, ax = plt.subplots(figsize=(3.5, 2.2))
    x = np.arange(6)
    for k, (freq, col, name) in enumerate([(1, BLUE, "Low-frequency"), (2, RED, "High-frequency")]):
        sel = [r for r in rows if int(float(r["policy"])) == 1 and int(float(r["freq"])) == freq]
        sel.sort(key=lambda r: float(r["case"]))
        m = [float(r["Lq"]) for r in sel]
        h = [float(r["Lq_hw"]) for r in sel]
        ax.bar(x + (k - 0.5) * 0.38, m, 0.38, yerr=h, color=col, alpha=0.85, label=name,
               error_kw={"lw": 0.6, "capsize": 1.5})
    ax.set_xticks(x, [f"Case {c}" for c in cases])
    ax.set_ylabel("Avg. parts in queue")
    ax.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(FIG / "lq_cases.png")
    plt.close(fig)

    (ROOT / "runs" / "trace_stats.json").write_text(json.dumps(stats_out, indent=2))
    print(json.dumps(stats_out, indent=2))


if __name__ == "__main__":
    main()
