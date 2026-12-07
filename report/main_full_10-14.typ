#import "@preview/charged-ieee:0.1.4": ieee
#import "@preview/fletcher:0.5.8" as fletcher: diagram, node, edge

#show: ieee.with(
  title: [Pemodelan Downtime Mesin dan Alokasi Buffer pada Lini Press: Studi Kasus Bab 13 Banks (Soal 10-14) dengan JaamSim],
  abstract: [
    Laporan ini membahas soal 10-14 Bab 13 buku _Discrete-Event System Simulation_ (Banks dkk.). Soal 10-13
    memakai satu mesin yang mengalami kerusakan acak (Example 1) untuk menguji cara memodelkan downtime:
    mengabaikan breakdown, memperbesar waktu proses, memakai nilai konstan, atau memakai distribusi statistik.
    Pengujian dilakukan untuk kerusakan berfrekuensi rendah dan tinggi, serta tiga perlakuan terhadap part yang
    sedang diproses (dilanjutkan, diproses ulang, di-scrap). Soal 14 adalah lini stamping lembaran logam
    empat press (Shear-Punch-Form-Bend) dengan kerusakan, ganti die, dan buffer terbatas. Semua model dibangun
    di JaamSim 2026-05 dan dijalankan dengan banyak replikasi independen; hasilnya dianalisis dengan selang
    kepercayaan 95%. Hasil utama: (i) urutan rata-rata antrean Kasus A-F di buku berhasil direproduksi;
    (ii) untuk kerusakan berfrekuensi tinggi, memperbesar waktu proses sudah cukup akurat, tetapi untuk
    frekuensi rendah tidak; (iii) kebijakan proses ulang atau scrap pada kerusakan berfrekuensi tinggi dapat
    membuat sistem tidak stabil; (iv) pada lini press, Bend adalah bottleneck, dan pembagian 15 slot buffer
    hampir tidak berpengaruh (sekitar 104 lembar/jam dibanding 156 lembar/jam tanpa batas buffer). Yang efektif
    adalah memperbesar total buffer dan mempersingkat waktu ganti die.
  ],
  authors: (
    (name: "Kemas Muhammad Athariq", department: [NRP: 5025241102], organization: [Program Studi Teknik Informatika], location: [Institut Teknologi Sepuluh Nopember]),
    (name: "Christian Mikaxelo", department: [NRP: 5025241178], organization: [Program Studi Teknik Informatika], location: [Institut Teknologi Sepuluh Nopember]),
    (name: "Brilian Kurniawan Prasisto", department: [NRP: 5025241213], organization: [Program Studi Teknik Informatika], location: [Institut Teknologi Sepuluh Nopember]),
  ),
  index-terms: ("simulasi kejadian diskrit", "downtime", "JaamSim", "alokasi buffer", "lini produksi"),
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
secara asal, misalnya hanya dengan memperbesar waktu proses secara konstan @banks2010.
Soal 10-13 menguji dampak asumsi pemodelan downtime pada satu mesin (Example 1, Bab 13). Soal 14 menerapkan
pemodelan downtime dan ganti die pada lini empat mesin press untuk menjawab keputusan desain, yaitu
pembagian ruang buffer. Laporan ini mengikuti enam poin tugas: proses bisnis, analisis input, model
simulasi, tools, analisis output, dan rekomendasi kebijakan.

= Proses Bisnis
== Soal 10-13: Mesin Tunggal dengan Breakdown
Sebuah mesin memproses berbagai jenis part (_job shop_). Part datang secara acak, menunggu di antrean FIFO,
lalu diproses satu per satu. Mesin bisa rusak kapan saja, termasuk saat sedang menganggur, karena kerusakan
diukur dengan _wall-clock time_. Saat mesin rusak, part yang sedang diproses mendapat salah satu dari tiga
perlakuan: (1) dikeluarkan sementara lalu *dilanjutkan* setelah perbaikan (Soal 10-11); (2) *diproses ulang*
dari awal (Soal 12); atau (3) *di-scrap* (Soal 13). Ukuran kinerja yang diamati adalah panjang antrean,
waktu di sistem, waktu penyelesaian service, dan jumlah part baik.

== Soal 14: Lini Stamping Lembaran Logam
Lembaran logam melewati empat press secara berurutan (@fig-press-flow). Bahan baku di depan Shear dianggap
tak terbatas. Setiap press memproses lembar berikutnya terus-menerus dan hanya berhenti karena tiga hal:
(a) rusak, dengan 20% lembar yang sedang diproses di-scrap dan 80% diproses ulang setelah perbaikan;
(b) ganti die selama 25 menit setelah sejumlah lembar; atau (c) _blocking_, ketika buffer di hilir penuh
sehingga lembar yang sudah selesai tertahan di dalam press. Keputusan yang dicari adalah cara membagi
15 slot buffer di antara tiga pasangan mesin yang berdekatan agar produksi maksimal.

#figure(
  placement: bottom,
  scope: "parent",
  diagram(
    spacing: (6mm, 8mm),
    node-stroke: 0.6pt,
    node-corner-radius: 2pt,
    node((0, 0), [Bahan\ baku], shape: rect, stroke: (dash: "dashed")),
    edge("-|>"),
    node((1, 0), [Shear\ 4,5/mnt], fill: rgb("#dce6f2")),
    edge("-|>", [B1]),
    node((2, 0), [Punch\ 5,5/mnt], fill: rgb("#dce6f2")),
    edge("-|>", [B2]),
    node((3, 0), [Form\ 3,8/mnt], fill: rgb("#dce6f2")),
    edge("-|>", [B3]),
    node((4, 0), [Bend\ 3,2/mnt], fill: rgb("#f6d5cf")),
    edge("-|>"),
    node((5, 0), [Selesai], shape: rect, stroke: (dash: "dashed")),
    node((2.5, 1), text(size: 7pt)[Tiap press: rusak (20% scrap, 80% proses ulang), ganti die 25 mnt, blocking jika buffer hilir penuh], stroke: none),
  ),
  caption: [Proses bisnis lini press (Soal 14). B1-B3 adalah buffer antar-mesin (total 15 slot). Bend (merah) adalah bottleneck.],
) <fig-press-flow>

= Analisis Input
Soal tidak menyertakan data mentah, sehingga distribusi diambil dari spesifikasi buku. Dengan demikian, tahap
analisis input berfokus pada *justifikasi distribusi*, *konsistensi parameter*, dan *perhitungan analitik*
yang nantinya dipakai untuk verifikasi model.

== Parameter Soal 10-13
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
  caption: [Parameter input Example 1 dan Soal 11.],
) <tab-input-dt>

Distribusi eksponensial untuk kedatangan dan TTF masuk akal karena kedatangan berasal dari banyak sumber
independen dan kerusakan berasal dari banyak kemungkinan penyebab (sifat _memoryless_) @banks2010.
Utilisasi tanpa breakdown adalah $rho = lambda slash mu = "7,5" slash 10 = "0,75"$. Teori M/M/1 memberi
$L_q = rho^2 slash (1-rho) = "2,25"$ part, yang dipakai untuk verifikasi Kasus A. Fraksi waktu down sama untuk
kedua frekuensi: $50 slash 1050 = "0,1" slash "2,1" = "4,76"%$. Waktu proses efektif rata-rata menjadi sekitar
$"7,5" times "1,05" = "7,875"$ mnt ($rho_"eff" approx "0,79"$), sehingga Kasus B memakai rata-rata 8,0 mnt.
Tafsiran bahwa Kasus B memakai waktu proses eksponensial dengan rata-rata 8 mnt dipilih karena teori
M/M/1 memberi $L_q = "0,8"^2 slash "0,2" = "3,2"$, sesuai dengan nilai 3,26 di buku.

== Parameter Soal 14
Waktu proses konstan $1 slash r$; TTF eksponensial (wall-clock); TTR uniform dengan setengah lebar 5 mnt;
ganti die konstan 25 mnt. Tabel kedua soal di buku terpotong pada versi PDF, sehingga nilainya disusun ulang
per kolom (@tab-cap). Kapasitas efektif tiap press dapat diperkirakan secara analitik sebagai
$c = r dot A dot F_"die"$, dengan ketersediaan $A = "TTF" slash ("TTF"+"TTR")$ dan faktor ganti die
$F_"die" = (N slash r) slash (N slash r + 25)$.

#figure(
  {
    set text(size: 7pt)
    table(
      columns: 8,
      align: (left, ..range(7).map(_ => center)),
      stroke: (x, y) => (top: if y <= 1 { 0.6pt } else { 0pt }),
      table.header([*Press*], [*r/mnt*], [*TTF*], [*TTR*], [*N die*], [*A*], [*F#sub[die]*], [*c (/jam)*]),
      [Shear], [4,5], [100], [U(3,13)], [500], [0,926], [0,816], [204],
      [Punch], [5,5], [90], [U(5,15)], [400], [0,900], [0,744], [221],
      [Form], [3,8], [180], [U(4,14)], [750], [0,952], [0,888], [193],
      [Bend], [3,2], [240], [U(15,25)], [600], [0,923], [0,882], [*156*],
      table.hline(stroke: 0.6pt),
    )
  },
  caption: [Parameter Soal 14 dan kapasitas efektif analitik (TTF, TTR dalam menit). Bend memiliki kapasitas terkecil.],
) <tab-cap>

Perhitungan ini memprediksi Bend sebagai bottleneck (sekitar 156 lembar/jam) dan Form sebagai mesin kedua
paling terbebani. Karena kapasitas hulu lebih besar daripada Bend, buffer tak terbatas akan terus menumpuk
di depan Form dan Bend.

= Model Simulasi
== Model Soal 10-13
Model `downtime_ex10-13.cfg` (@fig-model-dt) memakai satu alur part dan satu proses kerusakan terpisah.
Sebuah token kerusakan berputar terus dengan urutan _UpTime_ (TTF) → _GoDown_ (`down=1`) → _RepairTime_ (TTR)
→ _GoUp_ (`down=0`). Dua `ExpressionThreshold` mengendalikan server: `ImmediateThresholdList` menghentikan
part lalu melanjutkannya setelah perbaikan (kebijakan *resume*), sedangkan `ImmediateReleaseThresholdList`
langsung mengeluarkan part (kebijakan *reprocess* dan *scrap*). Sebuah `Branch` di belakang mesin memeriksa
apakah waktu proses part pada kunjungan itu lebih kecil dari kebutuhan service-nya. Jika ya, part dianggap
terinterupsi dan dikirim ke _Rework_ (kembali ke depan antrean dengan prioritas 0, waktu proses di-draw ulang
atau di-restart bila konstan) atau ke _Scrap_. Tiga faktor dikendalikan dengan
`ScenarioIndexDefinitionList {6 2 3}`: Kasus A-F × frekuensi × kebijakan, sehingga ada 36 skenario × 10
replikasi × 100.000 mnt. _Common random numbers_ dipakai antarskenario karena tiap distribusi punya stream
sendiri.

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

== Model Soal 14
Model `press_base.cfg` di-_include_ oleh tiga file eksperimen (`press_ex14a/b/c.cfg`). Tiap press adalah
sebuah `Server` dengan tiga daftar threshold:
- `ImmediateReleaseThresholdList {UpK}`: kerusakan langsung mengeluarkan lembar. `Branch` lalu mengirim 20%
  ke Scrap dan 80% kembali ke depan antrean press yang sama (prioritas 0).
- `OperatingThresholdList {DieOKK}`: setelah $N$ lembar selesai, `dieDue=1` menahan press agar tidak
  memulai lembar baru. Sebuah server ganti die (25 mnt, berhenti sementara jika press sedang diperbaiki)
  lalu mengembalikan `dieDue=0`.
- `ReleaseThresholdList {SpaceK}`: _blocking after service_. Lembar yang sudah selesai baru keluar jika isi
  buffer hilir (tidak termasuk lembar yang menunggu proses ulang) lebih kecil dari kapasitasnya.

Perbaikan dimodelkan sebagai server `RepairK`, sehingga waktu down, waktu ganti die, dan state press
(Working/Idle/Stopped) tercatat otomatis dan direset setelah periode warm-up. Kapasitas buffer diatur oleh
`ExpressionEntity CapK` yang membaca indeks skenario.

== Verifikasi dan Validasi
- *Analitik*: Kasus A memberi $L_q = "2,31" plus.minus "0,14"$, cocok dengan M/M/1 (2,25). Uji awal M/M/1
  (`test_mm1.cfg`) memberi 2,27. Fraksi down pada frekuensi tinggi adalah 4,76% (teori 4,76%). Throughput
  14(a) sebesar $"156,2" plus.minus "0,7"$ lembar/jam, cocok dengan kapasitas Bend (156,4).
- *Trace*: `ExpressionLogger` dipakai untuk menelusuri kasus deterministik (E). Penelusuran ini menemukan bug
  awal: part yang selesai tepat pada saat mesin mulai rusak dianggap terinterupsi. Bug itu sudah diperbaiki
  dengan aturan pengecekan waktu proses di `Branch`.
- *Konservasi*: persentase busy + down + ganti die + blocked + idle tiap press berjumlah 100%.
- *Validasi kualitatif*: urutan $L_q$ Kasus A-F sama dengan Tabel 1 buku (@tab-t10).

= Tools
- *JaamSim 2026-05*: simulasi kejadian diskrit open source berbasis objek (`EntityGenerator`, `Queue`,
  `Server`, `Branch`, `Assign`, `ExpressionThreshold`, `ExpressionLogger`). Model ditulis sebagai file `.cfg`
  teks dan dijalankan di mode batch (`JaamSim2026-05.exe model.cfg -b -h`). Banyak skenario dan replikasi
  ditangani langsung oleh `Simulation` (`ScenarioIndexDefinitionList`, `NumberOfReplications`,
  `RunOutputList`), dan hasilnya ditulis ke file `.dat`.
- *Python 3.13* (virtual environment di folder proyek; numpy, scipy, matplotlib): menghitung rata-rata,
  simpangan baku, selang kepercayaan 95% (distribusi $t$), uji berpasangan, dan membuat grafik.
- *Typst 0.15* dengan template `charged-ieee` untuk laporan ini.

#figure(
  placement: top,
  scope: "parent",
  image("figures/jaamsim_downtime.png", width: 72%),
  caption: [Model Soal 10-13 di GUI JaamSim.],
) <fig-ss-dt>

#figure(
  placement: top,
  scope: "parent",
  image("figures/jaamsim_press.png", width: 92%),
  caption: [Model lini press Soal 14 di GUI JaamSim.],
) <fig-ss-press>

= Analisis Output
Semua hasil dilaporkan sebagai rata-rata replikasi $plus.minus$ setengah lebar selang kepercayaan 95%
($t_("0,025";n-1) s slash sqrt(n)$).

== Soal 10: Reproduksi Example 1
#figure(
  csv-table("data/t10_lq.csv"),
  caption: [Rata-rata jumlah part di antrean ($L_q$), kebijakan resume, 10 replikasi × 100.000 mnt. Kolom "Book" adalah rata-rata 5 replikasi dari Tabel 1 buku.],
) <tab-t10>

@tab-t10 dan @fig-lq menunjukkan bahwa model *mendukung kesimpulan buku*. Perlakuan yang benar (C, semua
acak) menghasilkan antrean terbesar, yaitu 4,38. Memperbesar waktu proses (B, 3,28) atau membuat breakdown
konstan (D, 3,31) meremehkan antrean sekitar satu part. Mengabaikan breakdown (A, 2,31) jauh lebih rendah
lagi, dan model yang serba deterministik (E, 0,50) sama sekali tidak realistis. Kasus C juga punya rentang
antarreplikasi terlebar (3,49-5,80): variabilitas tambahan dari downtime yang panjang dan jarang terjadi
membuat hasil satu replikasi tidak bisa dipercaya.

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
  caption: [Metrik per part untuk frekuensi rendah vs tinggi (kebijakan resume). "Delay/part" = waktu penyelesaian service − waktu proses murni.],
) <tab-t11>

Pada frekuensi tinggi, setiap part rata-rata mengalami *3,76 downtime* yang masing-masing sangat singkat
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
setiap kerusakan menciptakan backlog besar yang tidak terwakili oleh waktu proses rata-rata.

== Soal 12-13: Proses Ulang dan Scrap
#figure(
  placement: top,
  scope: "parent",
  csv-table("data/t12_policy.csv", size: 6.5pt),
  caption: [Dampak perlakuan part saat mesin rusak (10 replikasi). "Good parts/h" = part selesai yang baik per jam; kedatangan = 6 part/jam.],
) <tab-t12>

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

== Soal 14(a): Buffer Tak Terbatas, 480 Jam
#figure(
  csv-table("data/t14a_util.csv", size: 6.5pt),
  caption: [Pembagian waktu tiap press, buffer tak terbatas (10 replikasi × 480 jam).],
) <tab-14a-util>

#figure(
  csv-table("data/t14a_buf.csv", size: 6.5pt),
  caption: [Isi buffer, buffer tak terbatas. Produksi: 156,2 ± 0,7 lembar/jam.],
) <tab-14a-buf>

Backup terjadi di depan *Bend* (rata-rata sekitar 8.700 lembar, terus naik sepanjang run) dan di depan
*Form* (sekitar 2.500 lembar). Buffer Shear→Punch tetap kecil (sekitar 78), karena Punch lebih cepat dari
Shear sehingga sering menganggur (7%). Bend dan Form hampir tidak pernah idle. Karena buffer tumbuh tanpa
batas, isi buffer rata-rata di sini *tidak* mengukur kebutuhan buffer, melainkan hanya selisih kapasitas.
Usulan awal dibuat dengan proporsi kepentingan: buffer terbesar untuk melindungi bottleneck (B3), kemudian
B2, dan terkecil B1. Hasilnya (B1, B2, B3) = (2, 5, 8). Simulasi 14(a) *belum cukup* untuk keputusan final
karena tidak memodelkan blocking. Interaksi starvation dan blocking hanya muncul jika buffer terbatas, dan
itu dikerjakan di 14(b).

== Soal 14(b): Buffer Terbatas (Total 15)
Level yang diuji adalah B1 ∈ {1,2,3}, B2 ∈ {4,5,6}, B3 ∈ {7,8,9}. Kombinasinya ada $3^3 = 27$, tetapi hanya
*7 yang berjumlah tepat 15*, sehingga hanya 7 run yang dijalankan (masing-masing 10 replikasi × 1000 jam
dengan warm-up 24 jam).

#figure(
  csv-table("data/t14b_alloc.csv", size: 6.5pt),
  caption: [Produksi per alokasi buffer. Kolom "Diff." adalah selisih berpasangan (CRN) terhadap (2,5,8) ± CI 95%.],
) <tab-14b>

#figure(
  csv-table("data/t14b_util.csv", size: 6.5pt),
  caption: [Pembagian waktu tiap press untuk alokasi yang direkomendasikan (1, 5, 9).],
) <tab-14b-util>

Ketujuh alokasi menghasilkan produksi yang *praktis sama*, sekitar 104 lembar/jam, dengan selisih ≤ 0,2
lembar/jam (≤ 0,2%). Hanya (1,5,9) yang terbukti berbeda signifikan dari (2,5,8) pada uji berpasangan
(+0,17 ± 0,13), sehingga alokasi yang direkomendasikan adalah *(1, 5, 9)*: buffer sekecil mungkin di
Shear→Punch dan sebesar mungkin di depan Bend. Dibanding 14(a), produksi turun sepertiga (156 → 104).
@tab-14b-util menunjukkan penyebabnya: Bend *idle 31%* karena starved, dan Shear *blocked 45%*. Satu kali
ganti die (25 mnt) atau satu perbaikan di mesin mana pun melebihi isi buffer yang hanya 15 lembar (Bend
memakan sekitar 80 lembar selama 25 mnt), sehingga keempat press praktis berjalan sebagai satu lini kaku
dengan availabilitas gabungan yang rendah.

== Alternatif: Total Buffer dan Waktu Ganti Die
Sebagai dasar rekomendasi, dijalankan eksperimen tambahan (`press_ex14c.cfg`, 5 replikasi × 1000 jam):
total buffer diperbesar dengan rasio 2:5:8, dan waktu ganti die dipersingkat menjadi 10 mnt (program SMED).

#figure(
  csv-table("data/t14c_alt.csv", size: 6.5pt),
  caption: [Produksi untuk total buffer dan waktu ganti die alternatif.],
) <tab-14c>

#figure(
  image("figures/press_buffer_curve.png", width: 100%),
  caption: [Produksi vs total ruang buffer (skala log). Garis putus-putus adalah batas atas, yaitu buffer tak terbatas.],
) <fig-curve>

#include "alt_discussion.typ"

= Rekomendasi Decision Policy
*Pemodelan downtime (Soal 10-13).*
+ Kerusakan *frekuensi rendah* (durasi perbaikan jauh lebih panjang daripada waktu proses) harus dimodelkan
  *eksplisit* dengan distribusi TTF dan TTR yang tepat. Waktu proses yang diperbesar, nilai konstan, atau
  mengabaikan breakdown semuanya meremehkan antrean dan kebutuhan buffer (4,38 vs 2,3-3,3).
+ Kerusakan *frekuensi tinggi* yang singkat boleh diaproksimasi dengan waktu proses acak yang diperbesar
  (Kasus B), *asalkan* part dilanjutkan setelah perbaikan.
+ Jika part *diproses ulang* atau *di-scrap* saat rusak, kerusakan harus selalu dimodelkan eksplisit, apa pun
  frekuensinya. Aproksimasi rata-rata tidak bisa menangkap ketidakstabilan atau tingkat scrap 80-98%.
+ Dari sisi operasi: jika kerusakan memaksa proses ulang atau scrap, sasaran perbaikan adalah *mengurangi
  frekuensi kerusakan* (preventive maintenance di antara part, _fail-safe stop_) dan bukan durasinya.
  Downtime 4,76% yang terbagi menjadi banyak interupsi kecil jauh lebih merusak daripada beberapa interupsi
  panjang.

*Lini press (Soal 14).*
+ Dengan total 15 slot, gunakan alokasi *(1, 5, 9)*, yaitu prioritaskan buffer di depan Bend (bottleneck)
  dan Form. Namun, keuntungannya dibanding alokasi lain sangat kecil (< 0,2%).
+ Keputusan yang jauh lebih berpengaruh adalah *menambah total buffer* (@fig-curve) dan *mempercepat ganti
  die* (SMED), karena stoppage 10-25 mnt membutuhkan buffer puluhan hingga ratusan lembar.
+ Perbaikan di Bend (bottleneck) harus diprioritaskan, misalnya dengan menjadwalkan ganti die di mesin hulu
  saat Bend sedang down. Setiap menit Bend berhenti adalah produksi yang hilang permanen.

= Kesimpulan
Model JaamSim berhasil mereproduksi kesimpulan kualitatif Example 1: perlakuan downtime yang keliru dapat
salah menaksir antrean hingga ±50%. Cara memodelkan downtime yang tepat bergantung pada frekuensi kerusakan
relatif terhadap waktu proses, dan pada apa yang terjadi pada part saat mesin rusak. Pada lini press, Bend
adalah bottleneck, dan dengan buffer total 15 slot, cara pembagiannya hampir tidak berpengaruh. Throughput
hanya bisa ditingkatkan secara berarti dengan menambah buffer atau mempersingkat waktu ganti die.
