import logging
from functools import wraps
from typing import Any, Callable

from flask import Flask, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from db import DatabaseIntegrityError, close_db, get_db, init_db
from seed import seed_admin
from services.ai_service import AIService
from services.plan_service import PlanService
from services.rate_limiter import InMemoryRateLimiter
from services.validation import ValidationError, validate_cadastro, validate_login, validate_plano_input

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _require_json_payload() -> dict[str, Any] | None:
    if not request.is_json:
        return None
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


def _login_required_api(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if "usuario_id" not in session:
            return jsonify({"erro": "Sessão expirada ou não autenticada. Faça login novamente."}), 401
        return fn(*args, **kwargs)

    return wrapper


def _admin_required_api(fn: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if "usuario_id" not in session:
            return jsonify({"erro": "Sessão expirada ou não autenticada. Faça login novamente."}), 401
        if session.get("tipo") != "admin":
            return jsonify({"erro": "Acesso negado."}), 403
        return fn(*args, **kwargs)

    return wrapper


def create_app(
    config_overrides: dict[str, Any] | None = None,
    ai_service: AIService | None = None,
) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    app.teardown_appcontext(close_db)

    if app.config.get("AUTO_INIT_DB", True):
        init_db(app)
        seed_admin(app)

    resolved_ai = ai_service or AIService(
        openrouter_api_key=app.config.get("OPENROUTER_API_KEY", ""),
        openrouter_model=app.config.get("OPENROUTER_MODEL", ""),
        gemini_api_key=app.config.get("GEMINI_API_KEY", ""),
        gemini_model=app.config.get("GEMINI_MODEL", ""),
        timeout_s=app.config.get("AI_TIMEOUT_S", 30),
    )
    plan_service = PlanService(resolved_ai)
    rate_limiter = InMemoryRateLimiter(
        max_requests=app.config.get("RATE_LIMIT_PER_MIN", 10),
        window_seconds=60,
    )
    app.extensions["plan_service"] = plan_service
    app.extensions["rate_limiter"] = rate_limiter

    @app.after_request
    def add_security_headers(response: Any) -> Any:
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
        )
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.get("/health")
    def health() -> Any:
        return jsonify({"status": "ok", "db_backend": app.config.get("DB_BACKEND")}), 200

    @app.route("/")
    def inicio() -> Any:
        if "usuario_id" not in session:
            return redirect(url_for("pagina_login"))
        if session.get("tipo") == "admin":
            return redirect(url_for("pagina_admin"))
        return render_template("index.html", nome=session.get("nome"))

    @app.route("/login", methods=["GET", "POST"])
    def pagina_login() -> Any:
        if request.method == "GET":
            return render_template("login.html", erro="", email="", senha="")

        email = (request.form.get("email") or "").strip()
        senha = request.form.get("senha") or ""
        lembrar = request.form.get("lembrar") in ("on", "1", "true", "True")

        if not email or not senha:
            return render_template(
                "login.html",
                erro="Informe seu e-mail/usuário e senha.",
                email=email,
                senha="",
            ), 400

        conn = get_db()
        try:
            backend = app.config.get("DB_BACKEND", "sqlite").lower()
            cursor = conn.cursor(dictionary=True)
            try:
                if backend == "sqlite":
                    cursor.execute(
                        "SELECT id, nome, email, senha, tipo FROM usuarios "
                        "WHERE email = %s OR LOWER(nome) = %s "
                        "OR (instr(email, '@') > 0 AND substr(email, 1, instr(email, '@') - 1) = %s)",
                        (email, email, email),
                    )
                else:
                    cursor.execute(
                        "SELECT id, nome, email, senha, tipo FROM usuarios "
                        "WHERE email = %s OR LOWER(nome) = %s "
                        "OR (LOCATE('@', email) > 0 AND SUBSTRING_INDEX(email, '@', 1) = %s)",
                        (email, email, email),
                    )
                usuario = cursor.fetchone()
            finally:
                cursor.close()
        except Exception:
            logger.exception("Erro interno no login por formulário.")
            return render_template(
                "login.html",
                erro="Erro interno ao autenticar. Tente novamente.",
                email=email,
                senha="",
            ), 500
        finally:
            conn.close()

        if usuario and check_password_hash(usuario["senha"], senha):
            session.clear()
            session["usuario_id"] = usuario["id"]
            session["nome"] = usuario["nome"]
            session["tipo"] = usuario["tipo"]
            session.permanent = lembrar
            return redirect("/admin" if usuario["tipo"] == "admin" else "/")

        return render_template(
            "login.html",
            erro="Usuário/e-mail ou senha incorretos.",
            email=email,
            senha="",
        ), 401

    @app.route("/admin")
    def pagina_admin() -> Any:
        if "usuario_id" not in session or session.get("tipo") != "admin":
            return redirect(url_for("pagina_login"))
        return render_template("admin.html", nome=session.get("nome"))

    @app.route("/sair")
    def sair() -> Any:
        session.clear()
        return redirect(url_for("pagina_login"))

    @app.route("/api/cadastrar", methods=["POST"])
    def cadastrar() -> Any:
        if not request.is_json:
            return jsonify({"erro": "Content-Type deve ser application/json."}), 415
        dados = _require_json_payload()
        if dados is None:
            return jsonify({"erro": "JSON inválido."}), 400

        try:
            payload = validate_cadastro(dados)
        except ValidationError as exc:
            return jsonify({"erro": str(exc)}), 400

        try:
            conn = get_db()
            cursor = conn.cursor()
            try:
                senha_hash = generate_password_hash(payload.senha)
                cursor.execute(
                    "INSERT INTO usuarios (nome, email, senha, tipo, aceite_lgpd) VALUES (%s, %s, %s, 'aluno', %s)",
                    (payload.nome, payload.email, senha_hash, 1 if payload.lgpd else 0),
                )
                conn.commit()
            finally:
                cursor.close()
            return jsonify({"mensagem": "Cadastro realizado com sucesso! Faça login para continuar."}), 201
        except DatabaseIntegrityError:
            return jsonify({"erro": "Este e-mail já está cadastrado."}), 409
        except Exception:
            logger.exception("Erro interno ao cadastrar usuário.")
            return jsonify({"erro": "Erro interno ao processar cadastro."}), 500

    @app.route("/api/login", methods=["POST"])
    def fazer_login() -> Any:
        if not request.is_json:
            return jsonify({"erro": "Content-Type deve ser application/json."}), 415
        dados = _require_json_payload()
        if dados is None:
            return jsonify({"erro": "JSON inválido."}), 400

        try:
            identificador, senha = validate_login(dados)
        except ValidationError as exc:
            return jsonify({"erro": str(exc)}), 400

        lembrar = dados.get("lembrar") in (True, "true", "on", 1, "1")

        try:
            conn = get_db()
            backend = app.config.get("DB_BACKEND", "sqlite").lower()
            cursor = conn.cursor(dictionary=True)
            try:
                if backend == "sqlite":
                    cursor.execute(
                        "SELECT id, nome, email, senha, tipo FROM usuarios "
                        "WHERE email = %s OR LOWER(nome) = %s "
                        "OR (instr(email, '@') > 0 AND substr(email, 1, instr(email, '@') - 1) = %s)",
                        (identificador, identificador, identificador),
                    )
                else:
                    cursor.execute(
                        "SELECT id, nome, email, senha, tipo FROM usuarios "
                        "WHERE email = %s OR LOWER(nome) = %s "
                        "OR (LOCATE('@', email) > 0 AND SUBSTRING_INDEX(email, '@', 1) = %s)",
                        (identificador, identificador, identificador),
                    )
                usuario = cursor.fetchone()
            finally:
                cursor.close()

            if usuario and check_password_hash(usuario["senha"], senha):
                session.clear()
                session["usuario_id"] = usuario["id"]
                session["nome"] = usuario["nome"]
                session["tipo"] = usuario["tipo"]
                session.permanent = bool(lembrar)
                return jsonify({"tipo": usuario["tipo"]}), 200
            return jsonify({"erro": "Usuário/e-mail ou senha incorretos."}), 401
        except Exception:
            logger.exception("Erro interno ao autenticar usuário.")
            return jsonify({"erro": "Erro interno ao realizar login."}), 500

    @app.route("/api/logout", methods=["POST"])
    def api_logout() -> Any:
        session.clear()
        return "", 204

    @app.route("/gerar-plano", methods=["POST"])
    @app.route("/api/planos", methods=["POST"])
    @_login_required_api
    def gerar_plano() -> Any:
        if not request.is_json:
            return jsonify({"erro": "Content-Type deve ser application/json."}), 415
        dados = _require_json_payload()
        if dados is None:
            return jsonify({"erro": "JSON inválido."}), 400

        limiter_key = f"user:{session['usuario_id']}:{request.remote_addr or 'local'}"
        if not rate_limiter.is_allowed(limiter_key):
            return jsonify({"erro": "Limite de requisições excedido. Tente novamente em 1 minuto."}), 429

        try:
            plano_input = validate_plano_input(dados)
        except ValidationError as exc:
            return jsonify({"erro": str(exc)}), 400

        try:
            conn = get_db()
            resultado = plan_service.criar_plano(
                conn=conn,
                usuario_id=int(session["usuario_id"]),
                nome_aluno=str(session.get("nome", "Estudante")),
                materia=plano_input.materia,
                objetivo=plano_input.objetivo,
                horas=plano_input.horas,
                assuntos=plano_input.assuntos,
            )
            return jsonify(resultado), 200
        except Exception:
            logger.exception("Erro interno ao gerar ou salvar plano de estudo.")
            return jsonify({"erro": "Erro interno ao gerar plano de estudos."}), 500

    @app.route("/historico", methods=["GET"])
    @app.route("/api/planos", methods=["GET"])
    @_login_required_api
    def historico() -> Any:
        try:
            conn = get_db()
            planos = plan_service.listar_planos_usuario(conn, int(session["usuario_id"]))
            return jsonify(planos), 200
        except Exception:
            logger.exception("Erro interno ao listar histórico de planos.")
            return jsonify({"erro": "Erro interno ao carregar histórico."}), 500

    @app.route("/api/planos/<int:plano_id>", methods=["DELETE"])
    @_login_required_api
    def excluir_plano(plano_id: int) -> Any:
        try:
            conn = get_db()
            status = plan_service.excluir_plano_usuario(conn, plano_id, int(session["usuario_id"]))
            if status == "not_found":
                return jsonify({"erro": "Plano não encontrado."}), 404
            if status == "forbidden":
                return jsonify({"erro": "Você não tem permissão para excluir este plano."}), 403
            return jsonify({"mensagem": "Plano removido com sucesso."}), 200
        except Exception:
            logger.exception("Erro interno ao excluir plano.")
            return jsonify({"erro": "Erro interno ao excluir plano."}), 500

    @app.route("/api/admin/dados", methods=["GET"])
    @_admin_required_api
    def admin_dados() -> Any:
        try:
            conn = get_db()
            dados = plan_service.obter_dados_admin(conn)
            return jsonify(dados), 200
        except Exception:
            logger.exception("Erro interno ao carregar dados administrativos.")
            return jsonify({"erro": "Erro interno ao carregar dados do painel."}), 500

    @app.route("/api/admin/usuarios/<int:user_id>", methods=["DELETE"])
    @app.route("/api/admin/excluir-usuario/<int:user_id>", methods=["DELETE"])
    @_admin_required_api
    def excluir_usuario(user_id: int) -> Any:
        if int(user_id) == int(session["usuario_id"]):
            return jsonify({"erro": "Você não pode excluir sua própria conta de admin!"}), 400
        try:
            conn = get_db()
            cursor = conn.cursor()
            try:
                cursor.execute("DELETE FROM usuarios WHERE id = %s", (user_id,))
                conn.commit()
                if cursor.rowcount == 0:
                    return jsonify({"erro": "Usuário não encontrado."}), 404
            finally:
                cursor.close()
            return jsonify({"mensagem": "Usuário removido com sucesso."}), 200
        except Exception:
            logger.exception("Erro interno ao excluir usuário.")
            return jsonify({"erro": "Erro interno ao excluir usuário."}), 500

    @app.after_request
    def _no_store_login(resp):
        if request.path == "/login":
            resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
            resp.headers["Pragma"] = "no-cache"
            resp.headers["Expires"] = "0"
        return resp

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=False)