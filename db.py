import logging
import sqlite3
from typing import Any

from flask import Flask, current_app, g

logger = logging.getLogger(__name__)


class DatabaseIntegrityError(Exception):
    """Erro de integridade unificado entre SQLite e MySQL."""


class UnifiedCursor:
    def __init__(self, cursor: Any, backend: str, dictionary: bool = False) -> None:
        self._cursor = cursor
        self._backend = backend
        self._dictionary = dictionary

    def execute(self, query: str, params: tuple[Any, ...] | list[Any] | None = None) -> "UnifiedCursor":
        sql = query
        if self._backend == "sqlite":
            sql = query.replace("%s", "?")
        try:
            if params is not None:
                self._cursor.execute(sql, params)
            else:
                self._cursor.execute(sql)
        except sqlite3.IntegrityError as exc:
            raise DatabaseIntegrityError(str(exc)) from exc
        except Exception as exc:
            if exc.__class__.__name__ == "IntegrityError":
                raise DatabaseIntegrityError(str(exc)) from exc
            raise
        return self

    def fetchone(self) -> dict[str, Any] | tuple[Any, ...] | None:
        row = self._cursor.fetchone()
        if row is None:
            return None
        if self._backend == "sqlite" and self._dictionary:
            return dict(row)
        return row

    def fetchall(self) -> list[dict[str, Any]] | list[tuple[Any, ...]]:
        rows = self._cursor.fetchall()
        if self._backend == "sqlite" and self._dictionary:
            return [dict(r) for r in rows]
        return rows

    @property
    def lastrowid(self) -> int:
        return self._cursor.lastrowid

    @property
    def rowcount(self) -> int:
        return self._cursor.rowcount

    def close(self) -> None:
        self._cursor.close()


class UnifiedConnection:
    def __init__(self, conn: Any, backend: str, persistent: bool = False) -> None:
        self._conn = conn
        self._backend = backend
        self._persistent = persistent

    def cursor(self, dictionary: bool = False) -> UnifiedCursor:
        if self._backend == "sqlite":
            cur = self._conn.cursor()
            return UnifiedCursor(cur, self._backend, dictionary=dictionary)
        cur = self._conn.cursor(dictionary=dictionary)
        return UnifiedCursor(cur, self._backend, dictionary=dictionary)

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        if not self._persistent:
            self._conn.close()

    def force_close(self) -> None:
        self._conn.close()


def create_connection(app: Flask | None = None) -> UnifiedConnection:
    cfg = app.config if app is not None else current_app.config
    backend = cfg.get("DB_BACKEND", "sqlite").lower()

    if backend == "sqlite":
        db_path = cfg.get("DB_PATH", ":memory:")
        if db_path == ":memory:" and app is not None:
            shared = app.extensions.get("sqlite_memory_conn")
            if shared is not None:
                return shared
        raw_conn = sqlite3.connect(db_path, check_same_thread=False)
        raw_conn.row_factory = sqlite3.Row
        raw_conn.execute("PRAGMA foreign_keys = ON")
        persistent = db_path == ":memory:"
        wrapped = UnifiedConnection(raw_conn, "sqlite", persistent=persistent)
        if persistent and app is not None:
            app.extensions["sqlite_memory_conn"] = wrapped
        return wrapped

    import mysql.connector

    raw_conn = mysql.connector.connect(
        host=cfg.get("DB_HOST", "localhost"),
        port=int(cfg.get("DB_PORT", 3306)),
        user=cfg.get("DB_USER", "root"),
        password=cfg.get("DB_PASSWORD", ""),
        database=cfg.get("DB_NAME", "organizador_estudos"),
        autocommit=False,
    )
    return UnifiedConnection(raw_conn, "mysql", persistent=False)


def get_db() -> UnifiedConnection:
    if "db" not in g:
        g.db = create_connection(current_app)
    return g.db


def close_db(_exc: BaseException | None = None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(app: Flask) -> None:
    """Executa migracao idempotente (CREATE TABLE IF NOT EXISTS) sem sobrescrever dados."""
    backend = app.config.get("DB_BACKEND", "sqlite").lower()
    conn = create_connection(app)
    cursor = conn.cursor()
    try:
        if backend == "sqlite":
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    senha TEXT NOT NULL,
                    tipo TEXT NOT NULL DEFAULT 'aluno' CHECK (tipo IN ('aluno', 'admin')),
                    aceite_lgpd INTEGER NOT NULL DEFAULT 0,
                    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_usuarios_email ON usuarios (email)")
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS planos_estudo (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER NOT NULL,
                    materia TEXT NOT NULL,
                    objetivo TEXT NOT NULL,
                    horas_disponiveis INTEGER NOT NULL,
                    cronograma_ia TEXT NOT NULL,
                    cronograma_json TEXT NULL,
                    assuntos TEXT NULL,
                    fonte TEXT NOT NULL DEFAULT 'fallback',
                    tokens_usados INTEGER NOT NULL DEFAULT 0,
                    usou_fallback INTEGER NOT NULL DEFAULT 0,
                    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
                )
                """
            )
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_planos_usuario_id ON planos_estudo (usuario_id)")
            cursor.execute("PRAGMA table_info(planos_estudo)")
            colunas = {row[1] for row in cursor.fetchall()}
            if "assuntos" not in colunas:
                cursor.execute("ALTER TABLE planos_estudo ADD COLUMN assuntos TEXT")
        else:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    nome VARCHAR(120) NOT NULL,
                    email VARCHAR(180) NOT NULL,
                    senha VARCHAR(255) NOT NULL,
                    tipo ENUM('aluno', 'admin') NOT NULL DEFAULT 'aluno',
                    aceite_lgpd BOOLEAN NOT NULL DEFAULT FALSE,
                    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    UNIQUE INDEX idx_usuarios_email (email)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS planos_estudo (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    usuario_id INT NOT NULL,
                    materia VARCHAR(150) NOT NULL,
                    objetivo VARCHAR(500) NOT NULL,
                    horas_disponiveis INT NOT NULL,
                    cronograma_ia LONGTEXT NOT NULL,
                    cronograma_json LONGTEXT NULL,
                    assuntos LONGTEXT NULL,
                    fonte VARCHAR(32) NOT NULL DEFAULT 'fallback',
                    tokens_usados INT NOT NULL DEFAULT 0,
                    usou_fallback BOOLEAN NOT NULL DEFAULT FALSE,
                    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    INDEX idx_planos_usuario_id (usuario_id),
                    CONSTRAINT fk_planos_usuario
                        FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
                        ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
                """
            )
        conn.commit()
    finally:
        cursor.close()
        conn.close()
