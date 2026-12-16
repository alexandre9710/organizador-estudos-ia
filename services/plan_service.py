import json
from datetime import datetime
from typing import Any

from db import UnifiedConnection
from services.ai_service import AIResult, AIService


def _format_timestamp(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.strftime("%d/%m/%Y %H:%M")
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(text[:19], fmt).strftime("%d/%m/%Y %H:%M")
        except ValueError:
            continue
    return text


def _parse_assuntos(value: Any) -> list[str]:
    if not value:
        return []
    try:
        data = json.loads(value) if isinstance(value, str) else value
    except ValueError:
        return []
    if not isinstance(data, list):
        return []
    return [str(item).strip() for item in data if str(item).strip()]


class PlanService:
    def __init__(self, ai_service: AIService) -> None:
        self.ai_service = ai_service

    def criar_plano(
        self,
        conn: UnifiedConnection,
        usuario_id: int,
        nome_aluno: str,
        materia: str,
        objetivo: str,
        horas: int,
        assuntos: list[str] | None = None,
    ) -> dict[str, Any]:
        assuntos = list(assuntos) if assuntos else [materia]
        ai_result: AIResult = self.ai_service.gerar_plano(
            nome_aluno=nome_aluno,
            materia=materia,
            objetivo=objetivo,
            horas=horas,
            assuntos=assuntos,
        )
        plano_dict = ai_result.plano.model_dump()
        plano_json = json.dumps(plano_dict, ensure_ascii=False)

        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO planos_estudo
                    (usuario_id, materia, objetivo, horas_disponiveis, cronograma_ia, cronograma_json, assuntos, fonte, tokens_usados, usou_fallback)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    usuario_id,
                    materia,
                    objetivo,
                    horas,
                    ai_result.texto_formatado,
                    plano_json,
                    json.dumps(assuntos, ensure_ascii=False),
                    ai_result.fonte,
                    ai_result.tokens_usados,
                    1 if ai_result.usou_fallback else 0,
                ),
            )
            conn.commit()
            plano_id = cursor.lastrowid
        finally:
            cursor.close()

        return {
            "id": plano_id,
            "cronograma": ai_result.texto_formatado,
            "cronograma_estruturado": plano_dict,
            "fonte": ai_result.fonte,
            "assuntos": assuntos,
            "tokens_usados": ai_result.tokens_usados,
            "usou_fallback": ai_result.usou_fallback,
        }

    def listar_planos_usuario(self, conn: UnifiedConnection, usuario_id: int) -> list[dict[str, Any]]:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT id, materia, objetivo, horas_disponiveis, cronograma_ia, cronograma_json, assuntos,
                       fonte, tokens_usados, usou_fallback, criado_em
                FROM planos_estudo
                WHERE usuario_id = %s
                ORDER BY id DESC
                """,
                (usuario_id,),
            )
            rows = cursor.fetchall()
        finally:
            cursor.close()

        planos: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            item["usou_fallback"] = bool(item.get("usou_fallback", 0))
            item["fonte"] = item.get("fonte") or ("fallback" if item["usou_fallback"] else "ia")
            item["data_criacao"] = _format_timestamp(item.pop("criado_em", None))
            if item.get("cronograma_json"):
                try:
                    item["cronograma_estruturado"] = json.loads(item["cronograma_json"])
                except ValueError:
                    item["cronograma_estruturado"] = None
            item["assuntos"] = _parse_assuntos(item.get("assuntos"))
            item.pop("cronograma_json", None)
            planos.append(item)
        return planos

    def excluir_plano_usuario(self, conn: UnifiedConnection, plano_id: int, usuario_id: int) -> str:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT id, usuario_id FROM planos_estudo WHERE id = %s", (plano_id,))
            plano = cursor.fetchone()
            if not plano:
                return "not_found"
            if int(plano["usuario_id"]) != int(usuario_id):
                return "forbidden"
            cursor.execute(
                "DELETE FROM planos_estudo WHERE id = %s AND usuario_id = %s",
                (plano_id, usuario_id),
            )
            conn.commit()
            return "deleted"
        finally:
            cursor.close()

    def obter_dados_admin(self, conn: UnifiedConnection) -> dict[str, Any]:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id, nome, email, tipo, criado_em FROM usuarios ORDER BY id DESC"
            )
            usuarios_raw = cursor.fetchall()

            cursor.execute(
                """
                SELECT p.id, u.nome AS aluno, p.materia, p.objetivo, p.horas_disponiveis, p.assuntos,
                       p.fonte, p.usou_fallback, p.tokens_usados, p.criado_em
                FROM planos_estudo p
                JOIN usuarios u ON p.usuario_id = u.id
                ORDER BY p.id DESC
                """
            )
            planos_raw = cursor.fetchall()
        finally:
            cursor.close()

        usuarios = []
        for u in usuarios_raw:
            usuarios.append(
                {
                    "id": u["id"],
                    "nome": u["nome"],
                    "email": u["email"],
                    "tipo": u["tipo"],
                    "data_criacao": _format_timestamp(u.get("criado_em")),
                }
            )

        planos = []
        total_fallback = 0
        for p in planos_raw:
            usou_fb = bool(p.get("usou_fallback", 0))
            if usou_fb:
                total_fallback += 1
            planos.append(
                {
                    "id": p["id"],
                    "aluno": p["aluno"],
                    "materia": p["materia"],
                    "objetivo": p["objetivo"],
                    "horas_disponiveis": p["horas_disponiveis"],
                    "assuntos": _parse_assuntos(p.get("assuntos")),
                    "fonte": p.get("fonte") or ("fallback" if usou_fb else "ia"),
                    "usou_fallback": usou_fb,
                    "tokens_usados": p.get("tokens_usados", 0),
                    "data_criacao": _format_timestamp(p.get("criado_em")),
                }
            )

        return {
            "usuarios": usuarios,
            "planos": planos,
            "estatisticas": {
                "total_usuarios": len(usuarios),
                "total_planos": len(planos),
                "planos_recentes": planos[:5],
                "total_fallback": total_fallback,
            },
        }
