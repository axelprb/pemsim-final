import csv
rows=list(csv.DictReader(open('runs/downtime_summary.csv')))
C="ABCDEF"; P=["resume","reproc","scrap"]
print("case freq pol |   Lq +-hw (min-max)          W      Tsvc   Tpure  nDown/ent  busyFail/done  %down  done  scrap Qend")
for r in rows:
    f=lambda k: float(r[k])
    done=f('done')
    print(f"{C[int(f('case'))-1]}  {'lo' if f('freq')==1 else 'hi'}  {P[int(f('policy'))-1]:6s} | {f('Lq'):8.2f} +-{f('Lq_hw'):.2f} ({f('Lq_min'):.2f}-{f('Lq_max'):.2f}) {f('W'):8.2f} {f('Tsvc'):7.2f} {f('Tpure'):6.2f} {f('nDown'):8.3f} {f('nBusyFail')/max(done,1):10.3f} {100*f('totDown')/100000:6.2f} {done:7.0f} {f('scrap'):6.0f} {f('Qend'):7.0f}")
