import logging

from flask import Flask
from werkzeug.security import generate_password_hash

from db import DatabaseIntegrityError, create_connection, init_db

logger = logging.getLogger(__name__)


def seed_admin(app: Flask) -> bool:
    """Cria administrador unico a partir de ADMIN_EMAIL e ADMIN_PASSWORD, se configurados."""
    email = (app.config.get("ADMIN_EMAIL") or "").strip().lower()
    password = app.config.get("ADMIN_PASSWORD") or ""
    name = (app.config.get("ADMIN_NAME") or "Administrador").strip()

    if not email or not password:
        logger.info("ADMIN_EMAIL ou ADMIN_PASSWORD não definidos; seed de admin ignorado.")
        return False

    conn = create_connection(app)
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT id FROM usuarios WHERE email = %s", (email,))
        if cursor.fetchone():
            return False
        senha_hash = generate_password_hash(password)
        try:
            cursor.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo, aceite_lgpd) VALUES (%s, %s, %s, 'admin', %s)",
                (name, email, senha_hash, True),
            )
            conn.commit()
        except DatabaseIntegrityError:
            # Dois workers podem iniciar juntos; o segundo encontra o admin criado pelo primeiro.
            conn.rollback()
            logger.warning("Administrador já existe; criação concorrente ignorada.")
            return False
        logger.info("Administrador inicial criado com sucesso.")
        return True
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    from app import create_app

    application = create_app()
    init_db(application)
    created = seed_admin(application)
    print("Admin criado." if created else "Admin já existente ou variáveis ADMIN_EMAIL/ADMIN_PASSWORD ausentes.")
