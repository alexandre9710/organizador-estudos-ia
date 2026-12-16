import re
from dataclasses import dataclass

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

MAX_NOME_LEN = 120
MAX_EMAIL_LEN = 180
MIN_SENHA_LEN = 8
MAX_SENHA_LEN = 128
MAX_MATERIA_LEN = 150
MAX_OBJETIVO_LEN = 500
MIN_HORAS = 1
MAX_HORAS = 60


class ValidationError(ValueError):
    """Erro de validacao de regras de negocio."""


@dataclass
class CadastroInput:
    nome: str
    email: str
    senha: str
    lgpd: bool


@dataclass
class PlanoInput:
    materia: str
    objetivo: str
    horas: int


def validate_cadastro(data: dict) -> CadastroInput:
    if not isinstance(data, dict):
        raise ValidationError("Corpo da requisicao invalido.")

    nome = str(data.get("nome", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    senha = data.get("senha", "")
    lgpd = data.get("lgpd")

    if not nome:
        raise ValidationError("Informe seu nome completo.")
    if len(nome) > MAX_NOME_LEN:
        raise ValidationError(f"Nome deve ter no maximo {MAX_NOME_LEN} caracteres.")

    if not email or len(email) > MAX_EMAIL_LEN or not EMAIL_REGEX.match(email):
        raise ValidationError("Informe um e-mail valido.")

    if not isinstance(senha, str) or len(senha) < MIN_SENHA_LEN:
        raise ValidationError(f"A senha deve ter no minimo {MIN_SENHA_LEN} caracteres.")
    if len(senha) > MAX_SENHA_LEN:
        raise ValidationError(f"A senha deve ter no maximo {MAX_SENHA_LEN} caracteres.")
    if not any(c.isalpha() for c in senha) or not any(c.isdigit() for c in senha):
        raise ValidationError("A senha deve conter ao menos uma letra e um numero.")

    if lgpd is not True:
        raise ValidationError("Voce precisa aceitar os termos da LGPD para se cadastrar.")

    return CadastroInput(nome=nome, email=email, senha=senha, lgpd=True)


def validate_login(data: dict) -> tuple[str, str]:
    if not isinstance(data, dict):
        raise ValidationError("Corpo da requisicao invalido.")

    email = str(data.get("email", "")).strip().lower()
    senha = data.get("senha", "")

    if not email or not isinstance(senha, str) or not senha:
        raise ValidationError("Informe e-mail e senha.")

    return email, senha


def validate_plano_input(data: dict) -> PlanoInput:
    if not isinstance(data, dict):
        raise ValidationError("Corpo da requisicao invalido.")

    materia = str(data.get("materia", "")).strip()
    objetivo = str(data.get("objetivo", "")).strip()
    raw_horas = data.get("horas")

    if not materia:
        raise ValidationError("Informe a materia ou assunto.")
    if len(materia) > MAX_MATERIA_LEN:
        raise ValidationError(f"Materia deve ter no maximo {MAX_MATERIA_LEN} caracteres.")

    if not objetivo:
        raise ValidationError("Informe o objetivo do estudo.")
    if len(objetivo) > MAX_OBJETIVO_LEN:
        raise ValidationError(f"Objetivo deve ter no maximo {MAX_OBJETIVO_LEN} caracteres.")

    if isinstance(raw_horas, bool) or raw_horas is None or raw_horas == "":
        raise ValidationError("Informe um numero inteiro de horas entre 1 e 60.")

    if isinstance(raw_horas, float):
        raise ValidationError("Horas deve ser um numero inteiro entre 1 e 60.")

    try:
        horas = int(raw_horas)
    except (TypeError, ValueError) as exc:
        raise ValidationError("Horas deve ser um numero inteiro entre 1 e 60.") from exc

    if isinstance(raw_horas, str) and str(horas) != raw_horas.strip():
        raise ValidationError("Horas deve ser um numero inteiro entre 1 e 60.")

    if horas < MIN_HORAS or horas > MAX_HORAS:
        raise ValidationError(f"Horas disponiveis deve estar entre {MIN_HORAS} e {MAX_HORAS}.")

    return PlanoInput(materia=materia, objetivo=objetivo, horas=horas)
