#import "@preview/charged-ieee:0.1.4": ieee
#import "@preview/fletcher:0.5.8" as fletcher: diagram, node, edge

// Semua angka di teks berasal dari data/numbers.json yang ditulis final/analysis/pipeline.py.
#let N = json("data/numbers.json")
#let M = json("data/numbers14.json")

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
    konstan membuat sistem tidak stabil, dan scrap membuang #N.scrap_high_range\% part. Soal 14 memodelkan
    lini empat press dengan kerusakan, ganti die, dan blocking: Bend adalah bottleneck, pembagian 15 slot buffer
    hanya mengubah produksi #M.b_range lembar/jam, sedangkan menambah buffer dan mempercepat ganti die menaikkan
    produksi jauh lebih besar.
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
== Soal 10-13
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
) <fig-press-flow>

= Analisis Input
== Soal 10-13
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

== Soal 14
#figure(
  csv-table("data/t14_cap.csv", size: 6.5pt),
  caption: [Parameter press dan kapasitas efektif analitik.],
) <tab-cap>

- *Distribusi*: waktu proses konstan $1 slash r$; TTF eksponensial (_wall-clock_); TTR uniform dengan
  setengah lebar 5 mnt; ganti die konstan 25 mnt; 20% scrap saat rusak @banks2010.
- *Kapasitas efektif*: $c = r dot A dot F_"die"$, dengan $A = "TTF" slash ("TTF" + "TTR")$ dan
  $F_"die" = (N slash r) slash (N slash r + 25)$. Bend paling kecil (#M.cap_bend lembar/jam), disusul Form
  (#M.cap_form), sehingga Bend diprediksi menjadi bottleneck.

= Model Simulasi
== Model Soal 10-13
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

== Model Soal 14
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

== Verifikasi dan Validasi
- *Trace*: menemukan dan memperbaiki satu bug (part yang selesai tepat saat mesin rusak dihitung
  terinterupsi).
- *Input*: sesuai nilai harapan (@tab-input-check); kedatangan dan kerusakan konstan muncul tepat pada
  jumlah yang dihitung secara analitik.
- *Teori*: uji $t$ Kasus A terhadap M/M/1, $H_0: E[L_q] = "2,25"$: rata-rata #N.valA_mean,
  $t_0 = #N.valA_t0$, $t_("0,025;"#N.valA_df) = #N.valA_tcrit$ (_p_ = #N.valA_p), $H_0$ #N.valA_reject.
- *Buku*: urutan $L_q$ Kasus A-F sama dengan Tabel 1 Banks (@tab-t10).
- *Soal 14*: produksi 14(a) #M.a_prod lembar/jam, cocok dengan kapasitas analitik Bend (#M.cap_bend);
  waktu sibuk + idle + berhenti tiap press sama dengan durasi run; isi buffer 14(b) tidak melebihi
  kapasitasnya.

= Tools
- *JaamSim 2026-05*: model dan eksperimen dalam mode batch (Soal 10-13: 36 skenario × #N.reps replikasi;
  Soal 14: 14(a) #M.a_reps replikasi, 14(b) 7 × #M.b_reps, alternatif 9 × #M.c_reps).
- *Python 3.13* (numpy, scipy, matplotlib): selang kepercayaan, uji $t$, dan grafik.
- *Typst*: laporan format IEEE.

= Analisis Output
Hasil ditulis sebagai rata-rata ± setengah lebar CI 95% ($t_("0,025";n-1) s slash sqrt(n)$, $n = #N.reps$).

== Desain Eksperimen
Percobaan akhir memakai #N.reps replikasi per skenario (#N.runs run) dengan stream bilangan acak baru
(`RandomSeed` distribusi = #(N.seed)). Sistem bersifat _steady-state_. Run 100.000 mnt dari sistem kosong
tidak perlu warm-up: dengan warm-up 5.000 mnt, $L_q$ berubah #N.warm_min sampai #N.warm_max
(@tab-warmup). Replikasi minimum untuk presisi $epsilon$ adalah
$R >= (t_(alpha slash 2, R-1) S_0 slash epsilon)^2$ (@tab-samplesize); #N.reps replikasi memenuhi
$epsilon = "0,2"$ untuk semua kasus kecuali C-Low (perlu #N.R_C_low_02\; setengah lebar CI saat ini #N.hw_C_low).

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
meremehkan antrean; mengabaikan breakdown (A, #N.lq_A_low) dan model deterministik (E, #N.lq_E_low\;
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

== Soal 14(a): Buffer Tak Terbatas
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
  caption: [Produksi dan isi rata-rata buffer per alokasi. "Diff." = selisih berpasangan terhadap (2,5,8), CI simultan 95% (Bonferroni, $t$ = #M.b_bonf_t); \* = signifikan.],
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

*Lini press (Soal 14):*
+ Dengan total 15 slot, taruh buffer terbesar di depan Bend dan Form, misalnya #M.b_best (produksi
  tertinggi). Selisih antar-alokasi hanya ≤ #M.b_range lembar/jam dan tidak signifikan, jadi pembagian
  15 slot bukan keputusan yang penting.
+ Keputusan yang jauh lebih berpengaruh: *menambah total buffer* (@fig-curve) dan *mempercepat ganti die*
  (SMED), karena satu henti 10-25 mnt butuh puluhan sampai ratusan lembar buffer.
+ Prioritaskan Bend: jadwalkan ganti die mesin hulu saat Bend sedang berhenti, karena setiap menit Bend
  berhenti adalah produksi yang hilang permanen.
