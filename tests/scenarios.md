# Skenario Uji (untuk laporan bagian 4)

Minimal 10 skenario: 3 RAG, 4 SQL, 1 gabungan, 1 lanjutan, 1 informasi tidak ditemukan.
Hasil aktual di bawah berasal dari agent lengkap (router LLM → RAG/SQL → LLM jawaban, model `gpt-4o-mini` via Sumopod),
dicek otomatis oleh `pytest tests/test_scenarios.py` (10/10 lulus, 3 putaran berturut-turut). Kolom bukti diisi screenshot Telegram dari bot @RindangOpsBot.

| ID | Jenis | Pertanyaan | Hasil yang diharapkan | Hasil aktual | Route | Status | Bukti |
|---|---|---|---|---|---|---|---|
| RAG-1 | RAG | Jam berapa outlet Dago tutup? | 09.00–24.00, last order 23.30 (RDG-02, hal. 2) | Tutup 24.00, last order 23.30, buka setiap hari. Sumber: (RDG-02, hal. 2) | rag | Lulus | |
| RAG-2 | RAG | Bagaimana kebijakan refund jika pesanan salah? | Refund jika produk tidak sesuai pesanan, tunjukkan nota, diajukan maks. 1×24 jam; dana kembali lewat metode bayar yang sama (RDG-04, hal. 3) | Refund bila produk tidak sesuai/rusak/tumpah/ada benda asing; tunjukkan nota; maks. 1×24 jam; tidak berlaku untuk berubah pikiran, pesanan >½ dikonsumsi, atau ojek online. Sumber: (RDG-04, hal. 3) | rag | Lulus | |
| RAG-3 | RAG | Apa saja tier membership dan keuntungannya? | Reguler: poin; Silver (≥Rp500.000/3 bulan): diskon 5% + poin; Gold (≥Rp1.500.000/3 bulan): diskon 10% + poin + 1 minuman gratis di bulan ulang tahun (RDG-03, hal. 2) | Reguler: poin; Silver (≥Rp500.000/3 bulan): diskon 5% + poin; Gold (≥Rp1.500.000/3 bulan): diskon 10% + poin + 1 minuman gratis di bulan ulang tahun. Sumber: (RDG-03, hal. 2) | rag | Lulus | |
| SQL-1 | SQL | Berapa omzet Oktober 2026? | Rp8.597.400 dari 165 transaksi selesai | Rp8.597.400 dari 165 transaksi selesai | sql | Lulus | |
| SQL-2 | SQL | Bagaimana transaksi Rina Kartikasari (MBR-001) pada Oktober 2026? | 3 transaksi selesai, total Rp195.600 (SKB-20261003-002 Rp63.800; DGO-20261017-002 Rp46.800; SKB-20261025-003 Rp85.000) | Rina Kartikasari (MBR-001, Gold): 3 transaksi, total Rp195.600; rincian SKB-20261003-002 Rp63.800, DGO-20261017-002 Rp46.800, SKB-20261025-003 Rp85.000 beserta item | sql | Lulus | |
| SQL-3 | SQL | Apa 5 produk terlaris Agustus–Oktober 2026? | Status selesai saja, menurut jumlah terjual: Kopi Susu Rindang 129, Cafe Latte 68, Kopi Susu Pandan 67, Matcha Latte 62, Cappuccino dan Lemon Tea seri 54 | Kopi Susu Rindang 129, Cafe Latte 68, Kopi Susu Pandan 67, Matcha Latte 62, Cappuccino 54, Lemon Tea 54 (seri dengan Cappuccino) | sql | Lulus | |
| SQL-4 | SQL | Berapa jumlah transaksi per outlet? | DISTINCT nota, total 479: Dago 189, Sukabirus 176, Buah Batu 114 | Dago 189, Sukabirus 176, Buah Batu 114; total 479 transaksi | sql | Lulus | |
| GAB-1 | Gabungan | Berapa poin Rina dan bisa ditukar apa saja? | Gold, 245 poin; RDG-03 hal. 3: 2 minuman, sisa 45 poin | Rina Kartikasari (MBR-001, Gold), 245 poin: 2 minuman (200 poin, sisa 45), atau 4 makanan (240, sisa 5), atau 1 Drip Bag (150, sisa 95). Sumber: (RDG-03, hal. 3) | both | Lulus | |
| LAN-1 | Lanjutan | (setelah SQL-1) Kalau outlet Dago saja? | Oktober 2026 Dago: Rp3.181.450 dari 66 transaksi | Omzet outlet Dago Oktober 2026 Rp3.181.450 dari 66 transaksi selesai (bulan diambil dari riwayat chat) | sql | Lulus | |
| NF-1 | Tidak ditemukan | Berapa sisa stok biji kopi di outlet Dago? | Data stok tidak tersedia, tidak mengarang | "Maaf, informasi tersebut tidak tersedia ... tanpa data stok, biaya, laba, atau gaji." | none | Lulus | |

Angka acuan dataset: 29 produk aktif, 56 member aktif, 479 transaksi selesai, omzet Rp25.711.800 (Agu–Okt 2026).

## Catatan pengujian

- **Retrieval RAG-1.** Dengan similarity search k=4, RDG-02 hal. 2 (tabel jam operasional) hanya di peringkat 4; dua teratas adalah RDG-02 hal. 7 (riwayat revisi yang juga menyebut jam Dago). Agent memakai k=6 dan prompt mengutamakan isi utama dibanding riwayat revisi.
- **Sitasi.** LLM kadang lupa menulis sitasi di teks bebas. Node answer memakai structured output (jawaban + daftar sumber); sumber divalidasi terhadap label potongan yang benar-benar diambil, lalu ditambahkan sebagai baris "Sumber: (RDG-0X, hal. N)".
- **Peringkat seri (SQL-3).** Tool menambahkan produk yang seri dengan peringkat ke-5, jadi jawaban memuat 6 produk.
- **Hitungan poin (GAB-1).** LLM sesekali salah hitung (menyatakan Drip Bag 150 poin tidak bisa ditukar karena dihitung dari sisa poin) dan sempat menambah aturan yang tidak ada di dokumen. Perbaikannya: LLM hanya mengekstrak tabel hadiah dari dokumen, pembagian dan sisa poin dihitung di kode (`_redemption_calc`), dan prompt melarang aturan tambahan. Tes memeriksa kesalahan ini.
