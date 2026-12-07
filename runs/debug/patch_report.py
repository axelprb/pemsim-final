"""Sisipkan materi Ch1, Ch9-Ch12, Lecture 4, dan Lecture 10 ke report/main.typ (sekali jalan)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
p = ROOT / "report" / "main.typ"
s = p.read_text(encoding="utf-8")
st = json.loads((ROOT / "runs" / "stats_ch10_12.json").read_text())
va = st["validation_caseA"]


def num(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


def ins_after(anchor, text):
    global s
    assert s.count(anchor) == 1, anchor
    s = s.replace(anchor, anchor + text)


def replace(old, new):
    global s
    assert s.count(old) == 1, old[:60]
    s = s.replace(old, new)


# ---------- 1. Pendahuluan: langkah studi simulasi (Banks Ch1.11)
ins_after("dan rekomendasi kebijakan.", """
Pelaksanaannya mengikuti dua belas langkah studi simulasi Banks @banks2010, seperti dipetakan pada
@tab-steps.

#figure(
  {
    set text(size: 6.5pt)
    table(
      columns: (auto, 1fr),
      align: (left, left),
      stroke: (x, y) => (top: if y <= 1 { 0.6pt } else { 0pt }),
      inset: (x: 3pt, y: 2pt),
      table.header([*Langkah (Banks 1.11)*], [*Pelaksanaan di laporan ini*]),
      [1. Problem formulation], [Pengaruh asumsi downtime terhadap antrean (Bag. I-II)],
      [2. Objectives & project plan], [36 skenario: Kasus A-F × 2 frekuensi × 3 perlakuan part],
      [3. Model conceptualization], [Proses bisnis, diagram logika, Petri net (Bag. II, IV)],
      [4. Data collection], [Tanpa data mentah; parameter dari buku (Bag. III)],
      [5. Model translation], [JaamSim 2026-05, file `.cfg` (Bag. IV-V)],
      [6. Verified?], [Trace, uji M/M/1, cek input, konservasi part (Bag. IV-C)],
      [7. Validated?], [Tiga langkah validasi, uji $t$ terhadap teori (Bag. IV-C)],
      [8. Experimental design], [Replikasi, panjang run, cek warm-up (Bag. VI-A)],
      [9. Production runs & analysis], [360 run, CI 95%, uji berpasangan (Bag. VI)],
      [10. More runs?], [Jumlah replikasi minimum untuk presisi $epsilon$ (Bag. VI-A)],
      [11. Documentation & reporting], [Laporan ini dan README proyek],
      [12. Implementation], [Rekomendasi kebijakan (Bag. VII)],
      table.hline(stroke: 0.6pt),
    )
  },
  caption: [Pemetaan langkah studi simulasi (Banks, Bagian 1.11) ke isi laporan.],
) <tab-steps>""")

# ---------- 2. Analisis input: Ch9 9.6 dan cek input (Lecture 4)
ins_after("Ini sudah memprediksi ketidakstabilan sebelum simulasi dijalankan.", """

Karena tidak ada data, uji kecocokan distribusi (_goodness-of-fit_, Bagian 9.4) tidak bisa dilakukan.
Pemilihan distribusi mengikuti panduan Bagian 9.6 (_Selecting Input Models without Data_) @banks2010:
gunakan sifat fisik prosesnya. Kedatangan dari banyak sumber independen dan kerusakan dengan banyak
penyebab acak cocok dimodelkan eksponensial. Nilai konstan hanya tepat untuk kejadian yang benar-benar
terjadwal, misalnya preventive maintenance. Sebagai gantinya, seperti pada Lecture 4, rata-rata input
yang dibangkitkan simulasi dibandingkan dengan nilai harapannya (@tab-input-check). Selisihnya di bawah
0,3%, jadi generator bilangan acak JaamSim menghasilkan input sesuai spesifikasi.

#figure(
  csv-table("data/t_input_check.csv", size: 6.5pt),
  caption: [Cek input: rata-rata antar-kedatangan dan waktu proses hasil simulasi vs nilai harapan (frekuensi rendah, resume, rata-rata 10 replikasi; menit).],
) <tab-input-check>""")

# ---------- 3. Model: ukuran kinerja tambahan + Petri net (Lecture 10)
replace("Empat objek `Statistics` mencatat\nwaktu di sistem, waktu penyelesaian service, waktu proses murni, dan jumlah interupsi per part.",
        "Enam objek `Statistics` mencatat\nwaktu di sistem, waktu penyelesaian service, waktu proses murni, jumlah interupsi per part, waktu\ntunggu di antrean, dan apakah part harus menunggu.")

ins_after("<fig-model-dt>", """

@fig-petri menggambarkan logika yang sama sebagai Petri net, seperti model antrean M/M/1 pada Lecture 10.
Place Q (antrean), I (idle), dan B (sibuk) dengan transisi _a_ (kedatangan), _s_ (mulai service), dan
_c_ (selesai) membentuk antrean dasar. Breakdown menambah place U (mesin hidup) dan D (rusak) dengan
transisi _f_ (rusak) dan _r_ (selesai perbaikan). Transisi _s_ dan _c_ hanya bisa _fire_ jika U berisi
token (busur baca, garis putus-putus). Karena itu, selama D bertoken, part di B tertahan, yang sama dengan
kebijakan resume. Kebijakan proses ulang menambah transisi yang mengosongkan B kembali ke Q saat D
bertoken, sedangkan kebijakan scrap mengosongkan B keluar sistem.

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
  caption: [Petri net mesin tunggal dengan breakdown (kebijakan resume). Token awal: satu di I dan satu di U. Busur putus-putus adalah busur baca (_read arc_) dari U.],
) <fig-petri>""")

# ---------- 4. Verifikasi dan validasi (Ch10)
start = s.index("== Verifikasi dan Validasi")
end = s.index("= Tools")
s = s[:start] + f"""== Verifikasi dan Validasi
*Verifikasi* (apakah program berjalan sesuai model konseptual, Bab 10 @banks2010):
- _Trace_: `ExpressionLogger` dipakai untuk menelusuri kasus deterministik (E). Penelusuran ini menemukan bug
  awal: part yang selesai tepat pada saat mesin mulai rusak dianggap terinterupsi. Bug itu sudah diperbaiki
  dengan aturan pengecekan waktu proses di `Branch`.
- _Cek input_: rata-rata input yang dibangkitkan sesuai dengan spesifikasi (@tab-input-check).
- _Konservasi_: jumlah part selesai + scrap + yang masih di antrean sama dengan jumlah kedatangan.
- _Dokumentasi_: setiap blok model diberi komentar, dan seluruh eksperimen dijalankan ulang dari skrip.

*Validasi* mengikuti pendekatan tiga langkah Banks:
+ _Face validity_: model menunjukkan perilaku yang diharapkan, misalnya antrean melonjak setiap kali mesin
  rusak dan turun perlahan setelah perbaikan (@fig-trace-low), serta fraksi down 4,76%.
+ _Validasi asumsi_: asumsi struktural (FIFO, satu mesin, kerusakan wall-clock, perlakuan part) dan asumsi
  data (distribusi dan parameter) sama persis dengan Example 1 dan Soal 11-13.
+ _Validasi transformasi input-output_: karena tidak ada sistem nyata, model dibandingkan dengan teori M/M/1
  dan dengan hasil buku. Uji $t$ satu sampel untuk Kasus A ($H_0: E[L_q] = "2,25"$) memberi
  $t_0 = {num(va['t0'])}$ dengan $t_("0,025;9") = {num(va['tcrit'], 3)}$ (_p_ = {num(va['p'])}), sehingga
  $H_0$ tidak ditolak. Urutan $L_q$ Kasus A-F juga sama dengan Tabel 1 buku (@tab-t10).

""" + s[end:]

# ---------- 5. Analisis output: jenis simulasi, warm-up, jumlah replikasi (Ch11)
ins_after("n-1) s slash sqrt(n)$).", """

== Jenis Simulasi dan Desain Eksperimen
Sistem ini berjalan terus tanpa kejadian penghenti alami, sehingga termasuk *simulasi steady-state
(non-terminating)* (Bab 11 @banks2010). Ukuran kinerjanya adalah rata-rata jangka panjang, dan dua
hal perlu diperiksa:
- *Bias inisialisasi*. Setiap run dimulai dari sistem kosong. Kasus C dijalankan ulang dengan periode
  warm-up 5.000 mnt yang statistiknya dibuang (@tab-warmup). Perubahannya hanya -0,01 sampai +0,04 part,
  jauh di dalam CI, karena 100.000 mnt sudah sekitar 13.000 kali waktu service. Jadi bias awal dapat
  diabaikan, dan run tanpa warm-up (seperti di buku) bisa dipakai.
- *Jumlah replikasi* (_More runs?_). Dengan simpangan baku awal $S_0$ dari 10 replikasi, jumlah replikasi
  minimum agar setengah lebar CI $<= epsilon$ adalah $R$ terkecil yang memenuhi
  $R >= (t_(alpha slash 2, R-1) S_0 slash epsilon)^2$. @tab-samplesize menunjukkan bahwa 10 replikasi
  sudah cukup untuk $epsilon = "0,2"$ pada hampir semua kasus, kecuali Kasus C-Low yang butuh sekitar 45
  replikasi. Kesimpulan tidak berubah karena selisih antarkasus jauh lebih besar daripada CI-nya.

#figure(
  csv-table("data/t_warmup.csv", size: 6.5pt),
  caption: [Cek bias inisialisasi: Kasus C tanpa dan dengan warm-up 5.000 mnt (10 replikasi).],
) <tab-warmup>

#figure(
  csv-table("data/t_samplesize.csv", size: 6.5pt),
  caption: [Jumlah replikasi minimum agar setengah lebar CI 95% dari $L_q$ $<= epsilon$ (kebijakan resume).],
) <tab-samplesize>""")

# ---------- 6. Ukuran kinerja Lecture 4 di Soal 10
replace("== Soal 10: Reproduksi Example 1", """== Soal 10: Reproduksi Example 1
Selain $L_q$, @tab-lecture4 menampilkan ukuran kinerja yang dipakai di kuliah: rata-rata waktu tunggu,
peluang part harus menunggu, serta fraksi waktu mesin sibuk, rusak, dan menganggur. Pada Kasus C-Low,
rata-rata waktu tunggu 43,7 mnt, hampir dua kali Kasus A (23,0 mnt), padahal fraksi sibuknya sama
(0,75). Downtime tidak mengubah beban kerja rata-rata, tetapi sangat menambah waktu tunggu.

#figure(
  csv-table("data/t_lecture4.csv", size: 6.5pt),
  caption: [Ukuran kinerja ala Lecture 4 (kebijakan resume, 10 replikasi). Busy + Down + Idle = 1.],
) <tab-lecture4>
""")

# ---------- 7. Perbandingan berpasangan (Ch12) di Soal 11
ins_after("setiap kerusakan menciptakan backlog besar yang tidak terwakili oleh waktu proses rata-rata.", """

Perbedaan ini diuji secara formal dengan uji $t$ berpasangan (Bab 12 @banks2010). Karena semua skenario
memakai _common random numbers_, selisih per replikasi dapat dipasangkan. Lima perbandingan terhadap Kasus C
(model yang benar) dilakukan per frekuensi dengan koreksi Bonferroni ($alpha slash K = "0,05" slash 5$,
$t = "3,25"$). Hasilnya (@tab-paired): pada frekuensi rendah, *semua* penyederhanaan berbeda signifikan
dan meremehkan antrean 24-89%. Pada frekuensi tinggi, D tidak berbeda dari C, dan B hanya +9%. Selisih
B dan C itu signifikan secara statistik, tetapi kecil secara praktis dan konservatif (antrean sedikit
ditaksir lebih besar), sehingga B layak dipakai.

#figure(
  csv-table("data/t_paired.csv", size: 6.5pt),
  caption: [Uji $t$ berpasangan (CRN) $L_q$ tiap kasus terhadap Kasus C, CI simultan 95% dengan koreksi Bonferroni (K = 5).],
) <tab-paired>""")

# ---------- 8. Rekomendasi: statistically vs practically significant
replace("+ Karena hasil satu replikasi", """+ Bedakan signifikansi statistik dan praktis (Bab 12): pada frekuensi tinggi, Kasus B berbeda signifikan
  dari C, tetapi selisihnya hanya 9% dan konservatif, sehingga cukup untuk keputusan perencanaan.
+ Karena hasil satu replikasi""")

p.write_text(s, encoding="utf-8")
print("report patched")
