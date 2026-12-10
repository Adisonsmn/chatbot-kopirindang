"""Command bot Telegram: satu sumber untuk menu (setMyCommands) dan balasannya."""

DESCRIPTION = (
    "Asisten internal karyawan Kopi Rindang: tanya SOP, promo, membership, dan rekap penjualan."
)
SHORT_DESCRIPTION = "Asisten internal Kopi Rindang: SOP, promo, membership, rekap penjualan."

# (command, deskripsi di menu Telegram)
COMMANDS = [
    ("start", "Mulai percakapan dan lihat apa yang bisa ditanyakan"),
    ("bantuan", "Cara bertanya dan topik yang tersedia"),
    ("contoh", "Contoh pertanyaan SOP, promo, dan data penjualan"),
    ("reset", "Hapus konteks percakapan dan mulai topik baru"),
]

START = (
    "Halo! Saya asisten Kopi Rindang.\n\n"
    "Saya bisa menjawab pertanyaan tentang SOP outlet, katalog produk, membership & promo, "
    "pembayaran & refund, serta rekap penjualan Agustus-Oktober 2026.\n\n"
    "Ketik /contoh untuk contoh pertanyaan, atau /bantuan untuk panduan."
)

BANTUAN = (
    "Cara memakai bot:\n"
    "- Tulis pertanyaan biasa, mis. \"Jam berapa outlet Dago tutup?\"\n"
    "- Pertanyaan lanjutan boleh singkat, mis. \"Kalau outlet Dago saja?\" (bot ingat konteks chat).\n"
    "- Ketik /reset bila ingin ganti topik dari awal.\n\n"
    "Sumber jawaban:\n"
    "- 5 dokumen internal RDG-01 s.d. RDG-05 (jawaban menyebut kode dokumen dan halaman).\n"
    "- Data penjualan 1 Agustus - 31 Oktober 2026 (hanya transaksi berstatus selesai).\n\n"
    "Tidak tersedia: data stok, biaya, laba, dan gaji."
)

CONTOH = (
    "Contoh pertanyaan:\n"
    "- Jam berapa outlet Dago tutup?\n"
    "- Bagaimana kebijakan refund jika pesanan salah?\n"
    "- Apa saja tier membership dan keuntungannya?\n"
    "- Berapa omzet Oktober 2026?\n"
    "- Bagaimana transaksi MBR-001 pada Oktober 2026?\n"
    "- Apa 5 produk terlaris Agustus-Oktober 2026?\n"
    "- Berapa jumlah transaksi per outlet?\n"
    "- Berapa poin Rina dan bisa ditukar apa saja?"
)

RESET_DONE = "Percakapan direset. Silakan mulai pertanyaan baru."


def parse_command(text: str) -> str | None:
    """'/reset@RindangOpsBot extra' -> 'reset'; teks biasa -> None."""
    if not text.startswith("/"):
        return None
    return text[1:].split(maxsplit=1)[0].split("@", 1)[0].lower() if len(text) > 1 else None
