#import "@preview/charged-ieee:0.1.4": ieee
#import "@preview/fletcher:0.5.8" as fletcher: diagram, node, edge

// Hindari em-dash: template menulis "Abstract---" dan "Index Terms---"; ganti dengan titik dua.
#show "—": [:#h(0.3em)]

#show: ieee.with(
  title: [Pemodelan Downtime Mesin pada Sistem Antrean Mesin Tunggal: Studi Kasus Bab 13 Banks (Soal 10-13) dengan JaamSim],
  abstract: [
    Laporan progres ini membahas soal 10-13 Bab 13 buku _Discrete-Event System Simulation_ (Banks dkk.).
    Keempat soal memakai sistem yang sama (Example 1): satu mesin dengan kedatangan dan waktu proses acak yang
    mengalami kerusakan acak. Model JaamSim 2026-05 dibangun untuk membandingkan enam cara memodelkan downtime
    (Kasus A-F: mengabaikan breakdown, memperbesar waktu proses, memakai distribusi acak, atau memakai nilai
    konstan), dua frekuensi kerusakan (rendah: TTF 1000 mnt dan TTR 50 mnt; tinggi: TTF 2 mnt dan TTR 0,1 mnt),
    serta tiga perlakuan terhadap part yang sedang diproses saat mesin rusak (dilanjutkan, diproses ulang dari
    awal, atau di-scrap). Ada 36 skenario, masing-masing 10 replikasi × 100.000 mnt, dan hasilnya dianalisis
    dengan selang kepercayaan 95%. Hasil utama: (i) urutan rata-rata antrean Kasus A-F di buku berhasil
    direproduksi, dengan model yang benar (C) memberi 4,38 part dibanding 2,31 jika breakdown diabaikan;
    (ii) untuk kerusakan berfrekuensi tinggi, memperbesar waktu proses sudah cukup akurat, tetapi untuk
    frekuensi rendah tidak; (iii) kebijakan proses ulang pada kerusakan berfrekuensi tinggi dengan waktu proses
    konstan membuat sistem tidak stabil, dan kebijakan scrap membuang 79-98% part. Laporan ditutup dengan
    rekomendasi cara memodelkan downtime dan kebijakan pemeliharaan.
  ],
  authors: (
    (name: "Kemas Muhammad Athariq", department: [NRP: 5025241102], organization: [Program Studi Teknik Informatika], location: [Institut Teknologi Sepuluh Nopember]),
    (name: "Christian Mikaxelo", department: [NRP: 5025241178], organization: [Program Studi Teknik Informatika], location: [Institut Teknologi Sepuluh Nopember]),
    (name: "Brilian Kurniawan Prasisto", department: [NRP: 5025241213], organization: [Program Studi Teknik Informatika], location: [Institut Teknologi Sepuluh Nopember]),
  ),
  index-terms: ("simulasi kejadian diskrit", "downtime", "breakdown", "JaamSim", "antrean"),
  bibliography: bibliography("refs.bib"),
)

// Font: TeX Gyre Termes tidak terpasang; Times New Roman (bawaan Windows) dipakai sebagai gantinya.
#set text(font: "Times New Roman", lang: "id")
#show raw: set text(font: "Consolas")

// ---------- Helper: tabel dari CSV ----------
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

= Pendahuluan
Kerusakan mesin yang tidak terjadwal sangat memengaruhi kinerja sistem manufaktur, tetapi sering dimodelkan
secara asal, misalnya hanya dengan memperbesar waktu proses secara konstan @banks2010. Soal 10-13 Bab 13
menguji dampak asumsi pemodelan downtime pada satu mesin (Example 1): Soal 10 mereproduksi Tabel 1 buku,
Soal 11 mengganti kerusakan menjadi berfrekuensi tinggi, sedangkan Soal 12 dan 13 mengubah perlakuan terhadap
part yang terkena kerusakan (diproses ulang dan di-scrap). Laporan progres ini mengikuti enam poin tugas:
proses bisnis, analisis input, model simulasi, tools, analisis output, dan rekomendasi kebijakan.

= Proses Bisnis
Sistem yang dimodelkan adalah sebuah mesin pada lingkungan _job shop_ yang memproses berbagai jenis part
(@fig-bp). Part datang secara acak dari proses sebelumnya, menunggu di antrean FIFO di depan mesin, diproses
satu per satu, lalu dikirim ke proses berikutnya. Mesin bisa rusak kapan saja, termasuk saat sedang
menganggur, karena kerusakan diukur dengan _wall-clock time_. Setelah rusak, mesin diperbaiki oleh teknisi
pemeliharaan, lalu kembali beroperasi.

Hal yang membedakan soal 10-13 adalah apa yang terjadi pada part yang sedang diproses saat mesin rusak:
+ *Dilanjutkan* (Soal 10-11): part dikeluarkan sementara, lalu sisa prosesnya dilanjutkan setelah perbaikan.
  Ini khas proses yang bisa dihentikan dan dilanjutkan, misalnya perakitan atau inspeksi.
+ *Diproses ulang dari awal* (Soal 12): pekerjaan yang sudah dilakukan hilang. Contohnya proses yang harus
  di-_setup_ ulang atau dikalibrasi lagi setelah mesin berhenti.
+ *Di-scrap* (Soal 13): part rusak dan dibuang. Ini khas proses yang tidak boleh terputus, misalnya proses
  panas, pengecatan, atau perlakuan kimia.

Ukuran kinerja yang diamati adalah panjang antrean (WIP), waktu part di sistem (_lead time_), waktu
penyelesaian service, dan jumlah part baik yang keluar per jam (throughput).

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
  caption: [Proses bisnis mesin tunggal dengan breakdown. Saat mesin rusak, part yang sedang diproses dilanjutkan (Soal 10-11), diproses ulang (Soal 12), atau di-scrap (Soal 13).],
) <fig-bp>

= Analisis Input
Soal tidak menyertakan data mentah, sehingga distribusi diambil dari spesifikasi buku. Dengan demikian, tahap
analisis input berfokus pada *justifikasi distribusi*, *konsistensi parameter*, dan *perhitungan analitik*
yang nantinya dipakai untuk verifikasi model.

#figure(
  {
    set text(size: 7pt)
    table(
      columns: 4,
      align: (left, center, center, left),
      stroke: (x, y) => (top: if y <= 1 { 0.6pt } else { 0pt }),
      table.header([*Input*], [*Low freq.*], [*High freq.*], [*Distribusi*]),
      [Antar-kedatangan], [10 mnt], [10 mnt], [Exp (konstan di E, F)],
      [Waktu proses], [7,5 mnt], [7,5 mnt], [Exp (B: Exp 8,0; E, F: konstan)],
      [TTF (_time to failure_)], [1000 mnt], [2 mnt], [Exp (D, E: konstan)],
      [TTR (_time to repair_)], [50 mnt], [0,1 mnt], [Exp (D, E: konstan)],
      table.hline(stroke: 0.6pt),
    )
  },
  caption: [Parameter input Example 1 (frekuensi rendah) dan Soal 11 (frekuensi tinggi).],
) <tab-input-dt>

#figure(
  {
    set text(size: 7pt)
    table(
      columns: 5,
      align: (center, left, left, left, left),
      stroke: (x, y) => (top: if y <= 1 { 0.6pt } else { 0pt }),
      table.header([*Kasus*], [*Kedatangan*], [*Proses*], [*TTF*], [*TTR*]),
      [A], [Exp(10)], [Exp(7,5)], [-], [-],
      [B], [Exp(10)], [Exp(8,0)], [-], [-],
      [C], [Exp(10)], [Exp(7,5)], [Exp], [Exp],
      [D], [Exp(10)], [Exp(7,5)], [Konstan], [Konstan],
      [E], [Konstan 10], [Konstan 7,5], [Konstan], [Konstan],
      [F], [Konstan 10], [Konstan 7,5], [Exp], [Exp],
      table.hline(stroke: 0.6pt),
    )
  },
  caption: [Enam cara memodelkan downtime (Kasus A-F) dari Example 1. "-" berarti breakdown tidak dimodelkan.],
) <tab-cases>

Distribusi eksponensial untuk kedatangan dan TTF masuk akal karena kedatangan berasal dari banyak sumber
independen dan kerusakan berasal dari banyak kemungkinan penyebab (sifat _memoryless_) @banks2010.
Utilisasi tanpa breakdown adalah $rho = lambda slash mu = "7,5" slash 10 = "0,75"$. Teori M/M/1 memberi
$L_q = rho^2 slash (1-rho) = "2,25"$ part, yang dipakai untuk verifikasi Kasus A. Fraksi waktu down sama untuk
kedua frekuensi: $50 slash 1050 = "0,1" slash "2,1" = "4,76"%$. Waktu proses efektif rata-rata menjadi sekitar
$"7,5" times "1,05" = "7,875"$ mnt ($rho_"eff" approx "0,79"$), sehingga Kasus B memakai rata-rata 8,0 mnt.
Tafsiran bahwa Kasus B memakai waktu proses eksponensial dengan rata-rata 8 mnt dipilih karena teori
M/M/1 memberi $L_q = "0,8"^2 slash "0,2" = "3,2"$, sesuai dengan nilai 3,26 di buku.

Perbedaan kedua frekuensi terletak pada skala waktunya. Pada frekuensi rendah, satu kerusakan (rata-rata
50 mnt) jauh lebih lama daripada satu part (7,5 mnt), sehingga hanya sekitar $"7,5" slash 1000 approx "0,75"%$
part yang terkena kerusakan, tetapi setiap kerusakan menahan sekitar 5 kedatangan. Pada frekuensi tinggi,
satu part rata-rata terkena $"7,5" slash 2 approx "3,75"$ kerusakan singkat. Untuk Soal 12 dengan waktu
proses konstan, peluang sebuah part selesai tanpa terkena kerusakan hanya $e^(-"7,5" slash 2) approx "2,4"%$.
Ini sudah memprediksi ketidakstabilan sebelum simulasi dijalankan.

= Model Simulasi
Model `downtime_ex10-13.cfg` (@fig-model-dt, @fig-ss-dt) memakai satu alur part dan satu proses kerusakan
terpisah. Sebuah token kerusakan berputar terus dengan urutan _UpTime_ (TTF) → _GoDown_ (`down=1`) →
_RepairTime_ (TTR) → _GoUp_ (`down=0`). Dua `ExpressionThreshold` mengendalikan server:
`ImmediateThresholdList` menghentikan part lalu melanjutkannya setelah perbaikan (kebijakan *resume*), sedangkan
`ImmediateReleaseThresholdList` langsung mengeluarkan part (kebijakan *reprocess* dan *scrap*). Sebuah `Branch`
di belakang mesin memeriksa apakah waktu proses part pada kunjungan itu lebih kecil dari kebutuhan
service-nya. Jika ya, part dianggap terinterupsi dan dikirim ke _Rework_ (kembali ke depan antrean dengan
prioritas 0, waktu proses di-draw ulang atau di-restart bila konstan) atau ke _Scrap_.

Tiga faktor dikendalikan dengan `ScenarioIndexDefinitionList {6 2 3}`: Kasus A-F × frekuensi × kebijakan,
sehingga ada 36 skenario × 10 replikasi × 100.000 mnt (sama dengan panjang run di buku). _Common random
numbers_ dipakai antarskenario karena tiap distribusi punya stream sendiri. Empat objek `Statistics` mencatat
waktu di sistem, waktu penyelesaian service, waktu proses murni, dan jumlah interupsi per part.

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
    edge((3, 0), (3, -1), (1, -1), (1, 0), "-|>", text(6pt)[reprocess]),
    edge((3, 0), (3, 1), "-|>", text(6pt)[scrap], label-side: left),
    node((3, 1), text(7pt)[Scrap]),
    node((0, 2), text(7pt)[UpTime\ (TTF)], fill: rgb("#f6d5cf")), edge("-|>"),
    node((1, 2), text(7pt)[GoDown]), edge("-|>"),
    node((2, 2), text(7pt)[Repair\ (TTR)], fill: rgb("#f6d5cf")), edge("-|>"),
    node((3, 2), text(7pt)[GoUp]),
    edge((3, 2), (3, 2.6), (0, 2.6), (0, 2), "-|>"),
    edge((2, 2), (2, 0), "--", text(6pt)[threshold\ `down`], label-side: right),
  ),
  caption: [Logika model Soal 10-13 di JaamSim. Baris bawah adalah proses kerusakan (wall-clock) yang membuka dan menutup threshold mesin.],
) <fig-model-dt>

== Verifikasi dan Validasi
- *Analitik*: Kasus A memberi $L_q = "2,31" plus.minus "0,14"$, cocok dengan M/M/1 (2,25). Uji awal M/M/1
  (`test_mm1.cfg`) memberi 2,27. Fraksi down pada frekuensi tinggi adalah 4,76% (teori 4,76%).
- *Trace*: `ExpressionLogger` dipakai untuk menelusuri kasus deterministik (E). Penelusuran ini menemukan bug
  awal: part yang selesai tepat pada saat mesin mulai rusak dianggap terinterupsi. Bug itu sudah diperbaiki
  dengan aturan pengecekan waktu proses di `Branch`.
- *Konservasi*: jumlah part selesai + scrap + yang masih di antrean sama dengan jumlah kedatangan.
- *Validasi kualitatif*: urutan $L_q$ Kasus A-F sama dengan Tabel 1 buku (@tab-t10).

= Tools
- *JaamSim 2026-05*: simulasi kejadian diskrit open source berbasis objek (`EntityGenerator`, `Queue`,
  `Server`, `Branch`, `Assign`, `ExpressionThreshold`, `ExpressionLogger`). Model ditulis sebagai file `.cfg`
  teks dan dijalankan di mode batch (`JaamSim2026-05.exe model.cfg -b -h`). Banyak skenario dan replikasi
  ditangani langsung oleh `Simulation` (`ScenarioIndexDefinitionList`, `NumberOfReplications`,
  `RunOutputList`), dan hasilnya ditulis ke file `.dat`.
- *Python 3.13* (virtual environment di folder proyek; numpy, scipy, matplotlib): menghitung rata-rata,
  simpangan baku, selang kepercayaan 95% (distribusi $t$), dan membuat grafik.
- *Typst 0.15* dengan template `charged-ieee` untuk laporan ini.

#figure(
  placement: top,
  scope: "parent",
  image("figures/jaamsim_downtime.png", width: 80%),
  caption: [Model Soal 10-13 di GUI JaamSim. Baris atas: alur part; baris tengah: proses kerusakan; baris bawah: distribusi input.],
) <fig-ss-dt>

= Analisis Output
Semua hasil dilaporkan sebagai rata-rata replikasi $plus.minus$ setengah lebar selang kepercayaan 95%
($t_("0,025";n-1) s slash sqrt(n)$).

== Soal 10: Reproduksi Example 1
#figure(
  csv-table("data/t10_lq.csv"),
  caption: [Rata-rata jumlah part di antrean ($L_q$), kebijakan resume, 10 replikasi × 100.000 mnt. Kolom "Book" adalah rata-rata 5 replikasi dari Tabel 1 buku.],
) <tab-t10>

*Soal 10(a).* @tab-t10 dan @fig-lq menunjukkan bahwa model *mendukung kesimpulan buku*. Perlakuan yang benar
(C, semua acak) menghasilkan antrean terbesar, yaitu 4,38. Memperbesar waktu proses (B, 3,28) atau membuat
breakdown konstan (D, 3,31) meremehkan antrean sekitar satu part. Mengabaikan breakdown (A, 2,31) jauh lebih
rendah lagi, dan model yang serba deterministik (E, 0,50) sama sekali tidak realistis. Kasus C juga punya
rentang antarreplikasi terlebar (3,49-5,80): variabilitas tambahan dari downtime yang panjang dan jarang
terjadi membuat hasil satu replikasi tidak bisa dipercaya. Nilai simulasi tidak persis sama dengan buku
karena stream bilangan acak dan jumlah replikasinya berbeda, tetapi urutan dan besar selisih antarkasus sama.

#figure(
  image("figures/lq_cases.png", width: 100%),
  caption: [$L_q$ per kasus untuk failure frekuensi rendah dan tinggi (error bar = CI 95%).],
) <fig-lq>

*Soal 10(b).* @fig-trace-low menunjukkan isi antrean terhadap waktu. Setiap kerusakan (area merah) langsung
terlihat sebagai lonjakan antrean yang naik hampir linear, karena part tetap datang 6 per jam sementara mesin
berhenti. Pada replikasi yang diplot terjadi 98 kerusakan (rata-rata durasi 59 mnt). Rata-rata puncak
antrean adalah 11 part, dan yang terbesar 54 part, setelah satu perbaikan yang berlangsung sekitar 430 mnt.
Waktu sampai antrean kembali normal ($<=2$ part) setelah perbaikan selesai memiliki median *185 mnt*,
rata-rata 367 mnt, dan persentil-90 sekitar 1000 mnt. Waktu pemulihan ini berkorelasi dengan durasi
perbaikan ($r = "0,50"$, @fig-recovery). Pemulihannya lambat karena kapasitas cadangan mesin hanya
$1 - "0,79" = 21%$: backlog $Q$ part butuh kira-kira $Q dot "7,9" slash "0,21"$ mnt untuk habis.

#figure(
  image("figures/trace_C_low.png", width: 100%),
  caption: [Antrean vs waktu, Kasus C, failure frekuensi rendah (atas: seluruh run; bawah: menit 20.000-30.000).],
) <fig-trace-low>

#figure(
  image("figures/recovery_C_low.png", width: 92%),
  caption: [Durasi perbaikan vs waktu pemulihan antrean, Kasus C, frekuensi rendah.],
) <fig-recovery>

== Soal 11: Failure Frekuensi Tinggi
#figure(
  csv-table("data/t11_freq.csv", size: 6.5pt),
  caption: [Metrik per part untuk semua kasus A-F, frekuensi rendah vs tinggi (kebijakan resume). "Delay/part" = waktu penyelesaian service − waktu proses murni. A dan B tidak memodelkan breakdown.],
) <tab-t11>

Kasus A dan B tidak memodelkan breakdown, sehingga hasilnya sama untuk kedua frekuensi. Pada kasus dengan
breakdown (C-F) dan frekuensi tinggi, setiap part rata-rata mengalami *3,76 downtime* yang masing-masing sangat singkat
(0,10 mnt). Pada frekuensi rendah, hanya 0,7% part yang terkena downtime, tetapi durasinya panjang (sekitar
52 mnt). Meskipun begitu, rata-rata tambahan waktu per part hampir sama (0,38-0,39 mnt), begitu juga waktu
penyelesaian service (sekitar 7,9 mnt). Fraksi down pada frekuensi tinggi adalah 4,76%, persis sama dengan
teori hingga dua desimal karena satu run berisi sekitar 47.600 siklus kerusakan. Pada frekuensi rendah
nilainya 5,00% (D: 4,75%) karena satu run hanya berisi sekitar 95 siklus. Hasilnya *dekat tetapi tidak
identik*, dan memang tidak harus identik karena fraksi down adalah estimator acak. Dengan run yang makin
panjang, nilainya konvergen ke 4,76% (hukum bilangan besar), dan simpangannya turun kira-kira sebanding
dengan $1 slash sqrt("jumlah siklus")$.

Kesimpulan untuk frekuensi tinggi *berbeda* dari kesimpulan buku. C dan D sama-sama memberi $L_q = "3,00"$,
mendekati B (3,28, sedikit konservatif), dan F turun ke hampir 0, seperti antrean D/D/1. Downtime pendek
yang sering terjadi "dirata-ratakan" di dalam setiap service, sehingga *memperbesar waktu proses* menjadi
aproksimasi yang baik, dan bentuk distribusi TTF/TTR tidak lagi penting. Sebaliknya, pada frekuensi rendah
setiap kerusakan menciptakan backlog besar yang tidak terwakili oleh waktu proses rata-rata. Kasus E-Low
memperlihatkan bahaya model deterministik: kerusakan konstan setiap 1050 mnt selalu jatuh saat mesin sedang
menganggur, sehingga tidak satu part pun terkena kerusakan (0 downtime/part). Inilah sebabnya Kasus E
memberi antrean yang sangat kecil dan tidak realistis.

== Soal 12-13: Proses Ulang dan Scrap
#figure(
  placement: top,
  scope: "parent",
  csv-table("data/t12_policy.csv", size: 6.5pt),
  caption: [Dampak perlakuan part saat mesin rusak untuk semua kasus A-F (10 replikasi). "Good parts/h" = part selesai yang baik per jam; kedatangan = 6 part/jam. A dan B tidak memodelkan breakdown, sehingga ketiga kebijakan memberi hasil yang sama.],
) <tab-t12>

Semua 36 kombinasi disimulasikan (@tab-t12). Pada Kasus A dan B ketiga kebijakan memberi hasil identik
karena tidak ada kerusakan; perbedaan hanya muncul pada kasus dengan breakdown (C-F).

*Proses ulang (Soal 12).* Pada frekuensi rendah, pengaruhnya kecil karena hanya sekitar 0,7% part yang
terkena; tambahan kerja rata-rata maksimal 3,75 mnt, sangat kecil dibanding perbaikan 50 mnt. Pada frekuensi
tinggi, hasilnya bergantung pada distribusi waktu proses:
- *Waktu proses eksponensial* (C, D): draw ulang hampir setara dengan melanjutkan ($L_q$ 2,81 vs 3,00) karena
  sifat _memoryless_. Part yang akhirnya selesai cenderung yang draw-nya pendek (rata-rata waktu proses murni
  hanya 1,6 mnt), sehingga sebenarnya distribusi kerjanya berubah.
- *Waktu proses konstan* (E, F): sistem *tidak stabil*. Peluang menyelesaikan 7,5 mnt tanpa rusak adalah
  $e^(-"7,5" slash 2) = "2,4"%$, sehingga satu part rata-rata butuh sekitar 87 mnt dan antrean tumbuh hingga
  ribuan part. Di Kasus E (TTF konstan 2 < 7,5 mnt) tidak satu part pun pernah selesai.

*Scrap (Soal 13).* Pada frekuensi rendah, sekitar 0,7-0,8% part di-scrap, dan antrean sedikit lebih pendek
karena part yang di-scrap tidak menambah beban. Pada frekuensi tinggi, 79-98% part di-scrap dan hanya
0,1-1,3 part baik per jam yang keluar. Antrean terlihat "bagus" ($L_q approx 0$), padahal sistemnya
sebenarnya gagal total. Ini menunjukkan bahwa ukuran antrean saja bisa menyesatkan; throughput part baik
harus selalu ikut dilaporkan.

= Rekomendasi Decision Policy
*Cara memodelkan downtime.*
+ Kerusakan *frekuensi rendah* (durasi perbaikan jauh lebih panjang daripada waktu proses) harus dimodelkan
  *eksplisit* dengan distribusi TTF dan TTR yang tepat. Waktu proses yang diperbesar, nilai konstan, atau
  mengabaikan breakdown semuanya meremehkan antrean dan kebutuhan buffer (4,38 vs 2,3-3,3).
+ Kerusakan *frekuensi tinggi* yang singkat boleh diaproksimasi dengan waktu proses acak yang diperbesar
  (Kasus B), *asalkan* part dilanjutkan setelah perbaikan.
+ Jika part *diproses ulang* atau *di-scrap* saat rusak, kerusakan harus selalu dimodelkan eksplisit, apa pun
  frekuensinya. Aproksimasi rata-rata tidak bisa menangkap ketidakstabilan atau tingkat scrap 80-98%.
+ Karena hasil satu replikasi sangat bervariasi pada kerusakan frekuensi rendah (Kasus C: 3,49-5,80),
  keputusan harus didasarkan pada banyak replikasi dengan selang kepercayaan, bukan satu run.

*Kebijakan operasional.*
+ Dengan fraksi down yang sama (4,76%), banyak interupsi kecil jauh lebih merusak daripada beberapa interupsi
  panjang jika part harus diproses ulang atau di-scrap. Untuk proses seperti ini, sasaran pemeliharaan adalah
  *mengurangi frekuensi kerusakan*, bukan durasinya, misalnya dengan preventive maintenance terjadwal di
  antara part.
+ Jika memungkinkan, ubah proses agar part *bisa dilanjutkan* setelah mesin berhenti (_fail-safe stop_ atau
  _checkpoint_). Pada frekuensi tinggi, kebijakan resume menghasilkan sekitar 6 part baik/jam, sedangkan
  scrap hanya 0,1-1,3 part baik/jam.
+ Pada kerusakan frekuensi rendah, siapkan ruang antrean (WIP) untuk lonjakan setelah kerusakan panjang
  (puncak hingga sekitar 54 part) dan perhitungkan waktu pemulihan sekitar 3 jam dalam penjadwalan.

= Kesimpulan dan Rencana Lanjutan
Model JaamSim berhasil mereproduksi kesimpulan kualitatif Example 1: perlakuan downtime yang keliru dapat
salah menaksir antrean hingga sekitar 50%. Cara memodelkan downtime yang tepat bergantung pada frekuensi
kerusakan relatif terhadap waktu proses, dan pada apa yang terjadi pada part saat mesin rusak. Pada tahap
berikutnya, metode pemodelan downtime ini akan diterapkan pada Soal 14, yaitu lini stamping empat press
dengan kerusakan, ganti die, dan buffer terbatas, untuk menentukan alokasi ruang buffer terbaik.
