"""Jadikan laporan sebagai laporan progres Soal 10-14: Soal 14 tampil sebagai bagian 'dalam pengerjaan'."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
p = ROOT / "report" / "main.typ"
s = p.read_text(encoding="utf-8")


def replace(old, new):
    global s
    assert s.count(old) == 1, old[:70]
    s = s.replace(old, new)


# ---------- Judul dan abstrak
replace(
    "title: [Pemodelan Downtime Mesin pada Sistem Antrean Mesin Tunggal: Studi Kasus Bab 13 Banks (Soal 10-13) dengan JaamSim],",
    "title: [Laporan Progres: Pemodelan Downtime Mesin dan Lini Produksi pada Studi Kasus Bab 13 Banks (Soal 10-14) dengan JaamSim],",
)
replace(
    """    Laporan progres ini membahas soal 10-13 Bab 13 buku _Discrete-Event System Simulation_ (Banks dkk.).
    Keempat soal memakai sistem yang sama (Example 1): satu mesin dengan kedatangan dan waktu proses acak yang
    mengalami kerusakan acak.""",
    """    Laporan progres ini membahas soal 10-14 Bab 13 buku _Discrete-Event System Simulation_ (Banks dkk.).
    Pada tahap ini Soal 10-13 telah selesai, sedangkan Soal 14 (lini stamping empat press) masih dalam
    pengerjaan. Soal 10-13 memakai sistem yang sama (Example 1): satu mesin dengan kedatangan dan waktu proses
    acak yang mengalami kerusakan acak.""",
)
replace(
    """Laporan ditutup dengan
    rekomendasi cara memodelkan downtime dan kebijakan pemeliharaan.""",
    """Untuk Soal 10-13, laporan
    ditutup dengan rekomendasi cara memodelkan downtime dan kebijakan pemeliharaan.""",
)
replace(
    'index-terms: ("simulasi kejadian diskrit", "downtime", "breakdown", "JaamSim", "antrean"),',
    'index-terms: ("simulasi kejadian diskrit", "downtime", "breakdown", "JaamSim", "antrean", "lini produksi"),',
)

# ---------- Penanda bagian yang masih dikerjakan
replace(
    "// ---------- Helper: tabel dari CSV ----------",
    """// ---------- Helper: kotak penanda bagian yang masih dalam pengerjaan ----------
#let wip(body) = block(
  width: 100%, inset: 6pt, radius: 2pt, fill: luma(236), stroke: (left: 2pt + luma(150)),
  text(size: 8.5pt)[*Dalam pengerjaan.* #body],
)

// ---------- Helper: tabel dari CSV ----------""",
)

# ---------- Pendahuluan: cakupan dan status
replace(
    """Soal 10-13 Bab 13
menguji dampak asumsi pemodelan downtime pada satu mesin (Example 1): Soal 10 mereproduksi Tabel 1 buku,
Soal 11 mengganti kerusakan menjadi berfrekuensi tinggi, sedangkan Soal 12 dan 13 mengubah perlakuan terhadap
part yang terkena kerusakan (diproses ulang dan di-scrap).""",
    """Soal 10-13 Bab 13
menguji dampak asumsi pemodelan downtime pada satu mesin (Example 1): Soal 10 mereproduksi Tabel 1 buku,
Soal 11 mengganti kerusakan menjadi berfrekuensi tinggi, sedangkan Soal 12 dan 13 mengubah perlakuan terhadap
part yang terkena kerusakan (diproses ulang dan di-scrap). Soal 14 menerapkan pemodelan downtime yang sama
pada lini stamping empat mesin press untuk memutuskan pembagian ruang buffer. Status pengerjaan tiap soal
pada tahap progres ini ditunjukkan pada @tab-status; bagian Soal 14 diberi tanda _dalam pengerjaan_.""",
)
replace(
    """seperti dipetakan pada
@tab-steps.""",
    """seperti dipetakan pada
@tab-steps.

#figure(
  {
    set text(size: 7pt)
    table(
      columns: (auto, 1fr, auto),
      align: (center, left, left),
      stroke: (x, y) => (top: if y <= 1 { 0.6pt } else { 0pt }),
      inset: (x: 3pt, y: 2.2pt),
      table.header([*Soal*], [*Topik*], [*Status*]),
      [10], [Reproduksi Example 1 (Kasus A-F), plot antrean vs waktu], [Selesai],
      [11], [Failure frekuensi tinggi (TTF 2 mnt, TTR 0,1 mnt)], [Selesai],
      [12], [Part diproses ulang dari awal saat rusak], [Selesai],
      [13], [Part di-scrap saat rusak], [Selesai],
      [14], [Lini press Shear-Punch-Form-Bend, alokasi 15 slot buffer], [Dalam pengerjaan],
      table.hline(stroke: 0.6pt),
    )
  },
  caption: [Status pengerjaan soal pada laporan progres ini.],
) <tab-status>""",
)

# ---------- Proses bisnis: subbab Soal 10-13 dan Soal 14
replace(
    """= Proses Bisnis
Sistem yang dimodelkan""",
    """= Proses Bisnis
== Soal 10-13: Mesin Tunggal dengan Breakdown
Sistem yang dimodelkan""",
)
replace(
    "<fig-bp>",
    """<fig-bp>

== Soal 14: Lini Stamping Lembaran Logam
Lembaran logam melewati empat mesin press secara berurutan: Shear, Punch, Form, dan Bend (@fig-press-flow).
Bahan baku di depan Shear dianggap tidak terbatas. Setiap press memproses lembar berikutnya terus-menerus
dan hanya berhenti karena tiga hal: (a) rusak, dengan 20% lembar yang sedang diproses di-scrap dan 80%
diproses ulang setelah perbaikan; (b) ganti die selama 25 menit setelah sejumlah lembar tertentu; atau
(c) _blocking_, ketika buffer di hilir penuh sehingga lembar yang sudah selesai tertahan di dalam press.
Keputusan bisnis yang dicari adalah cara membagi 15 slot buffer di antara tiga pasangan mesin yang
berdekatan agar produksi per jam maksimal.

#figure(
  diagram(
    spacing: (3.5mm, 7mm),
    node-stroke: 0.6pt,
    node-corner-radius: 2pt,
    node((0, 0), text(7pt)[Bahan\\ baku], shape: rect, stroke: (dash: "dashed")),
    edge("-|>"),
    node((1, 0), text(7pt)[Shear], fill: rgb("#dce6f2")),
    edge("-|>", text(6pt)[B1]),
    node((2, 0), text(7pt)[Punch], fill: rgb("#dce6f2")),
    edge("-|>", text(6pt)[B2]),
    node((3, 0), text(7pt)[Form], fill: rgb("#dce6f2")),
    edge("-|>", text(6pt)[B3]),
    node((4, 0), text(7pt)[Bend], fill: rgb("#dce6f2")),
    edge("-|>"),
    node((5, 0), text(7pt)[Selesai], shape: rect, stroke: (dash: "dashed")),
    node((2.5, 0.9), text(6.5pt)[Tiap press: rusak (20% scrap, 80% proses ulang),\\ ganti die 25 mnt, blocking jika buffer hilir penuh], stroke: none),
  ),
  caption: [Proses bisnis lini press (Soal 14). B1-B3 adalah buffer antar-mesin dengan total 15 slot.],
) <fig-press-flow>""",
)

# ---------- Analisis input: subbab Soal 10-13 dan Soal 14
replace(
    """= Analisis Input
Soal tidak menyertakan data mentah""",
    """= Analisis Input
== Soal 10-13
Soal tidak menyertakan data mentah""",
)
replace(
    "<tab-input-check>",
    """<tab-input-check>

== Soal 14
Parameter tiap press diambil dari soal (@tab-press-input): waktu proses konstan $1 slash r$, TTF
eksponensial (wall-clock), TTR uniform dengan setengah lebar 5 mnt, dan ganti die konstan 25 mnt.

#figure(
  {
    set text(size: 7pt)
    table(
      columns: 6,
      align: (left, ..range(5).map(_ => center)),
      stroke: (x, y) => (top: if y <= 1 { 0.6pt } else { 0pt }),
      table.header([*Press*], [*Rate (/mnt)*], [*TTF (mnt)*], [*TTR (mnt)*], [*Ganti die tiap*], [*Lama ganti die*]),
      [Shear], [4,5], [Exp(100)], [U(3, 13)], [500 lembar], [25 mnt],
      [Punch], [5,5], [Exp(90)], [U(5, 15)], [400 lembar], [25 mnt],
      [Form], [3,8], [Exp(180)], [U(4, 14)], [750 lembar], [25 mnt],
      [Bend], [3,2], [Exp(240)], [U(15, 25)], [600 lembar], [25 mnt],
      table.hline(stroke: 0.6pt),
    )
  },
  caption: [Parameter input Soal 14.],
) <tab-press-input>

#wip[Perhitungan analitik kapasitas efektif tiap press (ketersediaan dan faktor ganti die) untuk
memprediksi bottleneck dan sebagai acuan verifikasi model.]""",
)

# ---------- Model simulasi: subbab Soal 14 sebelum verifikasi
replace(
    "== Verifikasi dan Validasi",
    """== Model Soal 14
#wip[Model JaamSim lini empat press: tiap press sebagai `Server` dengan proses kerusakan terpisah
(20% scrap, 80% proses ulang), proses ganti die setiap $N$ lembar, dan _blocking after service_ melalui
`ReleaseThresholdList` dengan kapasitas buffer hilir sebagai parameter eksperimen.]

== Verifikasi dan Validasi""",
)

# ---------- Analisis output: subbab Soal 14
replace(
    """sebenarnya gagal total. Ini menunjukkan bahwa ukuran antrean saja bisa menyesatkan; throughput part baik
harus selalu ikut dilaporkan.""",
    """sebenarnya gagal total. Ini menunjukkan bahwa ukuran antrean saja bisa menyesatkan; throughput part baik
harus selalu ikut dilaporkan.

== Soal 14: Alokasi Buffer Lini Press
#wip[(a) Simulasi 480 jam dengan buffer tak terbatas untuk melihat lokasi backup dan mengusulkan pembagian
15 slot; (b) eksperimen buffer terbatas dengan blocking (maksimal 3 level per buffer, total 15 slot,
minimal 1000 jam per alternatif) untuk memilih alokasi dengan produksi tertinggi, beserta utilisasi press
(sibuk, rusak, ganti die, idle) dan isi rata-rata tiap buffer.]""",
)

# ---------- Rekomendasi: Soal 14
replace(
    """  (puncak hingga sekitar 54 part) dan perhitungkan waktu pemulihan sekitar 3 jam dalam penjadwalan.""",
    """  (puncak hingga sekitar 54 part) dan perhitungkan waktu pemulihan sekitar 3 jam dalam penjadwalan.

*Lini press (Soal 14).*
#wip[Rekomendasi alokasi buffer dan kebijakan alternatif untuk meningkatkan produksi lini press.]""",
)

# ---------- Kesimpulan
replace(
    """Pada tahap
berikutnya, metode pemodelan downtime ini akan diterapkan pada Soal 14, yaitu lini stamping empat press
dengan kerusakan, ganti die, dan buffer terbatas, untuk menentukan alokasi ruang buffer terbaik.""",
    """Pada tahap
berikutnya, Soal 14 akan diselesaikan dengan menerapkan metode pemodelan downtime yang sama pada lini
stamping empat press dengan kerusakan, ganti die, dan buffer terbatas, untuk menentukan alokasi ruang buffer
terbaik. Hasilnya akan melengkapi bagian-bagian yang ditandai _dalam pengerjaan_ pada laporan ini.""",
)
replace(
    "[1\\. Problem formulation], [Pengaruh asumsi downtime terhadap antrean (Bag. I-II)],",
    "[1\\. Problem formulation], [Asumsi downtime (Soal 10-13), alokasi buffer (Soal 14) (Bag. I-II)],",
)

p.write_text(s, encoding="utf-8")
print("progress patch applied")
