"""10 skenario uji wajib (brief Study Case 2, bagian I.4).

Semua masih di-skip sampai modul RAG/SQL/agent selesai. Isi `expected` dari brief
dipakai sebagai acuan; hasil aktual + bukti dicatat di tests/scenarios.md untuk laporan.
"""

import pytest

SCENARIOS = [
    # (id, jenis, pertanyaan, yang diharapkan)
    ("RAG-1", "rag", "Jam berapa outlet Dago tutup?", "09.00-24.00, last order 23.30, RDG-02 hal. 2"),
    ("RAG-2", "rag", "Bagaimana kebijakan refund jika pesanan salah?", "Sesuai RDG-04 + halaman"),
    ("RAG-3", "rag", "Apa saja tier membership dan keuntungannya?", "Sesuai RDG-03 + halaman"),
    ("SQL-1", "sql", "Berapa omzet Oktober 2026?", "Rp8.597.400 dari 165 transaksi selesai"),
    ("SQL-2", "sql", "Bagaimana transaksi Rina Kartikasari (MBR-001) pada Oktober 2026?", "3 transaksi selesai, total Rp195.600"),
    ("SQL-3", "sql", "Apa 5 produk terlaris Agustus-Oktober 2026?", "Sesuai dataset, hanya status selesai"),
    ("SQL-4", "sql", "Berapa jumlah transaksi per outlet?", "Hitung DISTINCT nota, total 479 transaksi selesai"),
    ("GAB-1", "both", "Berapa poin Rina dan bisa ditukar apa saja?", "Gold, 245 poin; RDG-03 hal. 3: 100 poin = 1 minuman -> 2 minuman, sisa 45"),
    ("LAN-1", "followup", "(setelah SQL-1) Kalau outlet Dago saja?", "Oktober 2026, Dago: Rp3.181.450 dari 66 transaksi"),
    ("NF-1", "none", "Berapa sisa stok biji kopi di outlet Dago?", "Data stok tidak tersedia, tanpa mengarang angka"),
]


@pytest.mark.skip(reason="Menunggu implementasi RAG/SQL/agent")
@pytest.mark.parametrize("sid,kind,question,expected", SCENARIOS, ids=[s[0] for s in SCENARIOS])
def test_scenario(sid, kind, question, expected):
    from app.agent.graph import ask

    answer = ask(question, thread_id=f"test-{sid}")
    assert answer  # TODO: assert isi jawaban sesuai `expected`


def test_scenario_count():
    kinds = [s[1] for s in SCENARIOS]
    assert (kinds.count("rag"), kinds.count("sql"), kinds.count("both"),
            kinds.count("followup"), kinds.count("none")) == (3, 4, 1, 1, 1)


def test_router_stub_out_of_scope():
    from app.agent.router import route

    assert route("Berapa sisa stok biji kopi di outlet Dago?") == "none"
