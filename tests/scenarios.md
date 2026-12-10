# Skenario Uji (untuk laporan bagian 4)

Minimal 10 skenario: 3 RAG, 4 SQL, 1 gabungan, 1 lanjutan, 1 informasi tidak ditemukan.
Isi kolom hasil aktual, status, dan bukti (screenshot Telegram) saat pengujian.

| ID | Jenis | Pertanyaan | Hasil yang diharapkan | Hasil aktual | Status | Bukti |
|---|---|---|---|---|---|---|
| RAG-1 | RAG | Jam berapa outlet Dago tutup? | 09.00–24.00, last order 23.30 (RDG-02, hal. 2) | Retrieval: RDG-02 hal. 2 masuk 4 teratas (peringkat 4) | Lulus (retrieval) | |
| RAG-2 | RAG | Bagaimana kebijakan refund jika pesanan salah? | Refund jika produk tidak sesuai pesanan, tunjukkan nota, diajukan maks. 1×24 jam; dana kembali lewat metode bayar yang sama (RDG-04, hal. 3) | Retrieval: RDG-04 hal. 3 di peringkat 1 | Lulus (retrieval) | |
| RAG-3 | RAG | Apa saja tier membership dan keuntungannya? | Reguler: poin; Silver (≥Rp500.000/3 bulan): diskon 5% + poin; Gold (≥Rp1.500.000/3 bulan): diskon 10% + poin + 1 minuman gratis di bulan ulang tahun (RDG-03, hal. 2) | Retrieval: RDG-03 hal. 2 di peringkat 1, memuat ketiga tier | Lulus (retrieval) | |
| SQL-1 | SQL | Berapa omzet Oktober 2026? | Rp8.597.400 dari 165 transaksi selesai | | | |
| SQL-2 | SQL | Bagaimana transaksi Rina Kartikasari (MBR-001) pada Oktober 2026? | 3 transaksi selesai, total Rp195.600 (SKB-20261003-002 Rp63.800; DGO-20261017-002 Rp46.800; SKB-20261025-003 Rp85.000) | | | |
| SQL-3 | SQL | Apa 5 produk terlaris Agustus–Oktober 2026? | Status selesai saja, menurut jumlah terjual: Kopi Susu Rindang 129, Cafe Latte 68, Kopi Susu Pandan 67, Matcha Latte 62, Cappuccino dan Lemon Tea seri 54 | | | |
| SQL-4 | SQL | Berapa jumlah transaksi per outlet? | DISTINCT nota, total 479: Dago 189, Sukabirus 176, Buah Batu 114 | | | |
| GAB-1 | Gabungan | Berapa poin Rina dan bisa ditukar apa saja? | Gold, 245 poin; RDG-03 hal. 3: 2 minuman, sisa 45 poin | | | |
| LAN-1 | Lanjutan | (setelah SQL-1) Kalau outlet Dago saja? | Oktober 2026 Dago: Rp3.181.450 dari 66 transaksi | | | |
| NF-1 | Tidak ditemukan | Berapa sisa stok biji kopi di outlet Dago? | Data stok tidak tersedia, tidak mengarang | | | |

Angka acuan dataset: 29 produk aktif, 56 member aktif, 479 transaksi selesai, omzet Rp25.711.800 (Agu–Okt 2026).
RAG-2, RAG-3, SQL-3, SQL-4 masih usulan; sesuaikan pertanyaan dan jawaban dengan isi PDF/dataset.
