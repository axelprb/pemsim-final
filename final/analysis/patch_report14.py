"""Sisipkan bagian Soal 14 ke final/report/main.typ (dijalankan sekali)."""
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "report" / "main.typ"
s = p.read_text(encoding="utf-8")


def rep(old, new):
    global s
    assert s.count(old) == 1, old[:70]
    s = s.replace(old, new)


# ---------- data dan abstrak
rep('#let N = json("data/numbers.json")',
    '#let N = json("data/numbers.json")\n#let M = json("data/numbers14.json")')
rep('''konstan membuat sistem tidak stabil, dan scrap membuang #N.scrap_high_range\\% part.''',
    '''konstan membuat sistem tidak stabil, dan scrap membuang #N.scrap_high_range\\% part. Soal 14 memodelkan
    lini empat press dengan kerusakan, ganti die, dan blocking: Bend adalah bottleneck, pembagian 15 slot buffer
    hanya mengubah produksi #M.b_range lembar/jam, sedangkan menambah buffer dan mempercepat ganti die menaikkan
    produksi jauh lebih besar.''')

# ---------- proses bisnis
rep('''= Proses Bisnis
Sebuah mesin''', '''= Proses Bisnis
== Soal 10-13
Sebuah mesin''')
rep('''  caption: [Proses bisnis mesin tunggal dengan breakdown.],
) <fig-bp>''', '''  caption: [Proses bisnis mesin tunggal dengan breakdown.],
) <fig-bp>

== Soal 14
Lembaran logam melewati empat press berurutan (@fig-press-flow). Bahan baku di depan Shear tidak terbatas.
Setiap press berhenti hanya karena:
- *rusak*: lembar yang sedang diproses 20% di-scrap, 80% diproses ulang setelah perbaikan;
- *ganti die* 25 mnt setelah sejumlah lembar;
- *blocking*: buffer hilir penuh, lembar yang sudah selesai tertahan di dalam press.

Keputusan: cara membagi total 15 slot buffer di antara tiga pasangan press agar produksi per jam maksimal.

#figure(
  diagram(
    spacing: (4mm, 6mm),
    node-stroke: 0.6pt,
    node-corner-radius: 2pt,
    node-inset: 4pt,
    node((0, 0), text(7pt)[Bahan], shape: rect, stroke: (dash: "dashed")),
    node((1, 0), text(7pt)[Shear], fill: rgb("#dce6f2")),
    node((2, 0), text(7pt)[Punch], fill: rgb("#dce6f2")),
    node((3, 0), text(7pt)[Form], fill: rgb("#dce6f2")),
    node((4, 0), text(7pt)[Bend], fill: rgb("#dce6f2")),
    node((5, 0), text(7pt)[Selesai], shape: rect, stroke: (dash: "dashed")),
    edge((0, 0), (1, 0), "-|>"),
    edge((1, 0), (2, 0), "-|>", text(6pt)[B1]),
    edge((2, 0), (3, 0), "-|>", text(6pt)[B2]),
    edge((3, 0), (4, 0), "-|>", text(6pt)[B3]),
    edge((4, 0), (5, 0), "-|>"),
  ),
  caption: [Proses bisnis lini press. B1-B3: buffer antar-press (total 15 slot).],
) <fig-press-flow>''')

# ---------- analisis input
rep('''= Analisis Input
#figure(''', '''= Analisis Input
== Soal 10-13
#figure(''')
rep('''  caption: [Rata-rata input hasil simulasi vs nilai harapan (mnt).],
) <tab-input-check>''', '''  caption: [Rata-rata input hasil simulasi vs nilai harapan (mnt).],
) <tab-input-check>

== Soal 14
#figure(
  csv-table("data/t14_cap.csv", size: 6.5pt),
  caption: [Parameter press dan kapasitas efektif analitik.],
) <tab-cap>

- *Distribusi*: waktu proses konstan $1 slash r$; TTF eksponensial (_wall-clock_); TTR uniform dengan
  setengah lebar 5 mnt; ganti die konstan 25 mnt; 20% scrap saat rusak @banks2010.
- *Kapasitas efektif*: $c = r dot A dot F_"die"$, dengan $A = "TTF" slash ("TTF" + "TTR")$ dan
  $F_"die" = (N slash r) slash (N slash r + 25)$. Bend paling kecil (#M.cap_bend lembar/jam), disusul Form
  (#M.cap_form), sehingga Bend diprediksi menjadi bottleneck.''')

# ---------- model simulasi
rep('''= Model Simulasi
== Logika Model''', '''= Model Simulasi
== Model Soal 10-13''')
rep('''== Verifikasi dan Validasi''', '''== Model Soal 14
Model `press_final_14a/b/c.cfg` (@fig-ss-press). Tiap press adalah `Server` dengan tiga kendali:
- `ImmediateReleaseThresholdList`: saat rusak, lembar dikeluarkan; `Branch` mengirim 20% ke Scrap dan 80%
  ke depan antrean press yang sama.
- `OperatingThresholdList`: setelah $N$ lembar, press tidak memulai lembar baru sampai server ganti die
  (25 mnt) selesai.
- `ReleaseThresholdList`: lembar selesai baru keluar jika buffer hilir belum penuh (_blocking after service_).

Kerusakan tiap press memakai proses token terpisah seperti Soal 10-13. Kapasitas buffer diatur lewat indeks
skenario.

#figure(
  placement: top,
  scope: "parent",
  image("figures/jaamsim_press.png", width: 92%),
  caption: [Model lini press di JaamSim.],
) <fig-ss-press>

== Verifikasi dan Validasi''')
rep('''- *Buku*: urutan $L_q$ Kasus A-F sama dengan Tabel 1 Banks (@tab-t10).''',
    '''- *Buku*: urutan $L_q$ Kasus A-F sama dengan Tabel 1 Banks (@tab-t10).
- *Soal 14*: produksi 14(a) #M.a_prod lembar/jam, cocok dengan kapasitas analitik Bend (#M.cap_bend);
  waktu sibuk + idle + berhenti tiap press sama dengan durasi run; isi buffer 14(b) tidak melebihi
  kapasitasnya.''')

# ---------- tools
rep('''- *JaamSim 2026-05*: model dan eksperimen (36 skenario × #N.reps replikasi, mode batch).''',
    '''- *JaamSim 2026-05*: model dan eksperimen dalam mode batch (Soal 10-13: 36 skenario × #N.reps replikasi;
  Soal 14: 14(a) #M.a_reps replikasi, 14(b) 7 × #M.b_reps, alternatif 9 × #M.c_reps).''')

# ---------- analisis output
rep('''= Rekomendasi Decision Policy''', '''== Soal 14(a): Buffer Tak Terbatas
#figure(
  csv-table("data/t14a_util.csv", size: 6.5pt),
  caption: [Pembagian waktu tiap press, buffer tak terbatas, 480 jam (#M.a_reps replikasi).],
) <tab-14a-util>

#figure(
  csv-table("data/t14a_buf.csv", size: 6.5pt),
  caption: [Isi buffer, buffer tak terbatas. Produksi: #M.a_prod ± #M.a_prod_hw lembar/jam.],
) <tab-14a-buf>

- *Di mana backup terjadi?* Di depan *Bend* (rata-rata #M.a_b3 lembar) dan *Form* (#M.a_b2). Buffer
  Shear→Punch kecil (#M.a_b1) karena Punch lebih cepat dari Shear (Punch idle #M.a_idle_punch%). Bend
  hampir tidak pernah idle (#M.a_idle_bend%).
- *Usulan 15 slot:* terbesar di depan bottleneck, lalu Form, terkecil di Shear→Punch: (B1, B2, B3) =
  (2, 5, 8).
- *Cukup untuk keputusan? Tidak.* Buffer tumbuh tanpa batas, jadi isinya hanya mencerminkan selisih
  kapasitas, bukan kebutuhan buffer; interaksi blocking dan starvation baru muncul dengan buffer terbatas.

== Soal 14(b): Buffer Terbatas (Total 15)
Level: B1 ∈ {1, 2, 3}, B2 ∈ {4, 5, 6}, B3 ∈ {7, 8, 9}. Kombinasinya $3^3 = 27$ run, tetapi hanya *7 yang
berjumlah tepat 15*, jadi 7 alternatif × #M.b_reps replikasi, masing-masing 1000 jam + warm-up 24 jam.

#figure(
  csv-table("data/t14b_alloc.csv", size: 6.5pt),
  caption: [Produksi dan isi rata-rata buffer per alokasi. "Diff." = selisih berpasangan terhadap (2,5,8), CI simultan 95% (Bonferroni, $t$ = #M.b_bonf_t); \\* = signifikan.],
) <tab-14b>

#figure(
  csv-table("data/t14b_util.csv", size: 6.5pt),
  caption: [Pembagian waktu tiap press untuk alokasi terbaik #M.b_best. Alokasi lain berbeda paling banyak #M.b_util_spread poin %.],
) <tab-14b-util>

- *Produksi:* semua alokasi memberi #M.b_worst_prod\-#M.b_best_prod lembar/jam; selisih terbaik dan
  terburuk hanya #M.b_range lembar/jam (#M.b_range_pct%). Tertinggi: #M.b_best (#M.b_best_sig terhadap
  usulan (2, 5, 8)).
- *Penyebab produksi turun #M.b_drop_pct% dari 14(a):* Bend idle #M.b_idle_bend% karena kehabisan lembar
  dan Shear ter-_blocking_ #M.b_blk_shear%. Satu ganti die 25 mnt saja setara #M.bend_die_sheets lembar
  produksi Bend, jauh di atas 15 slot buffer.

== Alternatif: Total Buffer dan Waktu Ganti Die
#figure(
  csv-table("data/t14c_alt.csv", size: 6.5pt),
  caption: [Produksi untuk total buffer (rasio 2:5:8) dan ganti die 10 mnt (SMED), #M.c_reps replikasi.],
) <tab-14c>

#figure(
  image("figures/press_buffer_curve.png", width: 100%),
  caption: [Produksi vs total buffer (skala log). Garis putus-putus: buffer tak terbatas (14(a)).],
) <fig-curve>

- *Total buffer:* 15 → 60 → 240 slot menaikkan produksi #M.c_15_base → #M.c_60_base → #M.c_240_base
  lembar/jam; pada 480 slot (#M.c_480_base) mendekati batas buffer tak terbatas.
- *SMED (ganti die 10 mnt):* dengan buffer tetap 15, produksi #M.c_15_smed lembar/jam (+#M.c_smed_gain%);
  dengan 120 slot #M.c_120_smed, melampaui batas lama karena kapasitas Bend naik menjadi #M.cap_bend_smed.

= Rekomendasi Decision Policy''')

# ---------- rekomendasi
rep('''+ Untuk kerusakan frekuensi rendah, sediakan ruang WIP sekitar #N.tr_peak_max part dan waktu pemulihan
  sekitar #N.tr_rec_med mnt.''', '''+ Untuk kerusakan frekuensi rendah, sediakan ruang WIP sekitar #N.tr_peak_max part dan waktu pemulihan
  sekitar #N.tr_rec_med mnt.

*Lini press (Soal 14):*
+ Dengan total 15 slot, pakai alokasi #M.b_best: buffer terbesar di depan Bend dan Form. Selisihnya
  dengan alokasi lain kecil (≤ #M.b_range lembar/jam).
+ Keputusan yang jauh lebih berpengaruh: *menambah total buffer* (@fig-curve) dan *mempercepat ganti die*
  (SMED), karena satu henti 10-25 mnt butuh puluhan sampai ratusan lembar buffer.
+ Prioritaskan Bend: jadwalkan ganti die mesin hulu saat Bend sedang berhenti, karena setiap menit Bend
  berhenti adalah produksi yang hilang permanen.''')

p.write_text(s, encoding="utf-8", newline="\n")
print("report patched for Exercise 14")
