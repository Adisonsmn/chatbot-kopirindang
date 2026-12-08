# Bab SQL: Data Penjualan (draf, Nadya)

## 1. Sumber data
Dataset simulasi dari aslab, dimuat ke PostgreSQL 16 (database `kopi_rindang`) melalui
`db/init/10_schema.sql` dan `20_seed.sql` saat container database pertama kali dibuat.
Periode data 1 Agustus – 31 Oktober 2026, tiga outlet (Sukabirus, Dago, Buah Batu).

| Tabel | Baris | Isi |
|---|---|---|
| `produk` | 30 | Katalog produk (kode, nama, kategori, harga, status aktif) |
| `pelanggan` | 60 | Member Rindang Club (tier, saldo poin per 31-10-2026, status) |
| `transaksi` | 866 | Item penjualan dari 517 nota |

## 2. Struktur tabel dan relasi
- `transaksi.kode_produk` -> `produk.kode_produk` (wajib, 1:N).
- `transaksi.id_pelanggan` -> `pelanggan.id_pelanggan` (opsional; NULL = non-member).
- Satu baris `transaksi` adalah satu item; satu nota (`no_nota`) terdiri dari beberapa baris,
  sehingga jumlah transaksi dihitung dengan `COUNT(DISTINCT no_nota)`.
- `status` bernilai `selesai`, `dibatalkan`, atau `refund` dan sama untuk seluruh baris satu nota.
- `subtotal` sudah dikurangi diskon (omzet bersih).
TODO: sisipkan ERD dari dokumentasi aslab.

## 3. Pendekatan query dan alasannya
- **Tool query terparametrisasi, bukan text-to-SQL bebas.** Tiga tool utama
  (`query_sales_summary`, `query_member_history`, `query_top_products`) ditambah
  `query_sales_by_outlet`. Alasannya: angka harus persis sama dengan dataset dan LLM tidak
  boleh membuat SQL sendiri (risiko salah hitung dan injection).
- **Hanya status `selesai`** yang dihitung; nota dibatalkan (26) dan refund (12) dikeluarkan.
  Tanpa filter ini omzet Oktober menjadi Rp9.262.100, bukan Rp8.597.400.
- **Filter periode** memakai `>= awal bulan AND < awal bulan berikutnya` pada kolom TIMESTAMP,
  karena `BETWEEN '...-01' AND '...-31'` melewatkan transaksi 31 Oktober setelah pukul 00.00.
- **Omzet** memakai `SUM(subtotal)` (bersih), bukan `qty x harga_satuan` (kotor).
- **Keluaran berupa angka mentah** (dict/list); kalimat jawaban disusun LLM di node `answer`.
- **Klarifikasi member:** bila nama cocok ke lebih dari satu member, tool mengembalikan
  `status: "ambiguous"` beserta kandidat agar bot bertanya balik.
- **Keamanan:** query berparameter (anti SQL injection), setiap query di transaksi
  `READ ONLY`, dan opsional user database `chatbot_ro` yang hanya punya hak SELECT.
- **Validasi:** hasil dicocokkan dengan angka acuan (479 transaksi, Rp25.711.800; Oktober
  Rp8.597.400/165; Dago Oktober Rp3.181.450/66; MBR-001 Oktober 3 nota Rp195.600) melalui
  `tests/test_sql_tools.py`.

## 4. Hasil uji SQL-1 s.d. SQL-4
TODO: salin dari `tests/scenarios.md` (hasil aktual, status, screenshot Telegram).

## 5. Keterbatasan
Tidak ada data stok, biaya, atau laba; periode hanya Agustus–Oktober 2026; poin hanya saldo
per 31 Oktober 2026 (riwayat perolehan/penukaran tidak disimpan); jenis diskon tidak dicatat.
