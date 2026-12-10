"""Memory percakapan per chat Telegram (thread_id = chat_id).

PostgresSaver menyimpan riwayat di PostgreSQL, jadi tidak hilang saat container
restart. Bila database tidak bisa dihubungi, jatuh ke MemorySaver (in-process).
"""

import logging

from langgraph.checkpoint.memory import MemorySaver

from app.config import get_settings

log = logging.getLogger(__name__)


def get_checkpointer():
    try:
        from langgraph.checkpoint.postgres import PostgresSaver
        from psycopg.rows import dict_row
        from psycopg_pool import ConnectionPool

        pool = ConnectionPool(
            get_settings().psycopg_dsn,
            min_size=1,
            max_size=5,
            kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
            open=True,
            timeout=10,
        )
        saver = PostgresSaver(pool)
        saver.setup()  # buat tabel checkpoint bila belum ada
        return saver
    except Exception:
        log.exception("PostgresSaver tidak tersedia, memakai MemorySaver (hilang saat restart)")
        return MemorySaver()
