"""Conexión a PostgreSQL (psycopg2) con un pequeño pool de conexiones.

Misma firma que el proyecto original:
    ejecutar(query, params, fetchone=True/False, fetchall=True/False)
Los placeholders son %s (psycopg2) y los resultados son diccionarios.
"""
import os

import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import ThreadedConnectionPool
from dotenv import load_dotenv

# IMPORTANTE: cargar el .env ANTES de leer las variables de entorno.
load_dotenv()

# En Render basta con definir DATABASE_URL (Internal Database URL de la base).
DATABASE_URL = os.getenv("DATABASE_URL")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "1234"),
    "dbname": os.getenv("DB_NAME", "FeedBack"),
    "port": int(os.getenv("DB_PORT", "5432")),
}

_pool = None


def conectar():
    """Conexión simple (la usa init_db.py)."""
    if DATABASE_URL:
        return psycopg2.connect(DATABASE_URL)
    return psycopg2.connect(**DB_CONFIG)


def _get_pool():
    global _pool
    if _pool is None:
        if DATABASE_URL:
            _pool = ThreadedConnectionPool(1, 10, dsn=DATABASE_URL)
        else:
            _pool = ThreadedConnectionPool(1, 10, **DB_CONFIG)
    return _pool


def ejecutar(query, params=None, fetchone=False, fetchall=False):
    """Ejecuta una consulta y opcionalmente retorna resultados."""
    pool = _get_pool()
    conn = pool.getconn()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute(query, params)
        result = None
        if fetchone:
            result = cur.fetchone()
        elif fetchall:
            result = cur.fetchall()
        conn.commit()
        return result
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        pool.putconn(conn)
