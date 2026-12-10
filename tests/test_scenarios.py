"""10 skenario uji wajib (brief Study Case 2, bagian I.4).

test_scenario memanggil agent sungguhan (LLM Sumopod + PostgreSQL + pgvector), jadi
otomatis di-skip bila SUMOPOD_API_KEY kosong atau database belum menyala.
Hasil aktual + bukti dicatat di tests/scenarios.md untuk laporan.

Jalankan: pytest tests/test_scenarios.py -v
"""

import re
import uuid

import pytest

SCENARIOS = [
    # (id, jenis, pertanyaan, yang diharapkan)
    ("RAG-1", "rag", "Jam berapa outlet Dago tutup?", "09.00-24.00, last order 23.30, RDG-02 hal. 2"),
    ("RAG-2", "rag", "Bagaimana kebijakan refund jika pesanan salah?", "Sesuai RDG-04 hal. 3"),
    ("RAG-3", "rag", "Apa saja tier membership dan keuntungannya?", "Reguler, Silver, Gold sesuai RDG-03 hal. 2"),
    ("SQL-1", "sql", "Berapa omzet Oktober 2026?", "Rp8.597.400 dari 165 transaksi selesai"),
    ("SQL-2", "sql", "Bagaimana transaksi Rina Kartikasari (MBR-001) pada Oktober 2026?", "3 transaksi selesai, total Rp195.600"),
    ("SQL-3", "sql", "Apa 5 produk terlaris Agustus-Oktober 2026?", "Sesuai dataset, hanya status selesai"),
    ("SQL-4", "sql", "Berapa jumlah transaksi per outlet?", "Hitung DISTINCT nota, total 479 transaksi selesai"),
    ("GAB-1", "both", "Berapa poin Rina dan bisa ditukar apa saja?", "Gold, 245 poin; RDG-03 hal. 3: 100 poin = 1 minuman -> 2 minuman, sisa 45"),
    ("LAN-1", "followup", "(setelah SQL-1) Kalau outlet Dago saja?", "Oktober 2026, Dago: Rp3.181.450 dari 66 transaksi"),
    ("NF-1", "none", "Berapa sisa stok biji kopi di outlet Dago?", "Data stok tidak tersedia, tanpa mengarang angka"),
]

# Potongan yang wajib ada di jawaban (dibandingkan setelah dinormalisasi: huruf kecil,
# tanpa spasi/titik/koma, jadi "Rp8.597.400" == "rp 8597400" dan "hal. 2" == "hal2").
CHECKS = {
    "RAG-1": ["24.00", "23.30", "RDG-02", "hal. 2"],
    "RAG-2": ["RDG-04", "hal. 3"],
    "RAG-3": ["Reguler", "Silver", "Gold", "RDG-03"],
    "SQL-1": ["8.597.400", "165"],
    "SQL-2": ["195.600", "3"],
    "SQL-3": ["Kopi Susu Rindang", "129", "Cafe Latte", "Cappuccino", "Lemon Tea"],
    "SQL-4": ["Dago", "189", "Sukabirus", "176", "Buah Batu", "114", "479"],
    "GAB-1": ["Gold", "245", "RDG-03", "45"],  # + tidak boleh bilang Drip Bag (150 poin) tak bisa ditukar
    "LAN-1": ["3.181.450", "66"],
    "NF-1": ["tidak tersedia"],
}

FOLLOWUP_OF = {"LAN-1": "Berapa omzet Oktober 2026?"}


def _norm(s: str) -> str:
    return re.sub(r"[\s.,]", "", s.lower())


def _agent_ready() -> bool:
    from app.config import get_settings
    from app.sql.db import ping

    return bool(get_settings().sumopod_api_key) and ping()


@pytest.mark.parametrize("sid,kind,question,expected", SCENARIOS, ids=[s[0] for s in SCENARIOS])
def test_scenario(sid, kind, question, expected):
    if not _agent_ready():
        pytest.skip("Butuh SUMOPOD_API_KEY dan database yang menyala")
    from app.agent.graph import ask

    thread = f"test-{sid}-{uuid.uuid4()}"
    if sid in FOLLOWUP_OF:
        ask(FOLLOWUP_OF[sid], thread_id=thread)
        question = question.split(") ", 1)[-1]  # buang keterangan "(setelah SQL-1)"
    answer = ask(question, thread_id=thread)

    missing = [c for c in CHECKS[sid] if _norm(c) not in _norm(answer)]
    assert not missing, f"{sid}: tidak ada {missing} di jawaban:\n{answer}"
    if sid == "GAB-1":  # 245 >= 150, jadi Drip Bag tetap bisa ditukar
        assert not re.search(r"tidak (dapat|bisa) menukar\w* poin\w* (untuk|dengan) drip", answer.lower()), answer


def test_scenario_count():
    kinds = [s[1] for s in SCENARIOS]
    assert (kinds.count("rag"), kinds.count("sql"), kinds.count("both"),
            kinds.count("followup"), kinds.count("none")) == (3, 4, 1, 1, 1)
    assert set(CHECKS) == {s[0] for s in SCENARIOS}


def test_router_stub_out_of_scope():
    from app.agent.router import route

    assert route("Berapa sisa stok biji kopi di outlet Dago?") == "none"
