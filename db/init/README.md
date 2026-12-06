# db/init

File `.sql` di folder ini dijalankan otomatis oleh container Postgres saat volume pertama kali dibuat (urut nama file).

- `00_extensions.sql`: aktifkan `pgvector`.
- Taruh schema & seed dari paket dataset di sini, misalnya `10_schema.sql` dan `20_seed.sql` (tabel `produk`, `pelanggan`, `transaksi`).

Kalau schema berubah, reset volume: `docker compose down -v && docker compose up -d`.
