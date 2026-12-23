from tests.conftest import create_admin_user


def _register_and_login(client, nome: str, email: str, senha: str = "Aluno1234"):
    res_cad = client.post(
        "/api/cadastrar",
        json={"nome": nome, "email": email, "senha": senha, "lgpd": True},
    )
    assert res_cad.status_code == 201
    res_login = client.post("/api/login", json={"email": email, "senha": senha})
    assert res_login.status_code == 200
    assert res_login.get_json()["tipo"] == "aluno"


def test_headers_seguranca_e_healthcheck(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["db_backend"] == "sqlite"
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in res.headers
    assert "Referrer-Policy" in res.headers


def test_content_type_nao_json_retorna_415(client):
    res = client.post("/api/login", data="email=a&senha=b", content_type="text/plain")
    assert res.status_code == 415


def test_rotas_protegidas_sem_sessao_retornam_401(client):
    assert client.post("/gerar-plano", json={"materia": "A", "objetivo": "B", "horas": 5}).status_code == 401
    assert client.get("/historico").status_code == 401
    assert client.get("/api/admin/dados").status_code == 401


def test_cadastro_duplicado_retorna_409_e_login_invalido_401(client):
    _register_and_login(client, "Alexandre Silva Santos", "alexandre@teste.com")
    dup = client.post(
        "/api/cadastrar",
        json={"nome": "Outro", "email": "alexandre@teste.com", "senha": "Senha1234", "lgpd": True},
    )
    assert dup.status_code == 409

    bad_login = client.post("/api/login", json={"email": "alexandre@teste.com", "senha": "Errada123"})
    assert bad_login.status_code == 401


def test_fluxo_completo_plano_historico_exclusao_e_autorizacao(app_with_fake_ai):
    client_aluno1 = app_with_fake_ai.test_client()
    client_aluno2 = app_with_fake_ai.test_client()

    _register_and_login(client_aluno1, "Alexandre Silva Santos", "aluno1@teste.com")
    _register_and_login(client_aluno2, "Maria Souza", "aluno2@teste.com")

    # Aluno 1 gera plano
    res_plano = client_aluno1.post(
        "/gerar-plano",
        json={"materia": "Flask", "objetivo": "Construir backend seguro", "horas": "8"},
    )
    assert res_plano.status_code == 200
    dados_plano = res_plano.get_json()
    assert dados_plano["fonte"] == "openrouter"
    assert dados_plano["usou_fallback"] is False
    assert isinstance(dados_plano["cronograma"], str)
    assert "blocos" in dados_plano["cronograma_estruturado"]
    plano_id = dados_plano["id"]

    # Historico do aluno 1 contem o plano
    hist = client_aluno1.get("/historico")
    assert hist.status_code == 200
    assert len(hist.get_json()) == 1

    # Aluno 2 nao pode deletar plano do aluno 1
    del_alheio = client_aluno2.delete(f"/api/planos/{plano_id}")
    assert del_alheio.status_code == 403

    # Aluno nao acessa rotas admin
    assert client_aluno1.get("/api/admin/dados").status_code == 403
    assert client_aluno1.delete("/api/admin/usuarios/2").status_code == 403

    # Aluno 1 deleta o proprio plano
    del_proprio = client_aluno1.delete(f"/api/planos/{plano_id}")
    assert del_proprio.status_code == 200
    assert client_aluno1.get("/historico").get_json() == []

    # Logout encerra sessao
    assert client_aluno1.post("/api/logout").status_code == 204
    assert client_aluno1.get("/historico").status_code == 401


def test_rate_limit_gerar_plano(app_with_fake_ai):
    c = app_with_fake_ai.test_client()
    _register_and_login(c, "Aluno Rate", "rate@teste.com")

    for _ in range(5):
        r = c.post("/api/planos", json={"materia": "SQL", "objetivo": "Consultas", "horas": 4})
        assert r.status_code == 200

    blocked = c.post("/api/planos", json={"materia": "SQL", "objetivo": "Consultas", "horas": 4})
    assert blocked.status_code == 429


def test_admin_dados_e_exclusao_usuario_nunca_self(app_with_fake_ai):
    admin_id = create_admin_user(app_with_fake_ai, email="admin@teste.com", password="Admin1234")
    c_aluno = app_with_fake_ai.test_client()
    _register_and_login(c_aluno, "Aluno Alvo", "alvo@teste.com")
    c_aluno.post("/gerar-plano", json={"materia": "Redes", "objetivo": "TCP/IP", "horas": 6})

    c_admin = app_with_fake_ai.test_client()
    login_admin = c_admin.post("/api/login", json={"email": "admin@teste.com", "senha": "Admin1234"})
    assert login_admin.status_code == 200
    assert login_admin.get_json()["tipo"] == "admin"

    dados = c_admin.get("/api/admin/dados").get_json()
    assert dados["estatisticas"]["total_usuarios"] == 2
    assert dados["estatisticas"]["total_planos"] == 1

    # Admin nao pode excluir a si mesmo
    self_del = c_admin.delete(f"/api/admin/usuarios/{admin_id}")
    assert self_del.status_code == 400

    # Admin exclui aluno e cascata remove seus planos
    aluno_obj = next(u for u in dados["usuarios"] if u["email"] == "alvo@teste.com")
    ok_del = c_admin.delete(f"/api/admin/usuarios/{aluno_obj['id']}")
    assert ok_del.status_code == 200

    dados_pos = c_admin.get("/api/admin/dados").get_json()
    assert dados_pos["estatisticas"]["total_usuarios"] == 1
    assert dados_pos["estatisticas"]["total_planos"] == 0


def test_login_admin_por_usuario_e_por_email(app_with_fake_ai):
    create_admin_user(app_with_fake_ai, email="admin@teste.com", password="Admin1234")
    c = app_with_fake_ai.test_client()

    login_usuario = c.post("/api/login", json={"email": "admin", "senha": "Admin1234"})
    assert login_usuario.status_code == 200
    assert login_usuario.get_json()["tipo"] == "admin"

    login_email = c.post("/api/login", json={"email": "admin@teste.com", "senha": "Admin1234"})
    assert login_email.status_code == 200
    assert login_email.get_json()["tipo"] == "admin"


def test_login_por_formulario_fallback(app_with_fake_ai):
    create_admin_user(app_with_fake_ai, email="admin@teste.com", password="Admin1234")
    c = app_with_fake_ai.test_client()

    sucesso = c.post(
        "/login",
        data={"email": "admin", "senha": "Admin1234", "lembrar": "on"},
        follow_redirects=False,
    )
    assert sucesso.status_code == 302
    assert sucesso.headers["Location"].endswith("/admin")
    assert c.get("/admin").status_code == 200

    errado = c.post(
        "/login",
        data={"email": "admin", "senha": "Errada123"},
        follow_redirects=False,
    )
    assert errado.status_code == 401
    assert "Usuário/e-mail ou senha incorretos." in errado.get_data(as_text=True)
    assert 'value="admin"' in errado.get_data(as_text=True)


def test_modo_demo_sem_chave_gera_plano_fallback(app_demo_mode):
    c = app_demo_mode.test_client()
    _register_and_login(c, "Alexandre Demo", "demo@teste.com")
    res = c.post("/gerar-plano", json={"materia": "IA", "objetivo": "Entender LLMs", "horas": 5})
    assert res.status_code == 200
    body = res.get_json()
    assert body["fonte"] == "fallback"
    assert body["usou_fallback"] is True
    assert "[fonte: fallback]" in body["cronograma"]


def test_plano_com_assuntos_fica_no_historico(app_with_fake_ai):
    c = app_with_fake_ai.test_client()
    _register_and_login(c, "Aluno Assuntos", "assuntos@teste.com")
    assuntos = ["Variaveis", "Condicionais", "Funcoes"]

    res = c.post(
        "/gerar-plano",
        json={
            "materia": "Python",
            "objetivo": "Dominar fundamentos",
            "horas": 8,
            "assuntos": assuntos,
        },
    )
    assert res.status_code == 200
    body = res.get_json()
    assert body["assuntos"] == assuntos
    assert "Assuntos: Variaveis, Condicionais, Funcoes" in body["cronograma"]

    historico = c.get("/historico").get_json()
    assert historico[0]["assuntos"] == assuntos


def test_assuntos_invalidos_retornam_400(app_with_fake_ai):
    c = app_with_fake_ai.test_client()
    _register_and_login(c, "Aluno Validacao", "valida@teste.com")

    vazio = c.post(
        "/gerar-plano",
        json={"materia": "Python", "objetivo": "Dominar", "horas": 5, "assuntos": []},
    )
    assert vazio.status_code == 400

    demais = c.post(
        "/gerar-plano",
        json={
            "materia": "Python",
            "objetivo": "Dominar",
            "horas": 5,
            "assuntos": [f"assunto{i}" for i in range(11)],
        },
    )
    assert demais.status_code == 400


def test_login_manter_conectado_controla_sessao_permanente(client):
    _register_and_login(client, "Lembrar Me", "lembrar@teste.com")
    client.post("/api/logout")

    res = client.post(
        "/api/login",
        json={"email": "lembrar@teste.com", "senha": "Aluno1234", "lembrar": True},
    )
    assert res.status_code == 200
    with client.session_transaction() as sess:
        assert sess.permanent is True

    client.post("/api/logout")
    res2 = client.post(
        "/api/login",
        json={"email": "lembrar@teste.com", "senha": "Aluno1234", "lembrar": False},
    )
    assert res2.status_code == 200
    with client.session_transaction() as sess:
        assert sess.permanent is False


def test_plano_com_materia_nao_listada(app_with_fake_ai):
    c = app_with_fake_ai.test_client()
    _register_and_login(c, "Aluno Livre", "livre@teste.com")

    res = c.post(
        "/gerar-plano",
        json={
            "materia": "Filosofia",
            "objetivo": "Estudar filosofia",
            "horas": 4,
            "assuntos": ["Etica", "Logica"],
        },
    )
    assert res.status_code == 200

    historico = c.get("/historico").get_json()
    assert historico[0]["materia"] == "Filosofia"
