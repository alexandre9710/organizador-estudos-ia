import pytest

from services.validation import ValidationError, validate_cadastro, validate_login, validate_plano_input


def test_validate_cadastro_sucesso():
    dados = validate_cadastro(
        {
            "nome": "  Alexandre Silva Santos  ",
            "email": "ALEXANDRE@Exemplo.COM",
            "senha": "SenhaForte1",
            "lgpd": True,
        }
    )
    assert dados.nome == "Alexandre Silva Santos"
    assert dados.email == "alexandre@exemplo.com"
    assert dados.lgpd is True


@pytest.mark.parametrize(
    "payload",
    [
        {"nome": "", "email": "a@b.com", "senha": "Senha123", "lgpd": True},
        {"nome": "Ana", "email": "invalido", "senha": "Senha123", "lgpd": True},
        {"nome": "Ana", "email": "a@b.com", "senha": "abc123", "lgpd": True},
        {"nome": "Ana", "email": "a@b.com", "senha": "apenasletras", "lgpd": True},
        {"nome": "Ana", "email": "a@b.com", "senha": "12345678", "lgpd": True},
        {"nome": "Ana", "email": "a@b.com", "senha": "Senha123", "lgpd": False},
    ],
)
def test_validate_cadastro_rejeita_invalidos(payload):
    with pytest.raises(ValidationError):
        validate_cadastro(payload)


def test_validate_plano_input_sucesso_com_string_inteira():
    plano = validate_plano_input(
        {"materia": "Python", "objetivo": "Dominar APIs Flask", "horas": "12"}
    )
    assert plano.materia == "Python"
    assert plano.objetivo == "Dominar APIs Flask"
    assert plano.horas == 12
    assert plano.assuntos == ["Python"]


def test_validate_plano_assuntos_varios_sem_duplicatas():
    plano = validate_plano_input(
        {
            "materia": "Python",
            "objetivo": "Dominar fundamentos",
            "horas": 8,
            "assuntos": [" Variaveis ", "Variaveis", "Condicionais", "Funcoes"],
        }
    )
    assert plano.assuntos == ["Variaveis", "Condicionais", "Funcoes"]


@pytest.mark.parametrize(
    "assuntos",
    [[], ["   "], ["x" * 121], [1, 2]],
)
def test_validate_plano_assuntos_invalidos(assuntos):
    with pytest.raises(ValidationError):
        validate_plano_input(
            {"materia": "Python", "objetivo": "Dominar", "horas": 5, "assuntos": assuntos}
        )


def test_validate_plano_assuntos_excede_limite():
    with pytest.raises(ValidationError):
        validate_plano_input(
            {
                "materia": "Python",
                "objetivo": "Dominar",
                "horas": 5,
                "assuntos": [f"assunto{i}" for i in range(11)],
            }
        )


@pytest.mark.parametrize(
    "payload",
    [
        {"materia": "", "objetivo": "Passar", "horas": 5},
        {"materia": "Python", "objetivo": "   ", "horas": 5},
        {"materia": "Python", "objetivo": "Passar", "horas": 0},
        {"materia": "Python", "objetivo": "Passar", "horas": 61},
        {"materia": "Python", "objetivo": "Passar", "horas": 4.5},
        {"materia": "Python", "objetivo": "Passar", "horas": "4.5"},
        {"materia": "Python", "objetivo": "Passar", "horas": True},
        {"materia": "x" * 151, "objetivo": "Passar", "horas": 5},
    ],
)
def test_validate_plano_input_rejeita_invalidos(payload):
    with pytest.raises(ValidationError):
        validate_plano_input(payload)


def test_validate_login_vazio_falha():
    with pytest.raises(ValidationError):
        validate_login({"email": "", "senha": "123"})
