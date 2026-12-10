"""Pembungkus tool SQL (modul B) supaya bisa dipanggil LLM lewat tool calling."""

from typing import Optional

from langchain_core.tools import tool

from app.sql import tools as sql

MAX_NOTA = 10  # riwayat member yang lebih panjang diringkas


@tool
def rekap_penjualan(bulan: Optional[str] = None, outlet: Optional[str] = None) -> dict:
    """Omzet dan jumlah transaksi (nota unik, status selesai). Filter opsional:
    bulan (YYYY-MM, kosong = seluruh periode Agu-Okt 2026) dan outlet (Sukabirus, Dago, Buah Batu)."""
    return sql.query_sales_summary(bulan, outlet)


@tool
def penjualan_per_outlet(bulan: Optional[str] = None) -> dict:
    """Jumlah transaksi (nota unik) dan omzet setiap outlet, status selesai, beserta totalnya.
    bulan (YYYY-MM) opsional; kosong = seluruh periode."""
    rows = sql.query_sales_by_outlet(bulan)
    if isinstance(rows, dict):  # error
        return rows
    return {
        "bulan": bulan,
        "per_outlet": rows,
        "total_transaksi": sum(r["jumlah_transaksi"] for r in rows),
        "total_omzet": sum(r["omzet"] for r in rows),
    }


@tool
def riwayat_member(member: str, bulan: Optional[str] = None) -> dict:
    """Data member (tier, saldo poin per 31 Okt 2026) dan riwayat transaksinya.
    member = ID (mis. MBR-001) atau nama. bulan (YYYY-MM) opsional.
    status "ambiguous" berarti nama cocok ke beberapa member (lihat kandidat)."""
    result = sql.query_member_history(member, bulan)
    tx = result.get("transaksi") or []
    if len(tx) > MAX_NOTA:  # ringkas supaya konteks LLM tidak kebanjiran baris
        result["transaksi"] = [{k: n[k] for k in ("nota", "waktu", "outlet", "total")}
                               for n in tx[-MAX_NOTA:]]
        result["catatan"] = (f"Hanya {MAX_NOTA} nota terakhir yang ditampilkan (tanpa rincian item) "
                             f"dari {len(tx)} nota; jumlah_transaksi dan total_belanja tetap untuk semuanya.")
    return result


@tool
def produk_terlaris(bulan: Optional[str] = None, outlet: Optional[str] = None, jumlah: int = 5) -> dict:
    """Produk terlaris menurut jumlah item terjual (status selesai).
    bulan (YYYY-MM) dan outlet opsional; jumlah = banyaknya peringkat (default 5).
    Produk yang seri dengan peringkat terakhir ikut ditampilkan; semuanya wajib disebut."""
    rows = sql.query_top_products(bulan, outlet, jumlah + 5)
    if not rows or "error" in rows[0]:
        return {"error": rows[0]["error"]} if rows else {"produk": []}
    if len(rows) > jumlah:
        batas = rows[jumlah - 1]["jumlah_terjual"]
        rows = [r for i, r in enumerate(rows) if i < jumlah or r["jumlah_terjual"] == batas]
    # peringkat kompetisi: nilai sama = peringkat sama (1, 2, 2, 4, ...)
    for i, r in enumerate(rows):
        same = i and r["jumlah_terjual"] == rows[i - 1]["jumlah_terjual"]
        r["peringkat"] = rows[i - 1]["peringkat"] if same else i + 1
    result = {"bulan": bulan, "outlet": outlet, "produk": rows}
    seri = [r["produk"] for r in rows if sum(x["peringkat"] == r["peringkat"] for x in rows) > 1]
    if seri:
        result["catatan"] = (f"Seri: {', '.join(seri)} memiliki jumlah terjual yang sama; "
                             f"tampilkan semuanya ({len(rows)} produk).")
    return result


SQL_TOOLS = [rekap_penjualan, penjualan_per_outlet, riwayat_member, produk_terlaris]
TOOLS_BY_NAME = {t.name: t for t in SQL_TOOLS}
