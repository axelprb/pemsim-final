// Pembahasan eksperimen alternatif Soal 14 (press_ex14c.cfg); dimasukkan ke main.typ.
Menambah total buffer menaikkan produksi secara monoton, tetapi dengan imbal hasil yang makin kecil:
15 → 30 → 60 → 120 → 240 slot memberi 103,9 → 110,6 → 120,2 → 133,8 → 151,6 lembar/jam. Pada 480 slot,
produksi sudah 156,0 lembar/jam, sama dengan batas atas buffer tak terbatas, dan Bend tidak pernah lagi
starved (idle 0%). Agar Bend tetap jalan selama satu kali ganti die atau perbaikan di hulu, dibutuhkan
puluhan sampai ratusan lembar. Karena itu, berapa pun cara pembagiannya, buffer 15 lembar tidak akan
cukup.

Mempersingkat waktu ganti die menjadi 10 mnt (SMED) jauh lebih efektif per satuan ruang lantai. Dengan
buffer *tetap 15*, produksi naik dari 103,9 ke *131,6 lembar/jam* (+27%), setara dengan menambah buffer
menjadi sekitar 100 slot. Dengan buffer 120, produksi mencapai *165,6 lembar/jam*, melampaui batas atas
kebijakan lama. Hal ini wajar karena SMED juga menaikkan kapasitas bottleneck itu sendiri: faktor ganti die
Bend naik dari 0,882 menjadi 0,949, sehingga kapasitas analitik Bend menjadi sekitar 168 lembar/jam.
Sebaliknya, menambah buffer hanya bisa mendekati kapasitas Bend dan tidak pernah melampauinya.
