"""Tool SQL untuk agent (Modul B, Nadya).

Dipanggil node `sql` di app/agent/graph.py. Semua fungsi mengembalikan dict /
list of dict berisi ANGKA MENTAH (bukan teks jadi); LLM yang menyusun kalimat.

Aturan yang dijaga di file ini:
  * hanya transaksi berstatus selesai yang dihitung (dibatalkan/refund diabaikan)
  * jumlah transaksi = COUNT(DISTINCT nota), bukan jumlah baris
  * nilai dari user selalu lewat parameter (tidak ada string concat -> aman dari SQL injection)
  * setiap query berjalan di transaksi READ ONLY
"""
from __future__ import annotations

import re
from datetime import date, datetime
from functools import lru_cache
from decimal import Decimal
from typing import Any

from sqlalchemy import bindparam, text

from app.config import get_settings
from app.sql.db import get_engine

# ============================================================================
# SKEMA (sesuai db/init/10_schema.sql dari aslab, dokumen "Dokumentasi Data Dummy SQL")
# Satu baris `transaksi` = satu item dalam satu nota; satu nota = beberapa baris.
# Konstanta tetap dari kode, bukan input user, jadi aman dipakai di f-string.
# ============================================================================
T_TX, T_PROD, T_MEM = "transaksi", "produk", "pelanggan"

TX_NOTA = "no_nota"
TX_DATE = "waktu_transaksi"   # TIMESTAMP -> filter pakai >= awal AND < awal bulan berikutnya
TX_OUTLET = "outlet"          # Sukabirus | Dago | Buah Batu
TX_STATUS = "status"          # selesai | dibatalkan | refund
TX_MEMBER = "id_pelanggan"    # NULL = non-member
TX_PROD = "kode_produk"
TX_QTY = "qty"
TX_AMOUNT = "subtotal"        # sudah dikurangi diskon (= omzet bersih)

PROD_ID, PROD_NAME = "kode_produk", "nama_produk"
MEM_ID, MEM_NAME = "id_pelanggan", "nama"

STATUS_DONE = ("selesai",)    # hanya ini yang dihitung sebagai penjualan
DEFAULT_YEAR = 2026           # data simulasi: 1 Agustus - 31 Oktober 2026
# ============================================================================

_MONTHS = {
    "januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6,
    "juli": 7, "agustus": 8, "september": 9, "oktober": 10, "november": 11,
    "desember": 12,
    "january": 1, "february": 2, "march": 3, "may": 5, "june": 6, "july": 7,
    "august": 8, "october": 10, "december": 12,
}


# ----------------------------------------------------------------- koneksi --
@lru_cache  # satu engine (dan pool koneksi) saja, bukan engine baru tiap query
def _engine():
    """Engine bersama dari app.sql.db. Bila nanti ada user read-only (lihat
    db/readonly_user.sql) dan settings.postgres_ro_user diisi, pakai itu."""
    s = get_settings()
    ro_user = getattr(s, "postgres_ro_user", "")
    if ro_user:
        from sqlalchemy import create_engine
        url = (f"postgresql+psycopg://{ro_user}:{getattr(s, 'postgres_ro_password', '')}"
               f"@{s.postgres_host}:{s.postgres_port}/{s.postgres_db}")
        return create_engine(url, pool_pre_ping=True)
    return get_engine()


def _run(sql: str, params: dict[str, Any] | None = None) -> list[dict]:
    params = params or {}
    stmt = text(sql)
    if "statuses" in params:
        stmt = stmt.bindparams(bindparam("statuses", expanding=True))
    with _engine().connect() as conn:
        conn.execute(text("SET TRANSACTION READ ONLY"))  # tolak INSERT/UPDATE/DELETE
        rows = conn.execute(stmt, params).mappings().all()
    return [_clean(dict(r)) for r in rows]


def _clean(row: dict) -> dict:
    out = {}
    for k, v in row.items():
        if isinstance(v, Decimal):
            v = int(v) if v == v.to_integral_value() else float(v)
        elif isinstance(v, (date, datetime)):
            v = v.isoformat()
        out[k] = v
    return out


# ------------------------------------------------------------------ helper --
def parse_period(month: str | int | None) -> tuple[date, date] | None:
    """'2026-10', '10', 'Oktober', 'oktober 2026' -> (awal, akhir_eksklusif). None = semua."""
    if month is None or str(month).strip() == "":
        return None
    s = str(month).strip().lower()
    year, mon = DEFAULT_YEAR, None
    if m := re.fullmatch(r"(\d{4})-(\d{1,2})", s):
        year, mon = int(m[1]), int(m[2])
    elif m := re.fullmatch(r"(\d{1,2})", s):
        mon = int(m[1])
    elif m := re.fullmatch(r"([a-z]+)(?:\s+(\d{4}))?", s):
        mon = _MONTHS.get(m[1])
        if m[2]:
            year = int(m[2])
    if not mon or not 1 <= mon <= 12:
        raise ValueError(f"Bulan tidak dikenali: {month!r}")
    start = date(year, mon, 1)
    end = date(year + (mon == 12), mon % 12 + 1, 1)
    return start, end


def _where(period, outlet, alias="t") -> tuple[str, dict[str, Any]]:
    clauses = [f"LOWER({alias}.{TX_STATUS}) IN :statuses"]
    params: dict[str, Any] = {"statuses": list(STATUS_DONE)}
    if period:
        clauses += [f"{alias}.{TX_DATE} >= :p_start", f"{alias}.{TX_DATE} < :p_end"]
        params |= {"p_start": period[0], "p_end": period[1]}
    if outlet:
        clauses.append(f"{alias}.{TX_OUTLET} ILIKE :outlet")
        params["outlet"] = f"%{outlet.strip()}%"
    return " AND ".join(clauses), params


def _label(period) -> str | None:
    return period[0].strftime("%Y-%m") if period else None


def _outlets() -> list[str]:
    return [r["o"] for r in _run(f"SELECT DISTINCT {TX_OUTLET} AS o FROM {T_TX} ORDER BY 1")]


# ------------------------------------------------------------------- tools --
def query_sales_summary(month: str | None = None, outlet: str | None = None) -> dict:
    """Rekap omzet & jumlah transaksi (nota unik) berstatus selesai, opsional per bulan / outlet."""
    try:
        period = parse_period(month)
    except ValueError as e:
        return {"error": str(e)}
    where, params = _where(period, outlet)
    row = _run(
        f"""SELECT COALESCE(SUM(t.{TX_AMOUNT}), 0) AS omzet,
                   COUNT(DISTINCT t.{TX_NOTA})     AS jumlah_transaksi
            FROM {T_TX} t WHERE {where}""",
        params,
    )[0]
    result = {"bulan": _label(period), "outlet": outlet, **row}
    if row["jumlah_transaksi"] == 0:
        result["catatan"] = "Tidak ada transaksi selesai untuk filter ini."
        result["outlet_tersedia"] = _outlets()
    return result


def query_member_history(member: str, month: str | None = None) -> dict:
    """Riwayat transaksi member (ID seperti MBR-001, atau nama).

    status: "ok" | "ambiguous" (nama cocok >1 member -> bot minta klarifikasi) | "not_found"
    Hasil "ok" memuat tier dan saldo poin (per 31 Okt 2026) serta item per nota.
    """
    try:
        period = parse_period(month)
    except ValueError as e:
        return {"status": "error", "error": str(e)}

    key = (member or "").strip()
    if not key:
        return {"status": "not_found", "member": member}

    if m := re.fullmatch(r"(?i)MBR-?(\d+)", key):
        cond, p = f"UPPER(c.{MEM_ID}) = :key", {"key": f"MBR-{m[1]}".upper()}
    else:
        cond, p = f"c.{MEM_NAME} ILIKE :key", {"key": f"%{key}%"}
    found = _run(
        f"""SELECT c.{MEM_ID} AS id, c.{MEM_NAME} AS nama, c.tier, c.poin, c.status
            FROM {T_MEM} c WHERE {cond} ORDER BY c.{MEM_ID} LIMIT 10""",
        p,
    )
    if not found:
        return {"status": "not_found", "member": member}
    if len(found) > 1:
        return {"status": "ambiguous", "member": member, "kandidat": found}

    who = found[0]
    where, params = _where(period, None)
    params["member_id"] = who["id"]
    rows = _run(
        f"""SELECT t.{TX_NOTA} AS nota, t.{TX_DATE} AS waktu, t.{TX_OUTLET} AS outlet,
                   p.{PROD_NAME} AS produk, t.{TX_QTY} AS qty, t.{TX_AMOUNT} AS subtotal
            FROM {T_TX} t JOIN {T_PROD} p ON p.{PROD_ID} = t.{TX_PROD}
            WHERE {where} AND t.{TX_MEMBER} = :member_id
            ORDER BY t.{TX_DATE}, t.{TX_NOTA}, t.id_baris""",
        params,
    )
    nota: dict[str, dict] = {}
    for r in rows:  # satu nota = banyak baris -> kelompokkan
        n = nota.setdefault(r["nota"], {"nota": r["nota"], "waktu": r["waktu"],
                                        "outlet": r["outlet"], "total": 0, "item": []})
        n["total"] += r["subtotal"]
        n["item"].append({"produk": r["produk"], "qty": r["qty"], "subtotal": r["subtotal"]})
    transaksi = list(nota.values())
    return {
        "status": "ok",
        "member": who,
        "bulan": _label(period),
        "jumlah_transaksi": len(transaksi),
        "total_belanja": sum(n["total"] for n in transaksi),
        "transaksi": transaksi,
    }


def query_top_products(month: str | None = None, outlet: str | None = None,
                       limit: int = 5) -> list[dict]:
    """Produk terlaris menurut jumlah item terjual (tie-break: omzet)."""
    try:
        period = parse_period(month)
    except ValueError as e:
        return [{"error": str(e)}]
    where, params = _where(period, outlet)
    params["limit"] = max(1, min(int(limit or 5), 50))
    return _run(
        f"""SELECT p.{PROD_ID} AS kode_produk, p.{PROD_NAME} AS produk,
                   SUM(t.{TX_QTY})    AS jumlah_terjual,
                   SUM(t.{TX_AMOUNT}) AS omzet
            FROM {T_TX} t JOIN {T_PROD} p ON p.{PROD_ID} = t.{TX_PROD}
            WHERE {where}
            GROUP BY p.{PROD_ID}, p.{PROD_NAME}
            ORDER BY jumlah_terjual DESC, omzet DESC
            LIMIT :limit""",
        params,
    )


def query_sales_by_outlet(month: str | None = None) -> list[dict] | dict:
    """Jumlah transaksi (nota unik) dan omzet per outlet -- untuk skenario SQL-4."""
    try:
        period = parse_period(month)
    except ValueError as e:
        return {"error": str(e)}
    where, params = _where(period, None)
    return _run(
        f"""SELECT t.{TX_OUTLET} AS outlet,
                   COUNT(DISTINCT t.{TX_NOTA}) AS jumlah_transaksi,
                   COALESCE(SUM(t.{TX_AMOUNT}), 0) AS omzet
            FROM {T_TX} t WHERE {where}
            GROUP BY t.{TX_OUTLET} ORDER BY jumlah_transaksi DESC""",
        params,
    )
