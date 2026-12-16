"""Gerador do relatorio tecnico PDF do Desafio Sprint 08 (Ford Enter AI).

Le os documentos em docs/ (PLANEJAMENTO.md, ARCHITECTURE.md, API.md, ETIQUETA_IA.md)
e gera o arquivo alexandre_silva_santos_desafiosprint08.pdf na raiz do projeto.
Utiliza fpdf2/fpdf quando disponivel, com fallback em biblioteca padrao Python.
"""

from pathlib import Path
import re
import sys

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
OUTPUT_PDF = BASE_DIR / "alexandre_silva_santos_desafiosprint08.pdf"

AUTHOR = "Alexandre Silva Santos"
PROJECT_TITLE = "Organizador de Estudos com IA"
PROGRAM = "Ford Enter - Trilha Inteligencia Artificial | Sprint 08"


def _sanitize_latin1(text: str) -> str:
    replacements = {
        "—": "-",
        "–": "-",
        "‘": "'",
        "’": "'",
        "“": '"',
        "”": '"',
        "•": "-",
        "→": "->",
        "←": "<-",
        "≈": "~",
        "≤": "<=",
        "≥": ">=",
        "º": "o",
        "ª": "a",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _clean_markdown(md_text: str) -> list[tuple[str, str]]:
    """Converte markdown simples em blocos ('h1'|'h2'|'p'|'li', texto), removendo blocos mermaid."""
    blocks: list[tuple[str, str]] = []
    in_mermaid = False
    in_code = False
    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if line.startswith("```mermaid"):
            in_mermaid = True
            blocks.append(("p", "[Diagrama Mermaid disponivel na versao Markdown em docs/]"))
            continue
        if in_mermaid:
            if line.startswith("```"):
                in_mermaid = False
            continue
        if line.startswith("```"):
            in_code = not in_code
            continue
        if not line or line == "---":
            continue
        if line.startswith("| :---") or line.startswith("|:---"):
            continue
        clean = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
        clean = re.sub(r"`([^`]*)`", r"\1", clean)
        if clean.startswith("# "):
            blocks.append(("h1", clean[2:].strip()))
        elif clean.startswith("## "):
            blocks.append(("h2", clean[3:].strip()))
        elif clean.startswith("### "):
            blocks.append(("h2", clean[4:].strip()))
        elif clean.startswith("- ") or clean.startswith("* "):
            blocks.append(("li", clean[2:].strip()))
        else:
            blocks.append(("p", clean))
    return blocks


def _load_docs() -> dict[str, str]:
    files = [
        "PLANEJAMENTO.md",
        "ARCHITECTURE.md",
        "API.md",
        "ETIQUETA_IA.md",
    ]
    loaded: dict[str, str] = {}
    for fname in files:
        fpath = DOCS_DIR / fname
        if fpath.exists():
            loaded[fname] = fpath.read_text(encoding="utf-8")
        else:
            loaded[fname] = f"# {fname}\n\nDocumento nao encontrado em {fpath}."
    return loaded


def _build_sections(docs: dict[str, str]) -> list[tuple[str, list[tuple[str, str]]]]:
    return [
        ("1. Planejamento e Escopo do Projeto", _clean_markdown(docs["PLANEJAMENTO.md"])),
        ("2. Arquitetura e Fluxo de IA", _clean_markdown(docs["ARCHITECTURE.md"])),
        ("3. Tecnologias e Contrato da API", _clean_markdown(docs["API.md"])),
        ("4. Etica em IA, Governanca e LGPD", _clean_markdown(docs["ETIQUETA_IA.md"])),
        (
            "5. Implantacao, Evidencias e Testes",
            [
                ("h2", "5.1 Status de Implantacao"),
                ("li", "Execucao local: validada em ambiente Windows sem privilegios administrativos (venv + pip + SQLite)."),
                ("li", "Publicacao externa: pendente / decisao do aluno (opcoes documentadas: tunel temporario cloudflared, Render, Railway, PythonAnywhere ou Docker opcional)."),
                ("li", "Docker / docker-compose: arquivos fornecidos como opcao; nao executados nem validados neste ambiente."),
                ("li", "Link do repositorio: repositorio local inicializado com git; publicacao em GitHub pendente (sem remoto configurado)."),
                ("h2", "5.2 Evidencias Visuais e Execucao de Testes"),
                ("li", "Captura de tela - Login/Cadastro LGPD: docs/evidencias/03_login_cadastro.png."),
                ("li", "Captura de tela - Geracao de Cronograma (com marcador [fonte: fallback]) e historico: docs/evidencias/01_dashboard_aluno.png."),
                ("li", "Captura de tela - Painel Administrativo (metricas e usuarios): docs/evidencias/02_painel_admin.png."),
                ("li", "Testes: 30 passed em 7.82s (python3 -m pytest -q), cobrindo validacao, servico de IA (incluindo fallback) e integracao HTTP com app.test_client()."),
                ("li", "Teste manual no navegador: cadastro com LGPD -> login -> geracao de plano -> historico -> exclusao -> login admin -> painel, todos confirmados em http://127.0.0.1:5001."),
                ("li", "Transparencia sobre IA: o aluno nao possui chave de API, portanto a demonstracao usou o fallback deterministico; o caminho OpenRouter/Gemini esta implementado e coberto por testes com provedor simulado."),
            ],
        ),
        (
            "6. Conclusoes e Referencias (ABNT)",
            [
                ("h2", "6.1 Conclusoes"),
                ("p", "O Organizador de Estudos com IA atende aos objetivos do Projeto Integrador Sprint 08 ao entregar uma aplicacao web local-first funcional, com integracao de IA via OpenRouter, validacao estrita via Pydantic, fallback deterministico local e conformidade com a LGPD."),
                ("p", "A arquitetura desacoplada permite evolucao futura para banco MySQL/PostgreSQL gerenciado, cache em Redis e publicacao em nuvem conforme decisao do aluno."),
                ("h2", "6.2 Referencias Bibliograficas (ABNT)"),
                ("li", "AMAZON WEB SERVICES (AWS). Responsible AI Guide. Seattle: AWS, 2026."),
                ("li", "BRASIL. Lei no 13.709, de 14 de agosto de 2018. Lei Geral de Protecao de Dados Pessoais (LGPD). Brasilia, DF: Presidencia da Republica, 2018."),
                ("li", "FOWLER, Martin. Patterns of enterprise application architecture. Boston: Addison-Wesley Professional, 2002."),
                ("li", "GRINBERG, Miguel. Flask web development. 2. ed. Sebastopol, CA: O'Reilly Media, 2018."),
                ("li", "KLEPPMANN, Martin. Designing data-intensive applications. Sebastopol, CA: O'Reilly Media, 2017."),
                ("li", "RUSSELL, Stuart; NORVIG, Peter. Inteligencia artificial. 3. ed. Rio de Janeiro: LTC, 2013."),
                ("li", "SCHWABER, Ken; SUTHERLAND, Jeff. Guia do Scrum. [S.l.]: Scrum.org, 2020."),
            ],
        ),
    ]


def generate_with_fpdf(sections: list[tuple[str, list[tuple[str, str]]]]) -> Path:
    from fpdf import FPDF  # type: ignore

    class ReportPDF(FPDF):
        def header(self) -> None:
            if self.page_no() == 1:
                return
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(100, 116, 139)
            self.cell(self.epw, 6, _sanitize_latin1(f"{PROJECT_TITLE} - {AUTHOR}"), align="R")
            self.ln(7)
            self.set_x(self.l_margin)

        def footer(self) -> None:
            self.set_y(-14)
            self.set_font("Helvetica", "I", 8)
            self.set_text_color(100, 116, 139)
            self.cell(self.epw, 8, f"Pagina {self.page_no()}", align="C")

    pdf = ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.set_margins(18, 18, 18)

    def write_block(h: float, text: str, align: str = "L") -> None:
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, h, text, align=align)

    # Capa
    pdf.add_page()
    pdf.ln(38)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(14, 116, 144)
    write_block(8, _sanitize_latin1(PROGRAM), align="C")
    pdf.ln(8)
    pdf.set_font("Helvetica", "B", 22)
    pdf.set_text_color(15, 23, 42)
    write_block(12, _sanitize_latin1(PROJECT_TITLE), align="C")
    pdf.ln(6)
    pdf.set_font("Helvetica", "", 13)
    pdf.set_text_color(51, 65, 85)
    write_block(8, _sanitize_latin1("Relatorio Tecnico de Entrega - Desafio Sprint 08"), align="C")
    pdf.ln(28)
    pdf.set_font("Helvetica", "B", 12)
    write_block(8, _sanitize_latin1(f"Aluno: {AUTHOR}"), align="C")
    pdf.set_font("Helvetica", "", 11)
    write_block(8, _sanitize_latin1("Execucao local validada (Windows / SQLite) | Publicacao: pendente / decisao do aluno"), align="C")

    # Sumario
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(15, 23, 42)
    write_block(10, "Sumario")
    pdf.ln(4)
    pdf.set_font("Helvetica", "", 11)
    for sec_title, _ in sections:
        write_block(8, _sanitize_latin1(sec_title))

    # Conteudo
    for sec_title, blocks in sections:
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 15)
        pdf.set_text_color(14, 116, 144)
        write_block(9, _sanitize_latin1(sec_title))
        pdf.ln(3)
        for kind, text in blocks:
            safe = _sanitize_latin1(text)
            if kind == "h1":
                pdf.ln(2)
                pdf.set_font("Helvetica", "B", 12)
                pdf.set_text_color(15, 23, 42)
                write_block(7, safe)
            elif kind == "h2":
                pdf.ln(2)
                pdf.set_font("Helvetica", "B", 11)
                pdf.set_text_color(30, 41, 59)
                write_block(6.5, safe)
            elif kind == "li":
                pdf.set_font("Helvetica", "", 10)
                pdf.set_text_color(51, 65, 85)
                write_block(5.5, f"- {safe}")
            else:
                pdf.set_font("Helvetica", "", 10)
                pdf.set_text_color(51, 65, 85)
                write_block(5.5, safe)
            pdf.ln(1)

    pdf.output(str(OUTPUT_PDF))
    return OUTPUT_PDF


def generate_with_stdlib(sections: list[tuple[str, list[tuple[str, str]]]]) -> Path:
    """Fallback minimo em biblioteca padrao caso fpdf/reportlab nao esteja instalado."""
    lines: list[str] = [
        f"{PROGRAM}",
        f"{PROJECT_TITLE} - {AUTHOR}",
        "============================================================",
    ]
    for sec_title, blocks in sections:
        lines.append("")
        lines.append(sec_title)
        lines.append("-" * len(sec_title))
        for _, text in blocks:
            lines.append(_sanitize_latin1(text)[:95])

    pages_lines = [lines[i:i + 48] for i in range(0, len(lines), 48)] or [[PROJECT_TITLE]]
    objects: list[bytes] = []
    # 1: Catalog, 2: Pages, 3: Font
    objects.append(b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n")
    kid_ids = []
    next_id = 4
    page_objs: list[bytes] = []
    for page in pages_lines:
        content_parts = ["BT", "/F1 10 Tf", "50 780 Td", "14 TL"]
        for ln in page:
            esc = _sanitize_latin1(ln).replace("\\", "\\\\").replace("(", r"\(").replace(")", r"\)")
            content_parts.append(f"({esc}) Tj T*")
        content_parts.append("ET")
        stream = "\n".join(content_parts).encode("latin-1", errors="replace")
        page_id = next_id
        content_id = next_id + 1
        next_id += 2
        kid_ids.append(f"{page_id} 0 R")
        page_objs.append(
            f"{page_id} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >> endobj\n".encode("ascii")
        )
        page_objs.append(
            f"{content_id} 0 obj << /Length {len(stream)} >> stream\n".encode("ascii")
            + stream
            + b"\nendstream endobj\n"
        )
    objects.append(f"2 0 obj << /Type /Pages /Kids [{' '.join(kid_ids)}] /Count {len(kid_ids)} >> endobj\n".encode("ascii"))
    objects.append(b"3 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n")
    objects.extend(page_objs)

    pdf_bytes = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf_bytes))
        pdf_bytes.extend(obj)
    xref_pos = len(pdf_bytes)
    pdf_bytes.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        pdf_bytes.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf_bytes.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    OUTPUT_PDF.write_bytes(bytes(pdf_bytes))
    return OUTPUT_PDF


def main() -> int:
    docs = _load_docs()
    sections = _build_sections(docs)
    try:
        out = generate_with_fpdf(sections)
        engine = "fpdf2"
    except ImportError:
        out = generate_with_stdlib(sections)
        engine = "stdlib"
    size = out.stat().st_size
    print(f"PDF gerado ({engine}): {out} ({size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
