from services.ai_service import AIService
from tests.conftest import FakeOpenRouterClient


def test_modo_demo_sem_chave_retorna_fallback():
    service = AIService(openrouter_api_key="", gemini_api_key="")
    result = service.gerar_plano("Alexandre", "SQLite", "Aprender modelagem", 6)

    assert result.usou_fallback is True
    assert result.fonte == "fallback"
    assert result.tokens_usados == 0
    assert "[fonte: fallback]" in result.texto_formatado
    assert len(result.plano.blocos) >= 3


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
