# Laporan Akhir: Soal 10-14 (percobaan akhir)

Folder ini berdiri sendiri dari laporan progres. Semua angka di `report/main.pdf` dihasilkan dari data mentah
JaamSim di folder ini oleh satu skrip, dan setiap angka di teks laporan dibaca dari `report/data/numbers.json`.

## Isi
| Path | Isi |
|---|---|
| `models/downtime_final.cfg` | Model JaamSim (format GUI). 36 skenario × 50 replikasi × 100.000 mnt, `RandomSeed` distribusi 101-104 |
| `models/exp_*.cfg` | Eksperimen pendukung (cek warm-up, trace Soal 10b, cek reproduksibilitas); hanya menimpa pengaturan `Simulation` |
| `runs/raw/` | Output JaamSim apa adanya (`.dat`, trace `.log`) |
| `runs/run_manifest.json` | Bukti run: perintah, waktu mulai, durasi, exit code, SHA-256 file model, program JaamSim, dan setiap output |
| `runs/processed/` | Rata-rata, simpangan baku, CI per skenario dan nilai per replikasi |
| `runs/verification.json` | Hasil 18 pemeriksaan otomatis |
| `runs/invalid_globalseed/` | Percobaan pertama yang **ditolak**: `GlobalSubstreamSeed` membuat semua replikasi identik (disimpan sebagai bukti, tidak dipakai) |
| `analysis/pipeline.py` | Satu skrip: `run` (JaamSim), `analyze` (tabel, grafik, angka teks), `verify` (pemeriksaan) |
| `report/` | `main.typ`, `main.pdf`, tabel `data/*.csv`, angka `data/numbers.json`, `figures/` |

## Soal 14 (lini press)
| Path | Isi |
|---|---|
| `models/press_final_14a.cfg` | 14(a): buffer tak terbatas, 480 jam, 20 replikasi |
| `models/press_final_14b.cfg` | 14(b): 7 alokasi buffer total 15, 1000 jam + warm-up 24 jam, 20 replikasi |
| `models/press_final_14c.cfg` | Alternatif: total buffer 15-480 dan ganti die 10 mnt, 10 replikasi |
| `models/press_repro_14b.cfg` | Cek reproduksibilitas 14(b) |
| `runs/run_manifest_14.json`, `runs/verification14.json` | Bukti run dan hasil 12 pemeriksaan Soal 14 |
| `analysis/pipeline14.py` | Pipeline Soal 14 (`run`, `analyze`, `verify`, `all`); stream acak baru RandomSeed 211-234 |

```powershell
$env:PYTHONIOENCODING = 'utf-8'; .venv\Scripts\python.exe final\analysis\pipeline14.py verify
```

## Mengecek tanpa menjalankan ulang simulasi
```powershell
.venv\Scripts\python.exe final\analysis\pipeline.py verify
```
Ini menghitung ulang sidik jari data mentah, mencocokkan statistik dengan ringkasan bawaan JaamSim, membaca
parameter dari file model, dan memeriksa keterlacakan soal. Hasil: `runs/verification.json`.

## Mengulang semuanya dari nol
```powershell
.venv\Scripts\python.exe final\analysis\pipeline.py all
```
```powershell
powershell -ExecutionPolicy Bypass -File .\final\report\compile.ps1
```
Seed tetap, jadi run ulang menghasilkan data yang identik (sidik jari `.dat` sama).

## Membuka model di GUI
Buka `final\models\downtime_final.cfg` di JaamSim lalu tekan Run. Hasilnya ditulis ke
`final\models\downtime_final.dat`, dan isinya sama dengan `runs/raw/downtime_final.dat`.
