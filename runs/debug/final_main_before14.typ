#import "@preview/charged-ieee:0.1.4": ieee
#import "@preview/fletcher:0.5.8" as fletcher: diagram, node, edge

// Semua angka di teks berasal dari data/numbers.json yang ditulis final/analysis/pipeline.py.
#let N = json("data/numbers.json")

// Hindari em-dash: template menulis "Abstract---" dan "Index Terms---"; ganti dengan titik dua.
#show "—": [:#h(0.3em)]

#show: ieee.with(
  title: [Laporan Akhir: Pemodelan Downtime Mesin pada Studi Kasus Bab 13 Banks (Soal 10-14) dengan JaamSim],
  abstract: [
    Soal 10-13 Bab 13 Banks dikerjakan dengan model JaamSim dari Example 1: satu mesin dengan kedatangan
    Exp(10 mnt), waktu proses Exp(7,5 mnt), dan kerusakan acak. Percobaan akhir menjalankan 36 skenario
    (Kasus A-F × frekuensi kerusakan rendah/tinggi × part dilanjutkan/diproses ulang/di-scrap), masing-masing
    #N.reps replikasi × 100.000 mnt dengan stream bilangan acak baru. Hasilnya: model yang benar (Kasus C)
    memberi antrean #N.lq_C_low part, sedangkan penyederhanaan memberi #N.lq_E_low\-#N.lq_D_low part; pada
    kerusakan frekuensi tinggi, menaikkan waktu proses sudah cukup akurat; proses ulang dengan waktu proses
    konstan membuat sistem tidak stabil, dan scrap membuang #N.scrap_high_range\% part.
  ],
  authors: (
    (name: "Kemas Muhammad Athariq", department: [NRP: 5025241102], organization: [Program Studi Teknik Informatika], location: [Institut Teknologi Sepuluh Nopember]),
    (name: "Christian Mikaxelo", department: [NRP: 5025241178], organization: [Program Studi Teknik Informatika], location: [Institut Teknologi Sepuluh Nopember]),
    (name: "Brilian Kurniawan Prasisto", department: [NRP: 5025241213], organization: [Program Studi Teknik Informatika], location: [Institut Teknologi Sepuluh Nopember]),
  ),
  index-terms: ("simulasi kejadian diskrit", "downtime", "JaamSim", "antrean"),
  bibliography: bibliography("refs.bib"),
)

#set text(font: "Times New Roman", lang: "id")
#show raw: set text(font: "Consolas")

// ---------- Helper: tabel ----------
#let csv-table(path, align-first: left, size: 7pt, cols: auto) = {
  let rows = csv(path)
  let n = rows.at(0).len()
  set text(size: size)
  table(
    columns: if cols == auto { n } else { cols },
    align: (x, y) => if x == 0 { align-first } else { center },
    stroke: (x, y) => (top: if y == 0 { 0.8pt } else if y == 1 { 0.5pt } else { 0pt }, bottom: 0pt),
    inset: (x: 3pt, y: 2.2pt),
    table.header(..rows.at(0).map(h => strong(h))),
    ..rows.slice(1).flatten(),
    table.hline(stroke: 0.8pt),
  )
}

#let simple-table(cols, align, header, ..rows) = {
  set text(size: 7pt)
  table(
    columns: cols,
    align: align,
    stroke: (x, y) => (top: if y <= 1 { 0.6pt } else { 0pt }),
    inset: (x: 3pt, y: 2.2pt),
    table.header(..header.map(h => strong(h))),
    ..rows,
    table.hline(stroke: 0.6pt),
  )
}

= Proses Bisnis
Sebuah mesin di _job shop_ memproses part yang datang acak, antre FIFO, diproses satu per satu, lalu
dikirim ke proses berikutnya (@fig-bp). Mesin bisa rusak kapan saja (_wall-clock time_) dan diperbaiki
teknisi. Part yang sedang diproses saat mesin rusak:
- *dilanjutkan* setelah perbaikan (Soal 10-11),
- *diproses ulang dari awal* (Soal 12), atau
- *di-scrap* (Soal 13).

Ukuran kinerja: jumlah part di antrean ($L_q$), waktu tunggu ($W_q$), waktu di sistem ($W$), peluang
menunggu, utilisasi mesin, dan part baik per jam.

#figure(
  diagram(
    spacing: (7mm, 9mm),
    node-stroke: 0.6pt,
    node-corner-radius: 2pt,
    node((0, 0), text(7pt)[Kedatangan\ part\ (6/jam)], shape: rect, stroke: (dash: "dashed")),
    node((1, 0), text(7pt)[Antrean\ FIFO]),
    node((2, 0), text(7pt)[Mesin\ (7,5 mnt)], fill: rgb("#dce6f2")),
    node((3, 0), text(7pt)[Proses\ berikutnya], shape: rect, stroke: (dash: "dashed")),
    node((2, 1), text(7pt)[Teknisi\ perbaikan], fill: rgb("#f6d5cf")),
    node((3, 1), text(7pt)[Scrap]),
    edge((0, 0), (1, 0), "-|>"),
    edge((1, 0), (2, 0), "-|>"),
    edge((2, 0), (3, 0), "-|>"),
    edge((2, 0), (2, 1), "<|-|>", text(6pt)[rusak/\ pulih], label-side: right),
    edge((2, 0), (3, 1), "-|>", text(6pt)[Soal 13], label-side: left),
    edge((2, 0), (2, -0.75), (1, -0.75), (1, 0), "-|>", text(6pt)[Soal 12: proses ulang], label-side: left),
  ),
  caption: [Proses bisnis mesin tunggal dengan breakdown.],
) <fig-bp>

= Analisis Input
#figure(
  simple-table(4, (left, center, center, left),
    ([Input], [Low freq.], [High freq.], [Distribusi]),
    [Antar-kedatangan], [10 mnt], [10 mnt], [Exp],
    [Waktu proses], [7,5 mnt], [7,5 mnt], [Exp],
    [TTF], [1000 mnt], [2 mnt], [Exp],
    [TTR], [50 mnt], [0,1 mnt], [Exp],
  ),
  caption: [Parameter input (Example 1 dan Soal 11).],
) <tab-input>

#figure(
  simple-table(5, (center, left, left, left, left),
    ([Kasus], [Kedatangan], [Proses], [TTF], [TTR]),
    [A], [Exp(10)], [Exp(7,5)], [-], [-],
    [B], [Exp(10)], [Exp(8,0)], [-], [-],
    [C], [Exp(10)], [Exp(7,5)], [Exp], [Exp],
    [D], [Exp(10)], [Exp(7,5)], [Konstan], [Konstan],
    [E], [Konstan 10], [Konstan 7,5], [Konstan], [Konstan],
    [F], [Konstan 10], [Konstan 7,5], [Exp], [Exp],
  ),
  caption: [Enam cara memodelkan downtime (Kasus A-F). "-" = breakdown tidak dimodelkan.],
) <tab-cases>

- *Distribusi*: eksponensial untuk kedatangan dan kerusakan karena keduanya berasal dari banyak penyebab
  acak yang saling bebas (_memoryless_); nilai konstan hanya cocok untuk kejadian terjadwal @banks2010.
- *Kasus B*: buku menaikkan rata-rata waktu proses ke 8,0 mnt; hasil buku (3,26) cocok dengan waktu
  eksponensial rata-rata 8 (M/M/1: 3,2), bukan konstan 8 (M/D/1: 1,6), jadi dipakai Exp(8,0).
- *Beban*: $rho = "7,5" slash 10 = "0,75"$; M/M/1 memberi $L_q = rho^2 slash (1 - rho) = "2,25"$.
- *Downtime*: $50 slash 1050 = "0,1" slash "2,1" = "4,76"%$ untuk kedua frekuensi.
- *Skala waktu*: frekuensi rendah, $approx "0,75"%$ part terkena kerusakan yang panjang (50 mnt);
  frekuensi tinggi, tiap part terkena $approx "3,75"$ kerusakan singkat.
- *Cek input*: rata-rata yang dibangkitkan model sesuai nilai harapannya (@tab-input-check).

#figure(
  csv-table("data/t_input_check.csv", size: 6.5pt),
  caption: [Rata-rata input hasil simulasi vs nilai harapan (mnt).],
) <tab-input-check>

= Model Simulasi
== Logika Model
Model `downtime_final.cfg` (@fig-model-dt, @fig-ss-dt) terdiri atas alur part dan proses kerusakan
terpisah. Token kerusakan berputar: _UpTime_ (TTF) → `down=1` → _Repair_ (TTR) → `down=0`. Status `down`
mengendalikan mesin lewat dua `ExpressionThreshold`:
- `ImmediateThresholdList`: part berhenti dan dilanjutkan setelah perbaikan (resume).
- `ImmediateReleaseThresholdList`: part langsung dikeluarkan; `Branch` mengirimnya ke depan antrean
  dengan waktu proses baru (proses ulang) atau ke _Scrap_.

@fig-petri menunjukkan logika yang sama sebagai Petri net. Transisi _s_ dan _c_ hanya aktif jika place U
bertoken; selama D bertoken, part di B tertahan (resume).

#figure(
  diagram(
    spacing: (5mm, 7mm),
    node-stroke: 0.5pt,
    node-corner-radius: 2pt,
    node((0, 0), text(7pt)[Generator]), edge("-|>"),
    node((1, 0), text(7pt)[Queue]), edge("-|>"),
    node((2, 0), text(7pt)[Machine], fill: rgb("#dce6f2")), edge("-|>"),
    node((3, 0), text(7pt)[Branch], shape: fletcher.shapes.diamond), edge("-|>", text(6pt)[selesai]),
    node((4, 0), text(7pt)[Statistik\ → Sink]),
    edge((3, 0), (3, -1), (1, -1), (1, 0), "-|>", text(6pt)[proses ulang]),
    edge((3, 0), (3, 1), "-|>", text(6pt)[scrap], label-side: left),
    node((3, 1), text(7pt)[Scrap]),
    node((0, 2), text(7pt)[UpTime\ (TTF)], fill: rgb("#f6d5cf")), edge("-|>"),
    node((1, 2), text(7pt)[GoDown]), edge("-|>"),
    node((2, 2), text(7pt)[Repair\ (TTR)], fill: rgb("#f6d5cf")), edge("-|>"),
    node((3, 2), text(7pt)[GoUp]),
    edge((3, 2), (3, 2.6), (0, 2.6), (0, 2), "-|>"),
    edge((2, 2), (2, 0), "--", text(6pt)[threshold\ `down`], label-side: right),
  ),
  caption: [Logika simulasi: alur part (atas) dan proses kerusakan (bawah).],
) <fig-model-dt>

#let pn-place(pos, name, tokens: 0) = node(pos, if tokens > 0 { text(9pt)[•] } else { [] }, name: name, shape: circle, radius: 3mm, stroke: 0.6pt)
#let pn-trans(pos, name) = node(pos, [], name: name, shape: rect, width: 1.2mm, height: 5.5mm, fill: black)
#let pn-lbl(pos, body) = node(pos, text(6.5pt, body), stroke: none)
#figure(
  diagram(
    spacing: (7mm, 6mm),
    pn-trans((0, 0), <a>), pn-lbl((0, -0.6), [_a_ (datang)]),
    pn-place((1, 0), <Q>), pn-lbl((1, -0.6), [Q (antrean)]),
    pn-trans((2, 0), <s>), pn-lbl((2, -0.6), [_s_ (mulai)]),
    pn-place((3, 0), <B>), pn-lbl((3, -0.6), [B (sibuk)]),
    pn-trans((4, 0), <c>), pn-lbl((4, -0.6), [_c_ (selesai)]),
    pn-place((3, 1.2), <I>, tokens: 1), pn-lbl((3, 1.75), [I (idle)]),
    pn-place((2, 2.6), <U>, tokens: 1), pn-lbl((1.35, 2.6), [U (up)]),
    pn-trans((3, 2.6), <f>), pn-lbl((3, 3.15), [_f_ (rusak)]),
    pn-place((4, 2.6), <D>), pn-lbl((4.6, 2.6), [D (down)]),
    pn-trans((3, 3.7), <r>), pn-lbl((3, 4.25), [_r_ (pulih)]),
    edge(<a>, <Q>, "-|>"), edge(<Q>, <s>, "-|>"), edge(<s>, <B>, "-|>"), edge(<B>, <c>, "-|>"),
    edge(<c>, (4, 1.2), <I>, "-|>"), edge(<I>, (2, 1.2), <s>, "-|>"),
    edge(<U>, <s>, "<|-|>", stroke: (dash: "dashed")),
    edge(<U>, <f>, "-|>"), edge(<f>, <D>, "-|>"), edge(<D>, (4, 3.7), <r>, "-|>"), edge(<r>, (2, 3.7), <U>, "-|>"),
    edge(<U>, (2, 2.05), (4.55, 2.05), (4.55, 0), <c>, "<|-|>", stroke: (dash: "dashed")),
  ),
  caption: [Petri net mesin dengan breakdown. Busur putus-putus: busur baca dari U.],
) <fig-petri>

#figure(
  placement: top,
  scope: "parent",
  image("figures/jaamsim_downtime.png", width: 80%),
  caption: [Model di JaamSim.],
) <fig-ss-dt>

== Verifikasi dan Validasi
- *Trace*: menemukan dan memperbaiki satu bug (part yang selesai tepat saat mesin rusak dihitung
  terinterupsi).
- *Input*: sesuai nilai harapan (@tab-input-check); kedatangan dan kerusakan konstan muncul tepat pada
  jumlah yang dihitung secara analitik.
- *Teori*: uji $t$ Kasus A terhadap M/M/1, $H_0: E[L_q] = "2,25"$: rata-rata #N.valA_mean,
  $t_0 = #N.valA_t0$, $t_("0,025;"#N.valA_df) = #N.valA_tcrit$ (_p_ = #N.valA_p), $H_0$ #N.valA_reject.
- *Buku*: urutan $L_q$ Kasus A-F sama dengan Tabel 1 Banks (@tab-t10).

= Tools
- *JaamSim 2026-05*: model dan eksperimen (36 skenario × #N.reps replikasi, mode batch).
- *Python 3.13* (numpy, scipy, matplotlib): selang kepercayaan, uji $t$, dan grafik.
- *Typst*: laporan format IEEE.

= Analisis Output
Hasil ditulis sebagai rata-rata ± setengah lebar CI 95% ($t_("0,025";n-1) s slash sqrt(n)$, $n = #N.reps$).

== Desain Eksperimen
Percobaan akhir memakai #N.reps replikasi per skenario (#N.runs run) dengan stream bilangan acak baru
(`RandomSeed` distribusi = #N.seed; laporan progres: 1-4). Sistem bersifat _steady-state_. Run 100.000 mnt dari sistem kosong
tidak perlu warm-up: dengan warm-up 5.000 mnt, $L_q$ berubah #N.warm_min sampai #N.warm_max
(@tab-warmup). Replikasi minimum untuk presisi $epsilon$ adalah
$R >= (t_(alpha slash 2, R-1) S_0 slash epsilon)^2$ (@tab-samplesize); #N.reps replikasi memenuhi
$epsilon = "0,2"$ untuk semua kasus kecuali C-Low (perlu #N.R_C_low_02; setengah lebar CI saat ini #N.hw_C_low).

#figure(
  csv-table("data/t_warmup.csv", size: 6.5pt),
  caption: [$L_q$ Kasus C tanpa dan dengan warm-up 5.000 mnt.],
) <tab-warmup>

#figure(
  csv-table("data/t_samplesize.csv", size: 6.5pt),
  caption: [Replikasi minimum agar setengah lebar CI $L_q <= epsilon$ (resume).],
) <tab-samplesize>

== Soal 10
#figure(
  csv-table("data/t10_lq.csv"),
  caption: [$L_q$ per kasus (resume). "Book" = Tabel 1 Banks.],
) <tab-t10>

#figure(
  csv-table("data/t_queue.csv", size: 6.5pt),
  caption: [Waktu tunggu, peluang menunggu, dan fraksi waktu mesin (resume).],
) <tab-queue>

*(a) Ya, model mendukung kesimpulan buku* (@tab-t10, @fig-lq). Model yang benar (C) memberi $L_q$
terbesar, #N.lq_C_low. Menaikkan waktu proses (B, #N.lq_B_low) dan breakdown konstan (D, #N.lq_D_low)
meremehkan antrean; mengabaikan breakdown (A, #N.lq_A_low) dan model deterministik (E, #N.lq_E_low;
F, #N.lq_F_low) jauh lebih rendah. Waktu tunggu C (#N.wq_C_low mnt) jauh di atas A (#N.wq_A_low mnt)
walaupun fraksi sibuknya sama (#N.busy_C_low).

#figure(
  image("figures/lq_cases.png", width: 100%),
  caption: [$L_q$ per kasus, frekuensi rendah dan tinggi (error bar = CI 95%).],
) <fig-lq>

*(b) Ya, waktu kerusakan terlihat jelas* (@fig-trace-low): setiap kerusakan memicu lonjakan antrean
yang naik hampir linear. Dari #N.tr_n kerusakan (rata-rata #N.tr_rep mnt, terpanjang #N.tr_maxrep mnt),
puncak antrean rata-rata #N.tr_peak_mean part (maksimum #N.tr_peak_max). Antrean kembali normal
($<= 2$ part) dalam median *#N.tr_rec_med mnt* setelah perbaikan selesai (rata-rata #N.tr_rec_mean mnt,
persentil-90 #N.tr_rec_p90 mnt), makin lama untuk perbaikan yang makin panjang ($r$ = #N.tr_corr).

#figure(
  image("figures/trace_C_low.png", width: 100%),
  caption: [Antrean vs waktu, Kasus C, frekuensi rendah, replikasi 1 (merah = mesin rusak).],
) <fig-trace-low>

== Soal 11
#figure(
  csv-table("data/t11_freq.csv", size: 6.5pt),
  caption: [Downtime per part, durasi, waktu penyelesaian service, dan % down (resume).],
) <tab-t11>

#figure(
  csv-table("data/t_paired.csv", size: 6.5pt),
  caption: [Uji $t$ berpasangan $L_q$ terhadap Kasus C, CI simultan 95% (Bonferroni, K = 5, $t$ = #N.bonf_t).],
) <tab-paired>

- *Per part*: frekuensi tinggi #N.dpp_C_high downtime × #N.dur_C_high mnt; frekuensi rendah
  #N.dpp_C_low downtime × #N.dur_C_low mnt. Tambahan waktu per part hampir sama (#N.delay_C_high vs
  #N.delay_C_low mnt), begitu juga waktu penyelesaian service (#N.tsvc_C_high vs #N.tsvc_C_low mnt).
- *% down*: frekuensi tinggi #N.pdown_C_high% (#N.cycles_C_high siklus per run); frekuensi rendah
  #N.pdown_C_low% (#N.cycles_C_low siklus). *Dekat, tidak identik*, karena % down adalah estimator acak;
  nilainya konvergen ke 4,76% saat run makin panjang.
- *Kesimpulan berbeda dari buku*: pada frekuensi tinggi, selisih D terhadap C hanya #N.paired_D_high_diff
  (#N.paired_D_high_rel%; #N.paired_D_high_sig, tetapi praktis nol) dan B hanya #N.paired_B_high_rel%
  (@tab-paired), jadi menaikkan waktu proses sudah cukup. Pada frekuensi rendah,
  semua penyederhanaan meremehkan antrean #N.paired_low_range%.

== Soal 12-13
#figure(
  placement: top,
  scope: "parent",
  csv-table("data/t12_policy.csv", size: 6.5pt),
  caption: [Pengaruh perlakuan part saat mesin rusak (semua kasus). Kedatangan 6 part/jam; A dan B tanpa breakdown.],
) <tab-t12>

*Soal 12 (proses ulang)*:
- Frekuensi rendah: pengaruh kecil (#N.hit_low% part terkena).
- Frekuensi tinggi, waktu proses acak (C, D): hampir sama dengan resume ($L_q$ #N.lq_C_high_reproc vs
  #N.lq_C_high_resume) karena sifat _memoryless_.
- Frekuensi tinggi, waktu proses konstan (E, F): *tidak stabil*. Peluang selesai 7,5 mnt tanpa rusak hanya
  $e^(-"7,5" slash 2) = "2,4"%$; di F tersisa rata-rata #N.qend_F_high_reproc part di antrean pada akhir
  run, dan di E tidak ada part yang selesai (#N.done_E_high_reproc).

*Soal 13 (scrap)*:
- Frekuensi rendah: #N.scrap_low_range% part di-scrap, antrean sedikit turun.
- Frekuensi tinggi: #N.scrap_high_range% part di-scrap, hanya #N.good_high_range part baik/jam.
  $L_q approx 0$ terlihat baik, padahal sistem gagal; throughput part baik harus ikut diukur.

= Rekomendasi Decision Policy
*Pemodelan downtime:*
+ Frekuensi rendah: modelkan TTF dan TTR secara eksplisit dengan distribusinya.
+ Frekuensi tinggi dan part dilanjutkan: cukup naikkan waktu proses (Kasus B).
+ Part diproses ulang atau di-scrap: selalu modelkan kerusakan secara eksplisit.
+ Gunakan banyak replikasi dengan CI; satu run Kasus C bisa berkisar #N.lqrange_C_low.

*Operasional:*
+ Jika part harus diproses ulang atau di-scrap, kurangi *frekuensi* kerusakan (preventive maintenance di
  antara part), bukan durasinya.
+ Buat proses bisa dilanjutkan setelah mesin berhenti: resume memberi #N.good_resume_low part baik/jam,
  scrap hanya #N.good_high_range.
+ Untuk kerusakan frekuensi rendah, sediakan ruang WIP sekitar #N.tr_peak_max part dan waktu pemulihan
  sekitar #N.tr_rec_med mnt.
