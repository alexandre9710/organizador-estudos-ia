from types import SimpleNamespace

from services.ai_service import AIService, PlanoEstudo
from tests.conftest import FakeOpenRouterClient


def test_modo_demo_sem_chave_retorna_fallback():
    service = AIService(openrouter_api_key="", gemini_api_key="")
    result = service.gerar_plano("Alexandre", "SQLite", "Aprender modelagem", 6)

    assert result.usou_fallback is True
    assert result.fonte == "fallback"
    assert result.tokens_usados == 0
    assert "[fonte: fallback]" in result.texto_formatado
    assert len(result.plano.blocos) >= 3
    assert "Recuperação Ativa" in result.plano.blocos[0].tecnica_estudo
    assert "recuperação ativa" in result.plano.resumo.lower()


def test_openrouter_restaura_acentos_no_plano():
    fake = FakeOpenRouterClient(fail_times=0)
    service = AIService(openrouter_client=fake)
    result = service.gerar_plano("Alexandre", "Python", "Criar APIs", 8)

    assert result.usou_fallback is False
    assert "recuperação" in result.plano.resumo.lower()
    assert "espaçamento" in result.plano.resumo.lower()
    assert "prática" in result.plano.resumo.lower()
    assert "Recuperação Ativa" in result.plano.blocos[0].tecnica_estudo


def test_gemini_usa_response_json_schema_dict(monkeypatch):
    captured = {}

    class FakeModels:
        def generate_content(self, model, contents, config):
            captured["config"] = config
            return SimpleNamespace(
                parsed=PlanoEstudo(
                    titulo="Plano mock",
                    resumo="Resposta mock.",
                    blocos=[{
                        "dia": "Dia 1",
                        "tema": "Tema",
                        "atividades": ["Atividade"],
                        "tecnica_estudo": "Recuperacao Ativa",
                        "minutos": 60,
                    }],
                ),
                usage_metadata=SimpleNamespace(total_token_count=12),
            )

    class FakeClient:
        def __init__(self, api_key="", http_options=None):
            self.models = FakeModels()

    monkeypatch.setattr("google.genai.Client", FakeClient)
    service = AIService(gemini_api_key="chave-fake")

    plano, tokens = service._call_gemini("prompt")

    config = captured["config"]
    assert isinstance(config.response_json_schema, dict)
    assert config.response_schema is None
    assert plano.titulo == "Plano mock"
    assert tokens == 12


def test_openrouter_sucesso_sem_fallback():
    fake = FakeOpenRouterClient(fail_times=0)
    service = AIService(openrouter_client=fake)
    result = service.gerar_plano("Alexandre", "Python", "Criar APIs", 8)

    assert fake.calls == 1
    assert result.usou_fallback is False
    assert result.fonte == "openrouter"
    assert result.tokens_usados == 321
    assert "[fonte: openrouter]" in result.texto_formatado


def test_openrouter_retry_uma_vez_e_recupera():
    fake = FakeOpenRouterClient(fail_times=1)
    service = AIService(openrouter_client=fake)
    result = service.gerar_plano("Alexandre", "Python", "Criar APIs", 8)

    assert fake.calls == 2
    assert result.usou_fallback is False
    assert result.fonte == "openrouter"


def test_openrouter_falha_duas_vezes_cai_para_fallback():
    fake = FakeOpenRouterClient(fail_times=2)
    service = AIService(openrouter_client=fake)
    result = service.gerar_plano("Alexandre", "Python", "Criar APIs", 8)

    assert fake.calls == 2
    assert result.usou_fallback is True
    assert result.fonte == "fallback"
    assert "[fonte: fallback]" in result.texto_formatado


def test_openrouter_json_invalido_cai_para_fallback():
    fake = FakeOpenRouterClient(invalid_json=True)
    service = AIService(openrouter_client=fake)
    result = service.gerar_plano("Alexandre", "Python", "Criar APIs", 8)

    assert fake.calls == 2
    assert result.usou_fallback is True
    assert result.fonte == "fallback"
