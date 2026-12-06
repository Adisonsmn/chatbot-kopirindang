"""Memory percakapan per chat Telegram.

Default: MemorySaver (in-process, hilang saat restart) supaya mudah dites.
TODO (Anggota C): pakai PostgresSaver (langgraph-checkpoint-postgres) untuk deploy:

    from langgraph.checkpoint.postgres import PostgresSaver
    saver = PostgresSaver.from_conn_string(get_settings().psycopg_dsn)
    saver.setup()
"""

from langgraph.checkpoint.memory import MemorySaver


def get_checkpointer():
    return MemorySaver()
