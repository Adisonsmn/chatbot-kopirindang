"""Tool SQL untuk agent.

Aturan bisnis dari brief yang WAJIB dipatuhi semua query:
- Jumlah transaksi dihitung dari nomor nota (COUNT DISTINCT), bukan jumlah baris.
- Transaksi berstatus dibatalkan & refund TIDAK dihitung sebagai penjualan.
- Periode data: 1 Agustus - 31 Oktober 2026. Tidak ada data stok, biaya, atau laba.

Angka acuan untuk validasi: 29 produk aktif, 56 member aktif,
479 transaksi selesai, omzet Rp25.711.800 (Agu-Okt 2026).

TODO (Anggota B): pilih pendekatan (tool query terparametrisasi, text-to-SQL
read-only, atau gabungan) dan implementasikan. Pastikan koneksi read-only.
"""


def query_sales_summary(month: str | None = None, outlet: str | None = None) -> dict:
    """Rekap omzet & jumlah transaksi, opsional difilter bulan (YYYY-MM) / outlet."""
    raise NotImplementedError


def query_member_history(member: str, month: str | None = None) -> dict:
    """Riwayat transaksi member berdasarkan nama atau ID (mis. MBR-001)."""
    raise NotImplementedError


def query_top_products(month: str | None = None, outlet: str | None = None, limit: int = 5) -> list[dict]:
    """Produk terlaris."""
    raise NotImplementedError
