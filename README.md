# Tugas Bab 13 Banks — Soal 10–14 (JaamSim + Typst)

## Isi folder
| Folder / file | Isi |
|---|---|
| `models/downtime_ex10-13.cfg` | Model mesin tunggal dengan breakdown (Soal 10–13). 36 skenario = Kasus A–F × frekuensi (low/high) × kebijakan (resume/reprocess/scrap), 10 replikasi × 100.000 mnt |
| `models/press_base.cfg` | Model dasar lini press Shear–Punch–Form–Bend (Soal 14), tanpa pengaturan eksperimen |
| `models/press_ex14a.cfg` | Soal 14(a): buffer tak terbatas, 480 jam, 10 replikasi |
| `models/press_ex14b.cfg` | Soal 14(b): 7 alokasi buffer total 15, 1000 jam + warm-up 24 jam, 10 replikasi |
| `models/press_ex14c.cfg` | Alternatif kebijakan: total buffer 15–480 dan ganti die 10 mnt (SMED) |
| `runs/` | Output JaamSim (`.dat`), ringkasan CSV, trace antrean |
| `analysis/` | Skrip Python: `summarize.py` (mean, SD, CI 95%), `plots.py`, `tables.py`, `make_traces.sh` |
| `report/main.typ` | Laporan format IEEE (Typst); hasil: `report/main.pdf` |


Semua file `.cfg` di `models/` disimpan lewat JaamSim (File → Save As), jadi formatnya sama dengan model yang dibuat langsung di GUI. File `press_ex14a/b/c.cfg` masing-masing berisi model lengkap (tidak lagi meng-include `press_base.cfg`). Versi tulisan tangan sebelumnya ada di `runs/debug/`.

## Menjalankan ulang
JaamSim dijalankan dalam mode batch (tanpa GUI):
```powershell
powershell -ExecutionPolicy Bypass -File .\run_jaamsim.ps1 models\downtime_ex10-13.cfg
```
Ringkas hasil (contoh untuk Soal 10–13):
```powershell
.venv\Scripts\python.exe analysis\summarize.py runs\downtime_ex10-13.dat runs\downtime_summary.csv case freq policy Lq Qmax Qend done scrap W Tsvc Tpure nDown nFail nBusyFail totDown util Wq PWait nGen
```
Lalu buat grafik dan tabel, kemudian compile laporan:
```powershell
.venv\Scripts\python.exe analysis\plots.py
```
```powershell
.venv\Scripts\python.exe analysis\tables.py
```
```powershell
powershell -ExecutionPolicy Bypass -File .\report\compile.ps1
```

Analisis tambahan (Banks Ch10-Ch12, Lecture 4): cek warm-up Kasus C ada di `runs/warmup/warmup_caseC.cfg`,
lalu jalankan:
```powershell
.venv\Scripts\python.exe analysis\stats_ch10_12.py
```
Teks bahan referensi dosen diekstrak dengan `analysis\extract_refs.py` ke `runs\refs_text\`.

## Screenshot JaamSim untuk laporan
Buka model di GUI JaamSim (`JaamSim2026-05.exe models\downtime_ex10-13.cfg`, lalu `models\press_ex14a.cfg`),
ambil screenshot, dan simpan dengan nama yang sama untuk menimpa placeholder:
- `report/figures/jaamsim_downtime.png`
- `report/figures/jaamsim_press.png`

Setelah itu compile ulang laporan.
