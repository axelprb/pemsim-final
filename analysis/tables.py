"""Menyusun tabel ringkas (CSV) untuk laporan Typst dari ringkasan hasil simulasi.

Pemakaian: .venv\\Scripts\\python.exe analysis\\tables.py
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
OUT = ROOT / "report" / "data"
FIG = ROOT / "report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
RUN_MIN = 100000.0
CASES = "ABCDEF"
BOOK = {"A": 2.31, "B": 3.26, "C": 4.11, "D": 3.24, "E": 0.52, "F": 1.13}


def load(name):
    return list(csv.DictReader(open(RUNS / name)))


def write(name, header, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def fmt(x, d=2):
    return f"{x:.{d}f}"


def downtime_tables():
    rows = load("downtime_summary.csv")
    idx = {(int(float(r["case"])), int(float(r["freq"])), int(float(r["policy"]))): r for r in rows}
    g = lambda r, k: float(r[k])

    # Tabel No.10: Lq per kasus, low-frequency resume vs buku, dan high-frequency
    t = []
    for c in range(1, 7):
        lo, hi = idx[(c, 1, 1)], idx[(c, 2, 1)]
        t.append([CASES[c - 1], fmt(BOOK[CASES[c - 1]]),
                  f"{fmt(g(lo, 'Lq'))} ± {fmt(g(lo, 'Lq_hw'))}", f"{fmt(g(lo, 'Lq_min'))}-{fmt(g(lo, 'Lq_max'))}",
                  f"{fmt(g(hi, 'Lq'))} ± {fmt(g(hi, 'Lq_hw'))}"])
    write("t10_lq.csv", ["Case", "Book", "Low freq.", "Range (10 reps)", "High freq."], t)

    # Tabel No.11: metrik per entitas, low vs high, kebijakan resume, semua kasus A-F
    t = []
    for c in range(1, 7):
        for f, name in ((1, "Low"), (2, "High")):
            r = idx[(c, f, 1)]
            done, nbf, nf = g(r, "done"), g(r, "nBusyFail"), g(r, "nFail")
            avg_dt = fmt(g(r, "totDown") / nf, 2) if nf > 0 else "-"
            t.append([f"{CASES[c - 1]}-{name}", fmt(nbf / done, 3), avg_dt,
                      fmt(g(r, "Tsvc") - g(r, "Tpure"), 2), fmt(g(r, "Tsvc"), 2),
                      fmt(100 * g(r, "totDown") / RUN_MIN, 2), fmt(g(r, "W"), 1), fmt(g(r, "Lq"), 2)])
    write("t11_freq.csv", ["Case-freq.", "Downtimes / part", "Avg. downtime (min)", "Delay / part (min)",
                           "Service compl. (min)", "% down", "W (min)", "Lq"], t)

    # Tabel No.12-13: kebijakan resume / reprocess / scrap
    pol = {1: "Resume", 2: "Reprocess", 3: "Scrap"}
    t = []
    for c in range(1, 7):
        for f, name in ((1, "Low"), (2, "High")):
            for p in (1, 2, 3):
                r = idx[(c, f, p)]
                done, scrap, qend = g(r, "done"), g(r, "scrap"), g(r, "Qend")
                arrived = done + scrap + qend
                unstable = qend > 100
                w = "∞ (unstable)" if unstable else ("-" if done == 0 else fmt(g(r, "W"), 1))
                lq = f"{fmt(g(r, 'Lq'), 0)} (growing)" if unstable else fmt(g(r, "Lq"), 2)
                ts = "-" if done == 0 else fmt(g(r, "Tsvc"), 2)
                t.append([f"{CASES[c - 1]}-{name}", pol[p], lq, w, ts,
                          fmt(60 * done / RUN_MIN, 2), fmt(100 * scrap / max(arrived, 1), 1)])
    write("t12_policy.csv", ["Case-freq.", "Policy", "Lq", "W (min)", "Service compl. (min)",
                             "Good parts / h", "% scrapped"], t)


def press_util(r, T):
    g = lambda k: float(r[k])
    out = []
    for p, name in (("shear", "Shear"), ("punch", "Punch"), ("form", "Form"), ("bend", "Bend")):
        w, i, s, d, c = (g(f"{p}_{k}") for k in ("work", "idle", "stop", "down", "die"))
        blk = max(0.0, s - d - c)
        out.append([name, fmt(100 * w / T, 1), fmt(100 * d / T, 1), fmt(100 * c / T, 1),
                    fmt(100 * blk / T, 1), fmt(100 * i / T, 1), fmt(g(f"{p}_nf"), 0)])
    return out


def press_tables():
    a = load("press14a_summary.csv")[0]
    g = lambda k: float(a[k])
    write("t14a_util.csv", ["Press", "Busy %", "Down %", "Die %", "Blocked %", "Idle %", "Failures"],
          press_util(a, 480.0))
    write("t14a_buf.csv", ["Buffer", "Avg. content", "Range of avg. (10 reps)", "Max. content"],
          [[n, fmt(g(k), 1), f"{fmt(g(k + '_min'), 0)}-{fmt(g(k + '_max'), 0)}", fmt(g(k + "max"), 0)]
           for n, k in (("Shear→Punch", "b1"), ("Punch→Form", "b2"), ("Form→Bend", "b3"))])
    write("t14a_prod.csv", ["Production/h", "±95% hw", "Scrapped sheets"],
          [[fmt(g("prod") / 480, 1), fmt(g("prod_hw") / 480, 1), fmt(g("scrap"), 0)]])

    paired = {int(r["scenario"]): r for r in load("press14b_paired.csv")}
    t = []
    best = None
    for r in load("press14b_summary.csv"):
        gg = lambda k: float(r[k])
        s = int(r["scenario"])
        p = paired[s]
        t.append([f"({gg('cap1'):.0f}, {gg('cap2'):.0f}, {gg('cap3'):.0f})",
                  f"{fmt(gg('prod') / 1000)} ± {fmt(gg('prod_hw') / 1000)}",
                  "baseline" if s == 4 else f"{float(p['diff']):+.2f} ± {float(p['hw']):.2f}",
                  fmt(gg("b1")), fmt(gg("b2")), fmt(gg("b3"))])
        if s == 1:  # (1,5,9): satu-satunya yang lebih baik secara signifikan dari (2,5,8)
            best = r
    write("t14b_alloc.csv", ["(B1, B2, B3)", "Production/h", "Diff. vs (2,5,8)", "Avg B1", "Avg B2", "Avg B3"], t)
    write("t14b_util.csv", ["Press", "Busy %", "Down %", "Die %", "Blocked %", "Idle %", "Failures"],
          press_util(best, 1000.0))

    p = RUNS / "press14c_summary.csv"
    if p.exists():
        rows = load("press14c_summary.csv")
        t = []
        for r in rows:
            gg = lambda k: float(r[k])
            tot = gg("cap1") + gg("cap2") + gg("cap3")
            die = "10 (SMED)" if int(float(r["idx"])) >= 7 else "25"
            bend_idle = 100 * gg("bend_idle") / 1000
            t.append([fmt(tot, 0), f"({gg('cap1'):.0f}, {gg('cap2'):.0f}, {gg('cap3'):.0f})", die,
                      f"{fmt(gg('prod') / 1000, 1)} ± {fmt(gg('prod_hw') / 1000, 1)}", fmt(bend_idle, 1)])
        write("t14c_alt.csv", ["Total buffer", "(B1, B2, B3)", "Die change (min)", "Production/h", "Bend idle %"], t)

        fig, ax = plt.subplots(figsize=(3.5, 2.2))
        base = [r for r in rows if int(float(r["idx"])) <= 6]
        smed = [r for r in rows if int(float(r["idx"])) >= 7]
        for sel, col, lab in ((base, "#2a5d9f", "Die change 25 min"), (smed, "#c0392b", "Die change 10 min (SMED)")):
            x = [float(r["cap1"]) + float(r["cap2"]) + float(r["cap3"]) for r in sel]
            y = [float(r["prod"]) / 1000 for r in sel]
            e = [float(r["prod_hw"]) / 1000 for r in sel]
            ax.errorbar(x, y, yerr=e, marker="o", ms=3, lw=1, color=col, label=lab, capsize=2)
        ax.axhline(float(a["prod"]) / 480, ls="--", lw=0.8, color="#888888")
        ax.text(16, float(a["prod"]) / 480 + 1.5, "unlimited buffers (14a)", fontsize=6, color="#555555")
        ax.set_xscale("log")
        ax.minorticks_off()
        ax.set_xticks([15, 30, 60, 120, 240, 480], ["15", "30", "60", "120", "240", "480"])
        ax.set_xlabel("Total buffer space (sheets, ratio 2:5:8)")
        ax.set_ylabel("Production (sheets/h)")
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, fontsize=6, loc="lower right")
        fig.tight_layout()
        fig.savefig(FIG / "press_buffer_curve.png", dpi=300)
        plt.close(fig)


def placeholders():
    """Gambar sementara untuk screenshot JaamSim (ditimpa oleh screenshot asli)."""
    for name, title in (("jaamsim_downtime.png", "Screenshot JaamSim: model No. 10-13"),
                        ("jaamsim_press.png", "Screenshot JaamSim: model No. 14")):
        path = FIG / name
        if path.exists():
            continue
        fig, ax = plt.subplots(figsize=(3.5, 1.6))
        ax.axis("off")
        ax.text(0.5, 0.5, f"{title}\n(ganti file report/figures/{name})", ha="center", va="center", fontsize=8)
        fig.savefig(path, dpi=200)
        plt.close(fig)


if __name__ == "__main__":
    downtime_tables()
    press_tables()
    placeholders()
    print("tables ->", sorted(p.name for p in OUT.iterdir()))
