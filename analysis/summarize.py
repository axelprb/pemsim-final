"""Ringkas file .dat JaamSim (RunOutputList) menjadi CSV: mean, SD, 95% CI per skenario.

Pemakaian:  .venv\\Scripts\\python.exe analysis\\summarize.py models\\file.dat runs\\out.csv [nama_kolom ...]
Nama kolom opsional menggantikan header ekspresi JaamSim (urutan sesuai RunOutputList).
"""
import csv
import re
import sys
from collections import defaultdict

import numpy as np
from scipy import stats


def num(s):
    s = s.strip()
    if not s:
        return float("nan")
    return float(re.sub(r"\[.*\]$", "", s))


def read_reps(path):
    with open(path, newline="") as f:
        rows = list(csv.reader(f, delimiter="\t"))
    header = [h for h in rows[0][2:] if h.strip()]
    reps = defaultdict(list)
    for r in rows[1:]:
        if len(r) < 3 or r[1].strip() == "":
            continue  # baris ringkasan JaamSim dilewati, dihitung ulang di sini
        vals = [num(x) for x in r[2:2 + 2 * len(header)] if x.strip() != ""]
        reps[int(r[0])].append(vals[: len(header)])
    return header, reps


def summarize(header, reps, names=None):
    names = names or header
    out = []
    for sc in sorted(reps):
        a = np.array(reps[sc], dtype=float)
        n = a.shape[0]
        mean = a.mean(axis=0)
        sd = a.std(axis=0, ddof=1) if n > 1 else np.zeros_like(mean)
        hw = stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n) if n > 1 else np.zeros_like(mean)
        row = {"scenario": sc, "n": n}
        for k, m, s, h, col in zip(names, mean, sd, hw, a.T):
            row[k] = m
            row[k + "_sd"] = s
            row[k + "_hw"] = h
            row[k + "_min"] = col.min()
            row[k + "_max"] = col.max()
        out.append(row)
    return out


def write_csv(rows, path):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})


def write_reps_csv(header, reps, names, path):
    names = names or header
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "rep"] + names)
        for sc in sorted(reps):
            for i, vals in enumerate(reps[sc], 1):
                w.writerow([sc, i] + [f"{v:.6g}" for v in vals])


if __name__ == "__main__":
    dat, out = sys.argv[1], sys.argv[2]
    names = sys.argv[3:] or None
    header, reps = read_reps(dat)
    if names and len(names) != len(header):
        sys.exit(f"jumlah nama kolom ({len(names)}) != jumlah output ({len(header)})")
    rows = summarize(header, reps, names)
    write_csv(rows, out)
    write_reps_csv(header, reps, names, out.replace(".csv", "_reps.csv"))
    print(f"{len(rows)} skenario, {rows[0]['n']} replikasi -> {out}")
