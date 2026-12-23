import json
import logging
from dataclasses import dataclass
from typing import Any

import requests
from pydantic import BaseModel, Field, ValidationError

from services.prompts import build_study_plan_prompt
from services.text_accents import restaurar_acentos

logger = logging.getLogger(__name__)

OPENROUTER_ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"


class BlocoEstudo(BaseModel):
    dia: str = Field(..., min_length=1, max_length=80)
    tema: str = Field(..., min_length=1, max_length=200)
    atividades: list[str] = Field(..., min_length=1, max_length=10)
    tecnica_estudo: str = Field(..., min_length=1, max_length=120)
    minutos: int = Field(..., gt=0, le=1440)


class PlanoEstudo(BaseModel):
    titulo: str = Field(..., min_length=1, max_length=200)
    resumo: str = Field(..., min_length=1, max_length=1000)
    blocos: list[BlocoEstudo] = Field(..., min_length=1, max_length=14)


@dataclass
class AIResult:
    plano: PlanoEstudo
    texto_formatado: str
    tokens_usados: int
    usou_fallback: bool
    fonte: str


def _com_acentos(plano: PlanoEstudo) -> PlanoEstudo:
    """Aplica a restauração determinística nos campos textuais do plano."""
    plano.titulo = restaurar_acentos(plano.titulo)
    plano.resumo = restaurar_acentos(plano.resumo)
    for bloco in plano.blocos:
        bloco.dia = restaurar_acentos(bloco.dia)
        bloco.tema = restaurar_acentos(bloco.tema)
        bloco.tecnica_estudo = restaurar_acentos(bloco.tecnica_estudo)
        bloco.atividades = [restaurar_acentos(atividade) for atividade in bloco.atividades]
    return plano


def format_plan_text(plano: PlanoEstudo, fonte: str = "fallback", assuntos: list[str] | None = None) -> str:
    """Converte o plano estruturado em texto limpo (sem markdown **) para exibicao."""
    linhas = [
        plano.titulo.strip(),
        f"[fonte: {fonte}]",
        "",
        plano.resumo.strip(),
        "",
    ]
    if assuntos:
        linhas.append(f"Assuntos: {', '.join(assuntos)}")
        linhas.append("")
    for idx, bloco in enumerate(plano.blocos, start=1):
        linhas.append(f"{idx}. {bloco.dia} - {bloco.tema} ({bloco.minutos} min)")
        linhas.append(f"   Técnica: {bloco.tecnica_estudo}")
        for atividade in bloco.atividades:
            linhas.append(f"   - {atividade}")
        linhas.append("")
    return "\n".join(linhas).strip()


def generate_fallback_plan(
    materia: str,
    objetivo: str,
    horas: int,
    assuntos: list[str] | None = None,
) -> PlanoEstudo:
    """Gera um cronograma deterministico local quando nenhuma API estiver disponivel."""
    temas = [item for item in (assuntos or []) if item] or [materia]
    total_minutos = horas * 60
    dias_semana = [
        ("Dia 1 - Fundamentos", "Recuperação Ativa"),
        ("Dia 2 - Prática Guiada", "Prática Deliberada"),
        ("Dia 3 - Revisão Espaçada", "Espaçamento"),
        ("Dia 4 - Aprofundamento", "Prática Deliberada"),
        ("Dia 5 - Simulação e Teste", "Recuperação Ativa"),
    ]
    num_blocos = min(len(dias_semana), max(3, horas))
    minutos_base = total_minutos // num_blocos
    resto = total_minutos % num_blocos

    blocos: list[BlocoEstudo] = []
    for i in range(num_blocos):
        dia_label, tecnica = dias_semana[i]
        tema = temas[i % len(temas)]
        minutos_bloco = max(15, minutos_base + (1 if i < resto else 0))
        if i == 0:
            atividades = [
                f"Mapear os conceitos essenciais de {materia}, com foco em {tema}, sem consultar respostas.",
                f"Criar resumo em tópicos próprios conectado ao objetivo: {objetivo}.",
            ]
        elif tecnica == "Espacamento":
            atividades = [
                f"Revisar anotações dos dias anteriores sobre {tema} com flashcards.",
                "Resolver 5 questões de fixação identificando pontos de dúvida.",
            ]
        elif tecnica == "Pratica Deliberada":
            atividades = [
                f"Executar exercícios práticos focados em {tema} com dificuldade gradual.",
                "Corrigir erros anotando a causa de cada falha.",
            ]
        else:
            atividades = [
                f"Simular avaliação ou desafio prático sobre {tema} em tempo cronometrado.",
                "Explicar em voz alta os conceitos principais para consolidar a memória.",
            ]
        blocos.append(
            BlocoEstudo(
                dia=dia_label,
                tema=f"{tema} - Etapa {i + 1}",
                atividades=atividades,
                tecnica_estudo=tecnica,
                minutos=minutos_bloco,
            )
        )

    return PlanoEstudo(
        titulo=f"Plano de Estudos: {materia}",
        resumo=(f"Cronograma estruturado de {horas}h semanais focado em '{objetivo}', "
                f"com assuntos: {', '.join(temas)}. "
                "Combina recuperação ativa, espaçamento e prática deliberada."),
        blocos=blocos,
    )


class AIService:
    def __init__(
        self,
        openrouter_api_key: str = "",
        openrouter_model: str = "",
        gemini_api_key: str = "",
        gemini_model: str = "",
        timeout_s: int = 30,
        openrouter_client: Any | None = None,
        gemini_client: Any | None = None,
    ) -> None:
        self.openrouter_api_key = (openrouter_api_key or "").strip()
        self.openrouter_model = (openrouter_model or "").strip()
        self.gemini_api_key = (gemini_api_key or "").strip()
        self.gemini_model = (gemini_model or "").strip()
        self.timeout_s = max(1, int(timeout_s))
        self._openrouter_client = openrouter_client
        self._gemini_client = gemini_client

    def _call_openrouter(self, prompt: str) -> tuple[PlanoEstudo, int]:
        if self._openrouter_client is not None:
            resp = self._openrouter_client.chat_completions_create(
                model=self.openrouter_model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                timeout=self.timeout_s,
            )
            content = resp["choices"][0]["message"]["content"]
            tokens = int(resp.get("usage", {}).get("total_tokens", 0) or 0)
            plano = PlanoEstudo.model_validate_json(content) if isinstance(content, str) else PlanoEstudo.model_validate(content)
            return plano, tokens

        headers = {
            "Authorization": f"Bearer {self.openrouter_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.openrouter_model,
            "messages": [
                {
                    "role": "system",
                    "content": "Responda apenas com um objeto JSON valido seguindo exatamente o schema solicitado.",
                },
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.4,
        }
        response = requests.post(
            OPENROUTER_ENDPOINT,
            headers=headers,
            json=payload,
            timeout=self.timeout_s,
        )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        tokens = int(data.get("usage", {}).get("total_tokens", 0) or 0)
        plano = PlanoEstudo.model_validate_json(content) if isinstance(content, str) else PlanoEstudo.model_validate(content)
        return plano, tokens

    def _call_gemini(self, prompt: str) -> tuple[PlanoEstudo, int]:
        from google import genai
        from google.genai import types

        client = self._gemini_client
        if client is None:
            client = genai.Client(
                api_key=self.gemini_api_key,
                http_options=types.HttpOptions(timeout=self.timeout_s * 1000),
            )
            self._gemini_client = client

        response = client.models.generate_content(
            model=self.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                # Google GenAI 3.9 nao aceita o schema Pydantic direto em
                # response_schema: ele converte para types.Schema e falha em
                # exclusiveMinimum (Pydantic v2). response_json_schema aceita
                # o JSON schema puro e preserva as restricoes.
                response_json_schema=PlanoEstudo.model_json_schema(),
                temperature=0.4,
            ),
        )
        parsed = getattr(response, "parsed", None)
        if isinstance(parsed, PlanoEstudo):
            plano = parsed
        elif isinstance(parsed, dict):
            plano = PlanoEstudo.model_validate(parsed)
        else:
            text = getattr(response, "text", None)
            if not text or not isinstance(text, str):
                raise ValueError("Resposta Gemini vazia ou invalida.")
            plano = PlanoEstudo.model_validate_json(text)

        usage = getattr(response, "usage_metadata", None)
        tokens = int(getattr(usage, "total_token_count", 0) or 0) if usage else 0
        return plano, tokens

    def gerar_plano(
        self,
        nome_aluno: str,
        materia: str,
        objetivo: str,
        horas: int,
        assuntos: list[str] | None = None,
    ) -> AIResult:
        assuntos = list(assuntos) if assuntos else [materia]
        prompt = build_study_plan_prompt(
            nome_aluno=nome_aluno,
            materia=materia,
            objetivo=objetivo,
            horas=horas,
            assuntos=assuntos,
        )

        use_openrouter = bool(self._openrouter_client is not None or self.openrouter_api_key)
        use_gemini = bool(not use_openrouter and (self._gemini_client is not None or self.gemini_api_key))

        if not use_openrouter and not use_gemini:
            logger.info("Nenhuma chave de IA configurada; operando em modo demo (fonte: fallback).")
            fallback = _com_acentos(generate_fallback_plan(materia, objetivo, horas, assuntos))
            return AIResult(
                plano=fallback,
                texto_formatado=format_plan_text(fallback, fonte="fallback", assuntos=assuntos),
                tokens_usados=0,
                usou_fallback=True,
                fonte="fallback",
            )

        provider_name = "openrouter" if use_openrouter else "gemini"
        last_error: Exception | None = None
        for attempt in range(2):
            try:
                if use_openrouter:
                    plano, tokens = self._call_openrouter(prompt)
                else:
                    plano, tokens = self._call_gemini(prompt)
                plano = _com_acentos(plano)
                return AIResult(
                    plano=plano,
                    texto_formatado=format_plan_text(plano, fonte=provider_name, assuntos=assuntos),
                    tokens_usados=tokens,
                    usou_fallback=False,
                    fonte=provider_name,
                )
            except (ValidationError, ValueError, KeyError, json.JSONDecodeError, Exception) as e:
                last_error = e
                if provider_name == "gemini":
                    print("ERRO GEMINI:", e)
                logger.warning(
                    "Falha no provedor %s (tentativa %d/2): %s",
                    provider_name,
                    attempt + 1,
                    type(e).__name__,
                )

        logger.error(
            "Provedor %s indisponivel apos retry (%s); aplicando fallback local.",
            provider_name,
            type(last_error).__name__,
        )
        fallback = _com_acentos(generate_fallback_plan(materia, objetivo, horas, assuntos))
        return AIResult(
            plano=fallback,
            texto_formatado=format_plan_text(fallback, fonte="fallback", assuntos=assuntos),
            tokens_usados=0,
            usou_fallback=True,
            fonte="fallback",
        )
