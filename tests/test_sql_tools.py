"""Tes modul SQL terhadap angka acuan brief & dokumentasi data aslab.
Jalankan: pytest tests/test_sql_tools.py -v
Bagian yang butuh database otomatis di-skip kalau DB belum menyala."""
import pytest
from datetime import date
from sqlalchemy.exc import SQLAlchemyError

from app.sql import tools
from app.sql.db import ping


# ---------- tidak butuh database ----------
@pytest.mark.parametrize("raw,expected", [
    ("2026-10", (date(2026, 10, 1), date(2026, 11, 1))),
    ("Oktober", (date(2026, 10, 1), date(2026, 11, 1))),
    ("oktober 2026", (date(2026, 10, 1), date(2026, 11, 1))),
    ("8", (date(2026, 8, 1), date(2026, 9, 1))),
    ("2026-12", (date(2026, 12, 1), date(2027, 1, 1))),
    (None, None),
])
def test_parse_period(raw, expected):
    assert tools.parse_period(raw) == expected


def test_parse_period_invalid():
    with pytest.raises(ValueError):
        tools.parse_period("bulan ngawur")


# ---------- butuh database ----------
needs_db = pytest.mark.skipif(not ping(), reason="Database belum menyala")


def _n(sql):
    return tools._run(sql)[0]["n"]


@needs_db
def test_row_counts():
    assert _n(f"SELECT COUNT(*) AS n FROM {tools.T_PROD}") == 30
    assert _n(f"SELECT COUNT(*) AS n FROM {tools.T_MEM}") == 60
    assert _n(f"SELECT COUNT(*) AS n FROM {tools.T_TX}") == 866


@needs_db
def test_active_counts():
    assert _n(f"SELECT COUNT(*) AS n FROM {tools.T_PROD} WHERE status_aktif") == 29
    assert _n(f"SELECT COUNT(*) AS n FROM {tools.T_MEM} WHERE status = 'aktif'") == 56


@needs_db
def test_total_selesai():
    r = tools.query_sales_summary()
    assert r["jumlah_transaksi"] == 479
    assert r["omzet"] == 25_711_800


@needs_db
@pytest.mark.parametrize("bulan,nota,omzet", [
    ("2026-08", 164, 9_103_650),
    ("2026-09", 150, 8_010_750),
    ("2026-10", 165, 8_597_400),
])
def test_per_bulan(bulan, nota, omzet):
    r = tools.query_sales_summary(bulan)
    assert (r["jumlah_transaksi"], r["omzet"]) == (nota, omzet)


@needs_db
def test_dago_oktober():
    r = tools.query_sales_summary("Oktober", "Dago")
    assert (r["omzet"], r["jumlah_transaksi"]) == (3_181_450, 66)


@needs_db
def test_per_outlet_oktober():
    rows = {r["outlet"]: r for r in tools.query_sales_by_outlet("2026-10")}
    assert (rows["Sukabirus"]["jumlah_transaksi"], rows["Sukabirus"]["omzet"]) == (62, 3_212_450)
    assert (rows["Dago"]["jumlah_transaksi"], rows["Dago"]["omzet"]) == (66, 3_181_450)
    assert (rows["Buah Batu"]["jumlah_transaksi"], rows["Buah Batu"]["omzet"]) == (37, 2_203_500)


@needs_db
def test_per_outlet_total():
    rows = {r["outlet"]: r["jumlah_transaksi"] for r in tools.query_sales_by_outlet()}
    assert rows == {"Dago": 189, "Sukabirus": 176, "Buah Batu": 114}
    assert sum(rows.values()) == 479


@needs_db
def test_outlet_tidak_dikenal_memberi_saran():
    r = tools.query_sales_summary("2026-10", "Lembang")
    assert r["jumlah_transaksi"] == 0 and "Dago" in r["outlet_tersedia"]


@needs_db
def test_rina_oktober():
    r = tools.query_member_history("MBR-001", "oktober")
    assert r["status"] == "ok"
    assert r["member"]["tier"] == "Gold" and r["member"]["poin"] == 245
    assert r["jumlah_transaksi"] == 3
    assert r["total_belanja"] == 195_600
    assert sum(len(n["item"]) for n in r["transaksi"]) == 5  # 5 baris, 3 nota


@needs_db
def test_member_by_name():
    r = tools.query_member_history("Rina Kartikasari", "oktober")
    assert r["status"] == "ok" and r["member"]["id"] == "MBR-001"


@needs_db
def test_member_ambiguous_returns_candidates():
    r = tools.query_member_history("a")  # huruf 'a' ada di banyak nama
    assert r["status"] == "ambiguous" and len(r["kandidat"]) > 1


@needs_db
def test_member_not_found_and_injection_safe():
    r = tools.query_member_history("x'; DROP TABLE transaksi;--")
    assert r["status"] == "not_found"
    assert _n(f"SELECT COUNT(*) AS n FROM {tools.T_TX}") == 866


@needs_db
def test_top_products_oktober():
    rows = tools.query_top_products("2026-10", None, 5)
    assert [(r["produk"], r["jumlah_terjual"]) for r in rows] == [
        ("Kopi Susu Rindang", 40), ("Kopi Pandan Kelapa", 32), ("Cafe Latte", 26),
        ("Kopi Susu Pandan", 24), ("Lemon Tea", 22),
    ]


@needs_db
def test_top_products_agu_okt_limit():
    assert len(tools.query_top_products(None, None, 5)) == 5


@needs_db
def test_bad_month_returns_error_not_crash():
    assert "error" in tools.query_sales_summary("bulan ngawur")


@needs_db
def test_cannot_write():
    with pytest.raises(SQLAlchemyError):
        tools._run(f"DELETE FROM {tools.T_TX}")
