import logging
import os
import secrets
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

logger = logging.getLogger(__name__)


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if value is None or not value.strip():
        return default
    try:
        return int(value.strip())
    except ValueError:
        return default


class Config:
    TESTING: bool = False
    DEBUG: bool = _parse_bool(os.environ.get("FLASK_DEBUG"), default=False)

    _env_secret = os.environ.get("SECRET_KEY", "").strip()
    if not _env_secret:
        # Em servidores com mais de um worker, uma chave efêmera por processo
        # invalida a sessão logo após o login. Se o admin estiver configurado,
        # reutiliza sua senha como chave estável (demo; em produção definir
        # SECRET_KEY explicitamente).
        _env_secret = os.environ.get("ADMIN_PASSWORD", "").strip()
        if _env_secret:
            logger.warning(
                "SECRET_KEY não definida; usando ADMIN_PASSWORD para manter "
                "sessões estáveis entre workers."
            )
    if not _env_secret:
        logger.warning("SECRET_KEY não definida no ambiente; usando chave efêmera para esta instância.")
        _env_secret = secrets.token_hex(32)
    SECRET_KEY: str = _env_secret

    SESSION_COOKIE_HTTPONLY: bool = True
    SESSION_COOKIE_SAMESITE: str = "Lax"
    SESSION_COOKIE_SECURE: bool = _parse_bool(os.environ.get("SESSION_COOKIE_SECURE"), default=False)
    PERMANENT_SESSION_LIFETIME: timedelta = timedelta(days=30)

    DB_BACKEND: str = os.environ.get("DB_BACKEND", "sqlite").strip().lower() or "sqlite"
    DB_PATH: str = os.environ.get("DB_PATH", str(BASE_DIR / "organizador_estudos.db"))
    DB_HOST: str = os.environ.get("DB_HOST", "localhost")
    DB_PORT: int = _parse_int(os.environ.get("DB_PORT"), 3306)
    DB_USER: str = os.environ.get("DB_USER", "root")
    DB_PASSWORD: str = os.environ.get("DB_PASSWORD", "")
    DB_NAME: str = os.environ.get("DB_NAME", "organizador_estudos")

    OPENROUTER_API_KEY: str = os.environ.get("OPENROUTER_API_KEY", "").strip()
    OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "").strip()
    GEMINI_API_KEY: str = os.environ.get("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "").strip()
    AI_TIMEOUT_S: int = _parse_int(
        os.environ.get("AI_TIMEOUT_S") or os.environ.get("GEMINI_TIMEOUT_S"),
        30,
    )

    RATE_LIMIT_PER_MIN: int = _parse_int(os.environ.get("RATE_LIMIT_PER_MIN"), 10)

    ADMIN_EMAIL: str = os.environ.get("ADMIN_EMAIL", "").strip()
    ADMIN_PASSWORD: str = os.environ.get("ADMIN_PASSWORD", "")
    ADMIN_NAME: str = os.environ.get("ADMIN_NAME", "Administrador").strip() or "Administrador"
    AUTO_INIT_DB: bool = _parse_bool(os.environ.get("AUTO_INIT_DB"), default=True)
