"""Pipeline laporan akhir Soal 14 (Banks Bab 13): lini press Shear-Punch-Form-Bend.

Memakai fungsi bersama dari pipeline.py. Tahap:
    .venv\\Scripts\\python.exe final\\analysis\\pipeline14.py run       # jalankan eksperimen JaamSim (14a, 14b, 14c, cek ulang)
    .venv\\Scripts\\python.exe final\\analysis\\pipeline14.py analyze   # tabel, grafik, angka teks (report/data/*14*, numbers14.json)
    .venv\\Scripts\\python.exe final\\analysis\\pipeline14.py verify    # pemeriksaan (runs/verification14.json)
    .venv\\Scripts\\python.exe final\\analysis\\pipeline14.py all
"""
import datetime as dt
import json
import math
import platform
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pipeline as P  # noqa: E402

plt = P.plt
MANIFEST = P.FINAL / "runs" / "run_manifest_14.json"
VERIFY_JSON = P.FINAL / "runs" / "verification14.json"
PRESSES = ["shear", "punch", "form", "bend"]
PNAME = {"shear": "Shear", "punch": "Punch", "form": "Form", "bend": "Bend"}
PCOLS = ["idx", "cap1", "cap2", "cap3", "prod", "scrap", "b1", "b2", "b3", "b1max", "b2max", "b3max"]
for _p in PRESSES:
    PCOLS += [f"{_p}_work", f"{_p}_idle", f"{_p}_stop", f"{_p}_down", f"{_p}_die"]
PCOLS += [f"{p}_nf" for p in PRESSES]

# Parameter soal (Banks Bab 13, Exercise 14)
PARAM = {  # rate /mnt, TTF mean, TTR mean, sheets per die change
    "shear": (4.5, 100, 8, 500), "punch": (5.5, 90, 10, 400),
    "form": (3.8, 180, 9, 750), "bend": (3.2, 240, 20, 600),
}
DIE_MIN = 25.0
EXP = {"a": ("press_final_14a.cfg", 480.0, 20, 1), "b": ("press_final_14b.cfg", 1000.0, 20, 7),
       "c": ("press_final_14c.cfg", 1000.0, 10, 9)}
REPRO_CFG = ("press_repro_14b.cfg",
             "# Cek reproduksibilitas Soal 14(b): skenario 1-2, replikasi 1-2 dijalankan ulang terpisah.\n"
             "Include 'press_final_14b.cfg'\n"
             "Simulation StartingScenarioNumber { 1 }\nSimulation EndingScenarioNumber { 2 }\n"
             "Simulation NumberOfReplications { 2 }\n")
ALLOC_B = [(1, 5, 9), (1, 6, 8), (2, 4, 9), (2, 5, 8), (2, 6, 7), (3, 4, 8), (3, 5, 7)]
BASE_B = 3  # indeks (2,5,8) di ALLOC_B, usulan awal dari 14(a)


def cap_analytic(p, die=DIE_MIN):
    r, ttf, ttr, n = PARAM[p]
    a = ttf / (ttf + ttr)
    f = (n / r) / (n / r + die)
    return a, f, r * a * f * 60.0


def load(name):
    header, reps, summ = P.read_dat(P.RAW / name.replace(".cfg", ".dat"))
    rows = {}
    for (sc, rp), v in sorted(reps.items()):
        rows.setdefault(sc, []).append(dict(zip(PCOLS, v)))
    return reps, summ, rows


def arr(rows, c):
    return np.array([r[c] for r in rows])


# ======================================================================================= run
def stage_run():
    (P.MODELS / REPRO_CFG[0]).write_text(REPRO_CFG[1], encoding="utf-8", newline="\n")
    man = {"created": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "host": platform.node(),
           "jaamsim": {"path": str(P.JAAMSIM), "bytes": P.JAAMSIM.stat().st_size, "sha256": P.sha256(P.JAAMSIM)},
           "experiments": {}}
    man["experiments"]["14a"] = P.run_cfg(P.MODELS / EXP["a"][0])
    # 14b, 14c, dan cek ulang dijalankan paralel (proses JaamSim terpisah, file output berbeda)
    jobs = {"14b": EXP["b"][0], "14c": EXP["c"][0], "repro": REPRO_CFG[0]}
    with ThreadPoolExecutor(max_workers=3) as ex:
        fut = {k: ex.submit(P.run_cfg, P.MODELS / v) for k, v in jobs.items()}
        for k, f in fut.items():
            man["experiments"][k] = f.result()
    MANIFEST.write_text(json.dumps(man, indent=2), encoding="utf-8")
    print("manifest ->", P.rel(MANIFEST))


# ======================================================================================= analyze
def util_rows(row_list, T):
    out = []
    for p in PRESSES:
        w, i, s, d, c = (arr(row_list, f"{p}_{k}").mean() for k in ("work", "idle", "stop", "down", "die"))
        blk = max(0.0, s - d - c)
        out.append([PNAME[p], P.fmt(100 * w / T, 1), P.fmt(100 * d / T, 1), P.fmt(100 * c / T, 1),
                    P.fmt(100 * blk / T, 1), P.fmt(100 * i / T, 1), P.fmt(arr(row_list, f"{p}_nf").mean(), 0)])
    return out


def stage_analyze():
    N = {}
    # --- Kapasitas analitik (analisis input)
    rows = []
    for p in PRESSES:
        r, ttf, ttr, n = PARAM[p]
        a, f, c = cap_analytic(p)
        rows.append([PNAME[p], P.fmt(r, 1), f"Exp({ttf})", f"U({ttr - 5}, {ttr + 5})", str(n),
                     P.fmt(a, 3), P.fmt(f, 3), P.fmt(c, 0)])
    P.write_csv(P.DATA / "t14_cap.csv", ["Press", "r (/mnt)", "TTF (mnt)", "TTR (mnt)", "N die", "A", "F die", "c (/jam)"], rows)
    cap = {p: cap_analytic(p)[2] for p in PRESSES}
    N["cap_bend"] = P.fmt(cap["bend"], 0)
    N["cap_form"] = P.fmt(cap["form"], 0)
    N["cap_bend_smed"] = P.fmt(cap_analytic("bend", 10)[2], 0)

    # --- 14(a)
    _, _, ra = load(EXP["a"][0])
    A = ra[1]
    T = EXP["a"][1]
    m, s, hw = P.ci(arr(A, "prod") / T)
    N.update({"a_reps": str(len(A)), "a_prod": P.fmt(m, 1), "a_prod_hw": P.fmt(hw, 1),
              "a_scrap": P.fmt(arr(A, "scrap").mean(), 0)})
    P.write_csv(P.DATA / "t14a_util.csv", ["Press", "Busy %", "Down %", "Die %", "Blocked %", "Idle %", "Failures"],
                util_rows(A, T))
    rows = []
    for name, k in (("Shear→Punch", "b1"), ("Punch→Form", "b2"), ("Form→Bend", "b3")):
        mm, _, hh = P.ci(arr(A, k))
        rows.append([name, f"{P.fmt(mm, 0)} ± {P.fmt(hh, 0)}", P.fmt(arr(A, k + "max").mean(), 0)])
        N[f"a_{k}"] = P.fmt(mm, 0)
        N[f"a_{k}max"] = P.fmt(arr(A, k + "max").mean(), 0)
    P.write_csv(P.DATA / "t14a_buf.csv", ["Buffer", "Avg. content", "Avg. max. content"], rows)
    for p in PRESSES:
        N[f"a_idle_{p}"] = P.fmt(100 * arr(A, f"{p}_idle").mean() / T, 1)
        N[f"a_busy_{p}"] = P.fmt(100 * arr(A, f"{p}_work").mean() / T, 1)

    # --- 14(b)
    _, _, rb = load(EXP["b"][0])
    T = EXP["b"][1]
    K = len(ALLOC_B) - 1
    tq = stats.t.ppf(1 - P.ALPHA / (2 * K), EXP["b"][2] - 1)
    base = arr(rb[BASE_B + 1], "prod") / T
    rows, means = [], {}
    for sc in range(1, len(ALLOC_B) + 1):
        R = rb[sc]
        alloc = (int(R[0]["cap1"]), int(R[0]["cap2"]), int(R[0]["cap3"]))
        prod = arr(R, "prod") / T
        mm, _, hh = P.ci(prod)
        means[sc] = (mm, alloc)
        if sc == BASE_B + 1:
            diff = "baseline"
        else:
            d = prod - base
            dh = tq * d.std(ddof=1) / math.sqrt(len(d))
            sig = abs(d.mean()) > dh
            diff = f"{d.mean():+.2f} ± {dh:.2f}".replace(".", ",") + (" *" if sig else "")
        rows.append([f"({alloc[0]}, {alloc[1]}, {alloc[2]})", f"{P.fmt(mm)} ± {P.fmt(hh)}", diff,
                     P.fmt(arr(R, "b1").mean()), P.fmt(arr(R, "b2").mean()), P.fmt(arr(R, "b3").mean())])
    P.write_csv(P.DATA / "t14b_alloc.csv", ["(B1, B2, B3)", "Production/h", "Diff. vs (2,5,8)", "Avg B1", "Avg B2", "Avg B3"], rows)
    best = max(means, key=lambda k: means[k][0])
    worst = min(means, key=lambda k: means[k][0])
    P.write_csv(P.DATA / "t14b_util.csv", ["Press", "Busy %", "Down %", "Die %", "Blocked %", "Idle %", "Failures"],
                util_rows(rb[best], T))
    # selisih utilisasi antar-alokasi (untuk menyatakan bahwa tabel satu alokasi mewakili semuanya)
    spread = 0.0
    for p in PRESSES:
        for k in ("work", "idle", "stop", "down", "die"):
            v = [100 * arr(rb[sc], f"{p}_{k}").mean() / T for sc in rb]
            spread = max(spread, max(v) - min(v))
    sig_best = None
    if best != BASE_B + 1:
        d = arr(rb[best], "prod") / T - base
        sig_best = abs(d.mean()) > tq * d.std(ddof=1) / math.sqrt(len(d))
    N.update({"b_reps": str(EXP["b"][2]), "b_best": "({}, {}, {})".format(*means[best][1]),
              "b_best_prod": P.fmt(means[best][0]), "b_worst_prod": P.fmt(means[worst][0]),
              "b_range": P.fmt(means[best][0] - means[worst][0]),
              "b_range_pct": P.fmt(100 * (means[best][0] - means[worst][0]) / means[worst][0], 1),
              "b_best_sig": "signifikan" if sig_best else "tidak signifikan",
              "b_util_spread": P.fmt(spread, 1), "b_bonf_t": P.fmt(tq)})
    U = rb[best]
    N["b_idle_bend"] = P.fmt(100 * arr(U, "bend_idle").mean() / T, 0)
    N["b_blk_shear"] = P.fmt(100 * (arr(U, "shear_stop") - arr(U, "shear_down") - arr(U, "shear_die")).mean() / T, 0)
    N["b_drop_pct"] = P.fmt(100 * (1 - means[best][0] / (arr(A, "prod").mean() / EXP["a"][1])), 0)
    N["bend_die_sheets"] = P.fmt(PARAM["bend"][0] * DIE_MIN, 0)

    # --- 14(c)
    _, _, rc = load(EXP["c"][0])
    T = EXP["c"][1]
    rows, curve = [], []
    for sc in sorted(rc):
        R = rc[sc]
        tot = int(R[0]["cap1"] + R[0]["cap2"] + R[0]["cap3"])
        smed = sc >= 7
        mm, _, hh = P.ci(arr(R, "prod") / T)
        idle = 100 * arr(R, "bend_idle").mean() / T
        rows.append([str(tot), "({:.0f}, {:.0f}, {:.0f})".format(R[0]["cap1"], R[0]["cap2"], R[0]["cap3"]),
                     "10 (SMED)" if smed else "25", f"{P.fmt(mm, 1)} ± {P.fmt(hh, 1)}", P.fmt(idle, 1)])
        curve.append((tot, smed, mm, hh))
        N[f"c_{tot}_{'smed' if smed else 'base'}"] = P.fmt(mm, 1)
    P.write_csv(P.DATA / "t14c_alt.csv", ["Total buffer", "(B1, B2, B3)", "Die change (min)", "Production/h", "Bend idle %"], rows)
    N["c_reps"] = str(EXP["c"][2])
    gain = 100 * (curve[6][2] / curve[0][2] - 1)
    N["c_smed_gain"] = P.fmt(gain, 0)

    fig, ax = plt.subplots(figsize=(3.5, 2.2))
    for flag, col, lab in ((False, "#2a5d9f", "Die change 25 min"), (True, "#c0392b", "Die change 10 min (SMED)")):
        pts = [c for c in curve if c[1] == flag]
        ax.errorbar([c[0] for c in pts], [c[2] for c in pts], yerr=[c[3] for c in pts], marker="o", ms=3, lw=1,
                    color=col, label=lab, capsize=2)
    unl = arr(A, "prod").mean() / EXP["a"][1]
    ax.axhline(unl, ls="--", lw=0.8, color="#888888")
    ax.text(16, unl + 1.5, "unlimited buffers (14a)", fontsize=6, color="#555555")
    ax.set_xscale("log")
    ax.minorticks_off()
    ax.set_xticks([15, 30, 60, 120, 240, 480], ["15", "30", "60", "120", "240", "480"])
    ax.set_xlabel("Total buffer space (sheets, ratio 2:5:8)")
    ax.set_ylabel("Production (sheets/h)")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=6, loc="lower right")
    fig.tight_layout()
    fig.savefig(P.FIG / "press_buffer_curve.png", dpi=300)
    plt.close(fig)

    (P.DATA / "numbers14.json").write_text(json.dumps(N, indent=2, ensure_ascii=False), encoding="utf-8")
    print("analyze14: done")


# ======================================================================================= verify
def stage_verify():
    man = json.loads(MANIFEST.read_text())
    checks = []

    def add(cid, what, ok, detail):
        checks.append({"id": cid, "check": what, "pass": bool(ok), "detail": detail})

    bad = [o["file"] for e in man["experiments"].values() for o in e["outputs"] if P.sha256(P.ROOT / o["file"]) != o["sha256"]]
    add("P1", "Sidik jari data mentah tidak berubah", not bad, f"{sum(len(e['outputs']) for e in man['experiments'].values())} file, {len(bad)} berubah")
    add("P2", "Run berhasil", all(e["exit_code"] == 0 and not e["log_error_count"] for e in man["experiments"].values()),
        str({k: (e["exit_code"], e["log_error_count"]) for k, e in man["experiments"].items()}))
    data = {k: load(v[0]) for k, v in EXP.items()}
    ok = all(len(data[k][2]) == v[3] and all(len(r) == v[2] for r in data[k][2].values()) for k, v in EXP.items())
    add("P3", "Kelengkapan (14a 1×20, 14b 7×20, 14c 9×10)", ok,
        {k: [len(r) for r in data[k][2].values()] for k in EXP}.__str__())
    # Bandingkan seluruh baris output: produksi saja adalah bilangan bulat dan bisa seri secara kebetulan.
    rowkey = lambda r: tuple(round(r[c], 9) for c in PCOLS)
    short = [(k, sc) for k in EXP for sc, rows in data[k][2].items() if len({rowkey(r) for r in rows}) < EXP[k][2]]
    add("P4", "Replikasi independen (tidak ada dua replikasi dengan seluruh output identik)", not short,
        "semua replikasi berbeda" if not short else f"kembar di {short[:3]}")
    worst = 0.0
    for k in EXP:
        _, summ, rows = data[k]
        for sc, R in rows.items():
            for i, c in enumerate(PCOLS):
                m, _, _ = P.ci([r[c] for r in R])
                jm = summ[sc][i][0]
                if not (math.isnan(m) or math.isnan(jm)):
                    worst = max(worst, abs(m - jm) / max(1.0, abs(jm)))
    add("P5", "Rata-rata skrip = ringkasan bawaan JaamSim", worst < 1e-9, f"selisih maks {worst:.0e}")
    need = ["{ svc  0.222222222[min] } { cnt  0 } { dieN  500 }", "{ svc  0.181818182[min] } { cnt  0 } { dieN  400 }",
            "{ svc  0.263157895[min] } { cnt  0 } { dieN  750 }", "{ svc  0.3125[min] } { cnt  0 } { dieN  600 }",
            "TTF1 Mean { 100  min }", "TTF2 Mean { 90  min }", "TTF3 Mean { 180  min }", "TTF4 Mean { 240  min }",
            "TTR1 MinValue { 3  min }", "TTR1 MaxValue { 13  min }", "TTR2 MinValue { 5  min }", "TTR2 MaxValue { 15  min }",
            "TTR3 MinValue { 4  min }", "TTR3 MaxValue { 14  min }", "TTR4 MinValue { 15  min }", "TTR4 MaxValue { 25  min }",
            "[U1].Value < 0.2 ? 2 : 3", "Shear ReleaseThresholdList { Space1 }", "Shear ImmediateReleaseThresholdList { Up1 }"]
    miss = []
    for k, (f, T, reps, nsc) in EXP.items():
        txt = (P.MODELS / f).read_text()
        extra = [f"RunDuration {{ {int(T)}  h }}", f"NumberOfReplications {{ {reps} }}"]
        extra += ["DieChg1 ServiceTime { 25  min }"] if k != "c" else ["? 10[min] : 25[min]"]
        extra += ["Cap1 Expression { 1e9 }"] if k == "a" else ["InitializationDuration { 24  h }"]
        if k == "b":
            extra += ["{1, 1, 2, 2, 2, 3, 3}", "{5, 6, 4, 5, 6, 4, 5}", "{9, 8, 9, 8, 7, 8, 7}"]
        miss += [f"{f}: {s}" for s in need + extra if s not in txt]
    add("P6", "Parameter model sesuai soal (rate, TTF, TTR, N die, 25 mnt, 20% scrap, blocking, durasi run)", not miss,
        "semua ada" if not miss else "; ".join(miss[:3]))
    sums = []
    for k, (f, T, _, _) in EXP.items():
        for R in data[k][2].values():
            for r in R:
                for p in PRESSES:
                    sums.append(abs(r[f"{p}_work"] + r[f"{p}_idle"] + r[f"{p}_stop"] - T) / T)
    add("P7", "Status press lengkap (sibuk + idle + berhenti = durasi run)", max(sums) < 1e-6, f"selisih maks {max(sums):.1e}")
    A = data["a"][2][1]
    prod_a = arr(A, "prod").mean() / EXP["a"][1]
    capb = cap_analytic("bend")[2]
    add("P8", "Throughput 14(a) ≈ kapasitas analitik Bend (±2%)", abs(prod_a - capb) / capb < 0.02,
        f"simulasi {prod_a:.1f}/jam, analitik {capb:.1f}/jam")
    die_err = []
    for r in A:
        for p in PRESSES:
            n = PARAM[p][3]
            done_p = (r[f"{p}_work"] * 60 * PARAM[p][0])  # lembar yang diproses kira-kira
            die_err.append(abs(r[f"{p}_die"] * 60 / DIE_MIN - done_p / n) / max(1, done_p / n))
    add("P9", "Ganti die sesuai jumlah lembar (±3%)", max(die_err) < 0.03, f"deviasi maks {100 * max(die_err):.2f}%")
    over = []
    for R in data["b"][2].values():
        for r in R:
            for i, c in enumerate(("b1max", "b2max", "b3max")):
                over.append(r[c] - r[f"cap{i + 1}"])
    add("P10", "Kapasitas buffer 14(b) dipatuhi (isi maks ≤ kapasitas + 1 lembar tunggu proses ulang)", max(over) <= 1,
        f"isi maks - kapasitas: maks {max(over):.0f}")
    reps_b = data["b"][0]
    rr = P.read_dat(P.RAW / REPRO_CFG[0].replace(".cfg", ".dat"))[1]
    same = sum(1 for k, v in rr.items() if reps_b.get(k) == v)
    add("P11", "Reproduksibilitas 14(b) (skenario 1-2, replikasi 1-2)", same == len(rr) == 4, f"{same}/{len(rr)} identik")
    bend_idle_unl = arr(A, "bend_idle").mean() / EXP["a"][1]
    add("P12", "Bottleneck = Bend (14a: Bend hampir tak pernah idle, buffer depan Bend terbesar)",
        bend_idle_unl < 0.01 and arr(A, "b3").mean() > max(arr(A, "b1").mean(), arr(A, "b2").mean()),
        f"Bend idle {100 * bend_idle_unl:.2f}%, B3 {arr(A, 'b3').mean():.0f} vs B2 {arr(A, 'b2').mean():.0f}, B1 {arr(A, 'b1').mean():.0f}")
    n_pass = sum(c["pass"] for c in checks)
    VERIFY_JSON.write_text(json.dumps({"passed": n_pass, "total": len(checks), "checks": checks}, indent=2, ensure_ascii=False),
                           encoding="utf-8")
    for c in checks:
        print(f"{c['id']:>4} {'LULUS' if c['pass'] else 'GAGAL'}  {c['check']}: {c['detail']}")
    print(f"verify14: {n_pass}/{len(checks)} lulus")
    return n_pass == len(checks)


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    if stage in ("run", "all"):
        stage_run()
    if stage in ("analyze", "all"):
        stage_analyze()
    if stage in ("verify", "all"):
        sys.exit(0 if stage_verify() else 1)
