-- OPSIONAL: user read-only khusus bot (nama role sama dengan yang disarankan aslab).
-- Tidak otomatis jalan (bukan di db/init karena db/init/*.sql di-gitignore). Jalankan manual
-- setelah schema + seed termuat:
--   docker compose exec -T db psql -U kopi -d kopi_rindang < db\readonly_user.sql
-- Ganti password placeholder; jangan commit password asli.
-- Agar dipakai app: tambahkan field postgres_ro_user & postgres_ro_password di app/config.py
-- dan isi nilainya di .env (tools.py otomatis memakainya bila ada).
DO $$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'chatbot_ro') THEN
    CREATE ROLE chatbot_ro LOGIN PASSWORD 'ganti_password_ini';
  END IF;
END $$;

GRANT CONNECT ON DATABASE kopi_rindang TO chatbot_ro;
GRANT USAGE ON SCHEMA public TO chatbot_ro;
GRANT SELECT ON produk, pelanggan, transaksi TO chatbot_ro;
