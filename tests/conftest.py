import json
import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from db import create_connection
from services.ai_service import AIService


class FakeOpenRouterClient:
    """Cliente fake deterministico para testar OpenRouter sem chave ou rede."""

    def __init__(self, fail_times: int = 0, invalid_json: bool = False) -> None:
        self.fail_times = fail_times
        self.invalid_json = invalid_json
        self.calls = 0

    def chat_completions_create(self, **kwargs):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise TimeoutError("Simulated timeout")
        if self.invalid_json:
            return {
                "choices": [{"message": {"content": "{invalid json"}}],
                "usage": {"total_tokens": 10},
            }
        payload = {
            "titulo": "Cronograma Python Estruturado",
            "resumo": "Plano semanal com recuperacao ativa, espacamento e pratica.",
            "blocos": [
                {
                    "dia": "Dia 1 - Segunda",
                    "tema": "Fundamentos e Sintaxe",
                    "atividades": [
                        "Escrever funcoes puras sem consulta",
                        "Criar flashcards dos conceitos basicos",
                    ],
                    "tecnica_estudo": "Recuperacao Ativa",
                    "minutos": 90,
                },
                {
                    "dia": "Dia 3 - Quarta",
                    "tema": "Estruturas de Dados",
                    "atividades": [
                        "Revisar flashcards do Dia 1",
                        "Resolver 5 exercicios de listas e dicionarios",
                    ],
                    "tecnica_estudo": "Espacamento",
                    "minutos": 90,
                },
            ],
        }
        return {
            "choices": [{"message": {"content": json.dumps(payload)}}],
            "usage": {"total_tokens": 321},
        }


@pytest.fixture()
def fake_openrouter():
    return FakeOpenRouterClient()


@pytest.fixture()
def app_with_fake_ai(fake_openrouter):
    ai_service = AIService(openrouter_client=fake_openrouter)
    app = create_app(
        config_overrides={
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "DB_BACKEND": "sqlite",
            "DB_PATH": ":memory:",
            "RATE_LIMIT_PER_MIN": 5,
            "ADMIN_EMAIL": "",
            "ADMIN_PASSWORD": "",
        },
        ai_service=ai_service,
    )
    yield app
    mem_conn = app.extensions.get("sqlite_memory_conn")
    if mem_conn is not None:
        mem_conn.force_close()


@pytest.fixture()
def app_demo_mode():
    ai_service = AIService(openrouter_api_key="", gemini_api_key="")
    app = create_app(
        config_overrides={
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "DB_BACKEND": "sqlite",
            "DB_PATH": ":memory:",
            "RATE_LIMIT_PER_MIN": 10,
            "ADMIN_EMAIL": "",
            "ADMIN_PASSWORD": "",
        },
        ai_service=ai_service,
    )
    yield app
    mem_conn = app.extensions.get("sqlite_memory_conn")
    if mem_conn is not None:
        mem_conn.force_close()


@pytest.fixture()
def client(app_with_fake_ai):
    return app_with_fake_ai.test_client()


def create_admin_user(app, email: str = "admin@escola.com", password: str = "Admin1234") -> int:
    conn = create_connection(app)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO usuarios (nome, email, senha, tipo, aceite_lgpd) VALUES (%s, %s, %s, 'admin', 1)",
            ("Admin Teste", email, generate_password_hash(password)),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        conn.close()
