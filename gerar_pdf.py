"""Gera o relatorio tecnico PDF em formato ABNT do Desafio Sprint 08.

Regras ABNT aplicadas (NBR 14724/6027/10520):
- A4; margens topo 2 cm, esquerda 3 cm, direita 2 cm, inferior 2 cm.
- Arial 12, entrelinha 1,5, texto justificado, recuo de primeira linha 1,25 cm.
- Capa, sumario com paginas, cabecalho/rodape e numero de pagina.
- Citacoes autor-data e referencias em ordem alfabetica com recuo pendente.
- Plano de acao com 6 acoes e 15 passos do desafio.

Duas passadas: a primeira descobre as paginas dos capitulos; a segunda reescreve
o sumario com esses numeros (a paginacao nao muda porque o sumario continua em
uma pagina).
"""

from pathlib import Path
import re
import sys

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
OUTPUT_PDF = BASE_DIR / "alexandre_silva_santos_desafiosprint08.pdf"

AUTHOR = "Alexandre Silva Santos"
TITLE = "Organizador de Estudos com IA"
SUBTITLE = "Projeto Integrador - Desafio Sprint 08: Desenvolvimento de Aplicacao com IA"
INSTITUTION = "Ford Enter - Trilha Inteligencia Artificial"
CITY = "Bahia"
YEAR = "2026"

TOC_ENTRIES = [
    (0, "1  INTRODUCAO", "intro"),
    (0, "2  PLANEJAMENTO DA SOLUCAO", "planejamento"),
    (0, "3  ARQUITETURA, IMPLANTACAO E API", "arquitetura"),
    (0, "4  DOCUMENTACAO, TESTES E EVIDENCIAS", "evidencias"),
    (0, "5  APRESENTACAO E RESULTADOS", "apresentacao"),
    (0, "6  ENVIO FINAL E ENTREGA", "entrega"),
    (0, "7  CONCLUSOES", "conclusoes"),
    (0, "REFERENCIAS", "referencias"),
]


def _font_family() -> str:
    windows = Path(r"C:\Windows\Fonts")
    if (windows / "arial.ttf").exists():
        return "Arial"
    dejavu = Path("/usr/share/fonts/truetype/dejavu")
    if (dejavu / "DejaVuSans.ttf").exists():
        return "DejaVu"
    return "Helvetica"


def _register_fonts(pdf, family: str) -> None:
    windows = Path(r"C:\Windows\Fonts")
    if family == "Arial":
        pdf.add_font("Arial", "", fname=str(windows / "arial.ttf"))
        pdf.add_font("Arial", "B", fname=str(windows / "arialbd.ttf"))
        pdf.add_font("Arial", "I", fname=str(windows / "ariali.ttf"))
        bi = windows / "arialbi.ttf"
        pdf.add_font("Arial", "BI", fname=str(bi if bi.exists() else windows / "arialbd.ttf"))
        return
    dejavu = Path("/usr/share/fonts/truetype/dejavu")
    if family == "DejaVu":
        pdf.add_font("DejaVu", "", fname=str(dejavu / "DejaVuSans.ttf"))
        pdf.add_font("DejaVu", "B", fname=str(dejavu / "DejaVuSans-Bold.ttf"))
        pdf.add_font("DejaVu", "I", fname=str(dejavu / "DejaVuSans-Oblique.ttf"))
        pdf.add_font("DejaVu", "BI", fname=str(dejavu / "DejaVuSans-BoldOblique.ttf"))
        return
    # Helvetica e fonte nativa do FPDF; sem registro de TTF.


class ABNTFPDF:
    """FPDF com configuracao tipografica ABNT."""

    def __init__(self, family: str):
        from fpdf import FPDF  # type: ignore

        self.pdf = FPDF(orientation="P", unit="mm", format="A4")
        self.pdf.set_margins(30, 20, 20)
        self.pdf.set_auto_page_break(auto=True, margin=20)
        self.font_name = family
        _register_fonts(self.pdf, family)
        self.pdf.header = self.header
        self.pdf.footer = self.footer
        self.pdf.add_page()
        self.pdf.set_font(family, "", 12)
        self.pdf.set_text_color(30, 41, 59)

    # --- Cabeçalho e rodapé -------------------------------------------------
    def header(self) -> None:
        if self.pdf.page_no() == 1:
            return
        self.pdf.set_font(self.font_name, "I", 8)
        self.pdf.set_text_color(100, 116, 139)
        self.pdf.cell(0, 6, f"{TITLE} - Relatorio Tecnico", align="L")
        self.pdf.ln(5)
        self.pdf.set_draw_color(203, 213, 225)
        self.pdf.set_line_width(0.2)
        self.pdf.line(
            self.pdf.l_margin,
            self.pdf.get_y(),
            self.pdf.w - self.pdf.r_margin,
            self.pdf.get_y(),
        )
        self.pdf.ln(5)

    def footer(self) -> None:
        if self.pdf.page_no() == 1:
            return
        self.pdf.set_y(-18)
        self.pdf.set_font(self.font_name, "", 9)
        self.pdf.set_text_color(100, 116, 139)
        self.pdf.cell(0, 10, str(self.pdf.page_no()), align="C")

    # --- Componentes ---------------------------------------------------------
    def chapter(self, title: str) -> None:
        self.pdf.add_page()
        self.pdf.ln(8)
        self.pdf.set_font(self.font_name, "B", 20)
        self.pdf.set_text_color(15, 23, 42)
        self.pdf.multi_cell(0, 11, title, align="L")
        self.pdf.set_text_color(30, 41, 59)
        self.pdf.ln(3)
        self.pdf.set_draw_color(37, 99, 235)
        self.pdf.set_line_width(0.7)
        y = self.pdf.get_y()
        self.pdf.line(self.pdf.l_margin, y, self.pdf.l_margin + 60, y)
        self.pdf.ln(10)

    def section(self, title: str) -> None:
        self.pdf.ln(4)
        self.pdf.set_font(self.font_name, "B", 15)
        self.pdf.set_text_color(30, 41, 59)
        self.pdf.multi_cell(0, 8, title, align="L")
        self.pdf.ln(2)

    def subsection(self, title: str) -> None:
        self.pdf.ln(2)
        self.pdf.set_font(self.font_name, "B", 13)
        self.pdf.multi_cell(0, 7, title, align="L")
        self.pdf.ln(1)

    def paragraph(self, text: str, first_indent: bool = True) -> None:
        self.pdf.set_font(self.font_name, "", 12)
        self.pdf.set_text_color(30, 41, 59)
        self.pdf.set_x(self.pdf.l_margin + (12.5 if first_indent else 0))
        self.pdf.multi_cell(self._usable_width(), 6.4, text, align="J")
        self.pdf.set_x(self.pdf.l_margin)
        self.pdf.ln(1.5)

    def _usable_width(self) -> float:
        return self.pdf.w - self.pdf.get_x() - self.pdf.r_margin

    def bullet(self, text: str, marker: str = "\u2022") -> None:
        self.pdf.set_font(self.font_name, "", 12)
        self.pdf.set_text_color(30, 41, 59)
        self.pdf.set_x(self.pdf.l_margin + 12.5)
        self.pdf.cell(6, 6.4, marker)
        self.pdf.multi_cell(self._usable_width(), 6.4, text, align="J")
        self.pdf.set_x(self.pdf.l_margin)
        self.pdf.ln(1)

    def numbered(self, number: int, text: str) -> None:
        self.bullet(text, marker=f"{number}.")

    def reference(self, text: str) -> None:
        self.pdf.set_font(self.font_name, "", 11)
        self.pdf.set_text_color(30, 41, 59)
        self.pdf.set_x(self.pdf.l_margin + 12.5)
        self.pdf.multi_cell(self._usable_width(), 6.0, text, align="J")
        self.pdf.set_x(self.pdf.l_margin)
        self.pdf.ln(1)

    def code(self, text: str) -> None:
        self.pdf.set_font(self.font_name, "", 10)
        self.pdf.set_text_color(30, 41, 59)
        self.pdf.set_x(self.pdf.l_margin + 12.5)
        self.pdf.multi_cell(self._usable_width(), 5.5, text, align="L")
        self.pdf.set_x(self.pdf.l_margin)
        self.pdf.ln(2)

    def table(self, rows: list[list[str]]) -> None:
        if not rows:
            return
        ncols = max(len(row) for row in rows)
        widths = [self.pdf.epw / ncols] * ncols
        self.pdf.set_font(self.font_name, "", 9)
        self.pdf.set_text_color(30, 41, 59)
        for row in rows:
            self.pdf.set_x(self.pdf.l_margin)
            for i in range(ncols):
                cell = row[i] if i < len(row) else ""
                self.pdf.cell(widths[i], 7, cell[:70], border=1)
            self.pdf.ln()
        self.pdf.ln(2)

    def figure(self, image_path: Path, caption: str, source: str = "") -> None:
        if not image_path.exists():
            self.paragraph(f"[Imagem indisponivel: {image_path.name}]", first_indent=False)
            return
        self.pdf.ln(4)
        self.pdf.image(str(image_path), x=self.pdf.l_margin + 15, w=self.pdf.epw - 30)
        self.pdf.ln(3)
        self.pdf.set_font(self.font_name, "B", 11)
        self.pdf.set_text_color(15, 23, 42)
        self.pdf.cell(0, 7, caption, align="C")
        self.pdf.ln(9)
        if source:
            self.pdf.set_font(self.font_name, "I", 9)
            self.pdf.set_text_color(100, 116, 139)
            self.pdf.cell(0, 6, source, align="C")
            self.pdf.ln(4)
        self.pdf.set_text_color(30, 41, 59)

    def toc_entry(self, title: str, page: str, level: int = 0) -> None:
        self.pdf.set_font(self.font_name, "B" if level == 0 else "", 12 if level == 0 else 11)
        self.pdf.set_text_color(30, 41, 59)
        x = self.pdf.l_margin + level * 8
        self.pdf.set_x(x)
        page_text = str(page)
        page_w = self.pdf.get_string_width(page_text) + 4
        title_w = self.pdf.get_string_width(title)
        dots_w = self.pdf.epw - (x - self.pdf.l_margin) - title_w - page_w
        dot_w = max(self.pdf.get_string_width("."), 0.1)
        dots = "." * max(2, int(dots_w / dot_w))
        self.pdf.cell(self.pdf.epw - (x - self.pdf.l_margin) - page_w, 7, title + " " + dots, align="L")
        self.pdf.cell(page_w, 7, page_text, align="R")
        self.pdf.ln(7)


def _plain(text: str) -> str:
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    return text


def _clean_markdown(md_text: str, strip_numbers: bool = False) -> list[tuple[str, object]]:
    """Converte markdown simples em blocos para o relatorio."""
    blocks: list[tuple[str, object]] = []
    in_mermaid = False
    in_code = False
    code_lines: list[str] = []
    table_lines: list[str] = []

    def flush_table() -> None:
        nonlocal table_lines
        if not table_lines:
            return
        rows: list[list[str]] = []
        for line in table_lines:
            cells = [_plain(cell.strip()) for cell in line.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", cell) for cell in cells):
                continue
            rows.append(cells)
        if rows:
            blocks.append(("table", rows))
        table_lines = []

    for raw_line in md_text.splitlines():
        line = raw_line.strip()

        if in_mermaid:
            if line.startswith("```"):
                in_mermaid = False
                blocks.append(("p", "[Diagrama Mermaid disponivel na versao Markdown em docs/.]"))
            continue

        if in_code:
            if line.startswith("```"):
                if code_lines:
                    blocks.append(("code", "\n".join(code_lines)))
                code_lines = []
                in_code = False
            else:
                code_lines.append(line)
            continue

        if line.startswith("```mermaid"):
            flush_table()
            in_mermaid = True
            continue

        if line.startswith("```"):
            flush_table()
            in_code = True
            code_lines = []
            continue

        if line.startswith("|"):
            table_lines.append(line)
            continue

        if table_lines:
            flush_table()

        if not line or line == "---":
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            level = len(heading.group(1))
            title = heading.group(2).strip()
            if strip_numbers:
                title = re.sub(r"^\d+(?:\.\d+)*[.)]?\s+", "", title)
            blocks.append(("h1" if level == 1 else "h2" if level == 2 else "h3", _plain(title)))
            continue

        clean = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
        clean = re.sub(r"`([^`]*)`", r"\1", clean)
        if clean.startswith("- ") or clean.startswith("* "):
            blocks.append(("li", clean[2:].strip()))
        elif re.match(r"^\d+[.)]\s+", clean):
            blocks.append(("li", re.sub(r"^\d+[.)]\s+", "", clean)))
        else:
            blocks.append(("p", clean))

    flush_table()
    return blocks


def _load_docs() -> dict[str, str]:
    files = ["PLANEJAMENTO.md", "ARCHITECTURE.md", "API.md", "ETIQUETA_IA.md"]
    loaded: dict[str, str] = {}
    for fname in files:
        fpath = DOCS_DIR / fname
        loaded[fname] = fpath.read_text(encoding="utf-8") if fpath.exists() else f"# {fname}\n\nDocumento nao encontrado."
    return loaded


def _action_plan_blocks() -> list[tuple[str, object]]:
    return [
        ("h2", "Plano de acao: acoes 1 a 6 e passos 1 a 15"),
        ("p", "O desafio organiza o trabalho em acoes e passos. A lista abaixo registra a correspondencia entre o enunciado e a execucao entregue."),
        ("li", "ACAO 1 - Planejamento da solucao: Passo 1 (definir o problema de negocio); Passo 2 (requisitos funcionais e nao funcionais); Passo 3 (proposta da solucao e planejamento das atividades)."),
        ("li", "ACAO 2 - Desenvolvimento da aplicacao: Passo 4 (construir a aplicacao com tecnologias adequadas); Passo 5 (integrar recursos de IA); Passo 6 (implementar as funcionalidades principais)."),
        ("li", "ACAO 3 - Implantacao da solucao: o enunciado lista Passos 6, 7 e 8. O Passo 6 esta repetido na Acao 2; para manter 15 passos distintos, trata-se como Passo 7 (preparar o ambiente), Passo 8 (publicar) e Passo 9 (validar funcionamento, desempenho e acessibilidade)."),
        ("li", "ACAO 4 - Documentacao tecnica: Passo 10 (diagrama arquitetural); Passo 11 (documentar tecnologias); Passo 12 (registrar evidencias e resultados)."),
        ("li", "ACAO 5 - Apresentacao do projeto: Passo 13 (apresentar o problema); Passo 14 (demonstrar a solucao); Passo 15 (explicar resultados e oportunidades de evolucao)."),
        ("li", "ACAO 6 - Envio final: envio no AVA com link da aplicacao publicada, link do repositorio e o documento tecnico PDF no nome exigido (seunomecompleto_desafiosprint08.pdf), contendo planejamento, arquitetura, tecnologias, evidencias, testes e conclusoes."),
        ("p", "Nota metodologica: o enunciado original repete o rotulo 'Passo 6' na Acao 3 e desloca os rotulos seguintes. Esta entrega preserva os rotulos do desafio e registra a normalizacao para 15 passos distintos, sem apagar a informacao original."),
    ]


def _evidence_blocks() -> list[tuple[str, object]]:
    ev = BASE_DIR / "docs" / "evidencias"
    return [
        ("h2", "Evidencias visuais e execucao de testes"),
        ("p", "As capturas a seguir foram geradas em execucao local no navegador, com o banco SQLite de teste e o fallback deterministico de IA (ausencia de chave de API)."),
        ("figure", (str(ev / "03_login_cadastro.png"), "Figura 1 - Tela de login/cadastro com aceite LGPD.", "Fonte: autor, 2026.")),
        ("figure", (str(ev / "01_dashboard_aluno.png"), "Figura 2 - Painel do aluno, geracao de cronograma e historico.", "Fonte: autor, 2026.")),
        ("figure", (str(ev / "02_painel_admin.png"), "Figura 3 - Painel administrativo com metricas e usuarios.", "Fonte: autor, 2026.")),
        ("figure", (str(ev / "04_login_assuntos.png"), "Figura 4 - Tela de login com a opcao de manter conectado por 30 dias.", "Fonte: autor, 2026.")),
        ("figure", (str(ev / "07_materia_editavel.png"), "Figura 5 - Formulario unificado: campo de materia editavel com sugestoes, assuntos, objetivo e horas.", "Fonte: autor, 2026.")),
        ("figure", (str(ev / "05_plano_assuntos.png"), "Figura 6 - Plano gerado e historico com o assunto selecionado.", "Fonte: autor, 2026.")),
        ("h2", "Testes automatizados"),
        ("p", "A suite pytest valida validacao de entradas, fluxo de cadastro/login, geracao e persistencia de planos, exclusao, limites de requisicoes, caminho de IA com provedor simulado e fallback deterministico. Resultado real: 41 passed em 13.30s (python3 -m pytest -q)."),
        ("li", "Testes de validacao: materia/objetivo/horas, assuntos multiplos e limite de 10, senha minimamente forte, e-mail unico e aceite LGPD obrigatorio."),
        ("li", "Testes de integracao HTTP: cadastro, login (inclusive sessao permanente com 'lembrar'), geracao de plano com assuntos, historico, exclusao e painel administrativo."),
        ("li", "Testes de IA: provedor simulado, fallback deterministico e marcacao de fonte/tokens sem expor chaves."),
        ("h2", "Teste manual no navegador"),
        ("p", "Fluxo confirmado: cadastro com LGPD -> login com 'manter conectado' -> campo de materia editavel com sugestoes -> bloco de assuntos com tres itens no mesmo formulario -> geracao do cronograma -> historico com a lista de assuntos -> exclusao -> login administrativo -> painel. A demonstracao usou o fallback porque nao havia chave de API; o caminho OpenRouter/Gemini esta implementado e coberto por testes com provedor simulado."),
        ("h2", "Resultados e limitacoes"),
        ("p", "A aplicacao atende ao fluxo principal e aos criterios de aceite do desafio. Limitacoes: publicacao externa pendente (sem conta em Render/Railway), Docker nao executado neste ambiente e demonstracao em fallback por ausencia de chave. A arquitetura desacoplada permite evoluir para MySQL/PostgreSQL gerenciado, Redis e publicacao em nuvem."),
    ]


def _presentation_blocks() -> list[tuple[str, object]]:
    return [
        ("h2", "Estrutura da apresentacao"),
        ("li", "Problema identificado e contexto organizacional."),
        ("li", "Proposta da solucao e arquitetura geral."),
        ("li", "Demonstracao ao vivo: cadastro/login, campo de materia editavel com sugestoes, bloco de assuntos no mesmo formulario e geracao do cronograma."),
        ("li", "Resultados, evidencias e testes."),
        ("li", "Oportunidades de evolucao e limitacoes."),
        ("h2", "Resultados obtidos"),
        ("p", "O cronograma e gerado a partir de materia, objetivo, horas e um ou mais assuntos, e persistido no historico do aluno. O painel administrativo apresenta metricas de usuarios e planos. A interface inclui campo editavel de materias/tecnologias com sugestoes, bloco de assuntos no mesmo formulario com ate 10 itens, opcao de manter conectado por 30 dias e exclusao de planos."),
        ("h2", "Oportunidades de evolucao"),
        ("li", "Autenticacao federada (OAuth/SSO) e recuperacao de senha por e-mail."),
        ("li", "Banco de dados gerenciado, backups e migracoes versionadas."),
        ("li", "Cache/fila para geracao assincrona de cronogramas e monitoramento de custo de tokens."),
        ("li", "Bibliotecas vetoriais para recomendacao de materia e revisao humana configurada."),
    ]


def _delivery_blocks() -> list[tuple[str, object]]:
    return [
        ("h2", "Checklist de entrega no AVA"),
        ("li", "Link da aplicacao publicada: a publicacao externa esta pendente de decisao/conta (opcoes documentadas: tunnel temporario cloudflared, Render, Railway, PythonAnywhere ou Docker)."),
        ("li", "Link do repositorio: repositorio local inicializado com git (commits 8fa9bcc e 6119cc9); publicacao em GitHub pendente."),
        ("li", "Documento tecnico PDF: este arquivo, no nome exigido seunomecompleto_desafiosprint08.pdf, contendo planejamento, arquitetura, tecnologias, evidencias, testes e conclusoes."),
        ("li", "Apresentacao: deck apresentacao.html e este relatorio."),
        ("h2", "Como executar localmente"),
        ("li", "Python 3.10+; criar venv, instalar requirements, configurar .env (chaves opcionais) e executar python app.py."),
        ("li", "Abrir http://127.0.0.1:5000, criar conta com aceite LGPD e gerar o primeiro plano."),
        ("li", "Testes: python3 -m pytest -q (41 passed)."),
        ("h2", "Transparencia final"),
        ("p", "Nao ha URL publica ficticia declarada. A demo local e o fallback foram explicitamente marcados; a chave de IA e a publicacao exigem acoes do aluno/ambiente."),
    ]


def _conclusion_blocks() -> list[tuple[str, object]]:
    return [
        ("p", "O Organizador de Estudos com IA atende ao desafio ao entregar uma aplicacao web local-first, funcional e testada, com planejamento, arquitetura, integracao de IA (OpenRouter/Gemini ou fallback), validacao estrita, LGPD, evidencias e documentacao tecnica."),
        ("p", "As acoes 1 a 6 e os passos 1 a 15 foram contemplados no planejamento, na implementacao, na implantacao, na documentacao, na apresentacao e no envio. A interface inclui campo editavel de materia/tecnologia com sugestoes, bloco de assuntos multiplos no mesmo formulario e manutencao de sessao de 30 dias."),
        ("p", "Segue-se a evolucao para autenticacao federada, banco gerenciado, fila/cache e monitoramento, mantendo a revisao humana e a transparencia sobre o uso de IA."),
    ]


def build_pdf(path: Path, docs: dict[str, str], toc_pages: dict[str, int] | None = None, record: dict[str, int] | None = None) -> None:
    report = ABNTFPDF(_font_family())
    pdf = report.pdf

    # Capa
    pdf.ln(40)
    pdf.set_font(report.font_name, "B", 12)
    pdf.set_text_color(14, 116, 144)
    pdf.cell(0, 8, INSTITUTION, align="C")
    pdf.ln(18)
    pdf.set_font(report.font_name, "B", 24)
    pdf.set_text_color(15, 23, 42)
    pdf.multi_cell(0, 12, TITLE, align="C")
    pdf.ln(4)
    pdf.set_font(report.font_name, "", 14)
    pdf.set_text_color(51, 65, 85)
    pdf.multi_cell(0, 8, SUBTITLE, align="C")
    pdf.ln(24)
    pdf.set_font(report.font_name, "", 13)
    pdf.cell(0, 8, f"Aluno: {AUTHOR}", align="C")
    pdf.ln(12)
    pdf.cell(0, 8, f"{CITY}, {YEAR}", align="C")

    # Sumario
    pdf.add_page()
    pdf.set_font(report.font_name, "B", 20)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 12, "SUMARIO", align="L")
    pdf.ln(16)
    pdf.set_text_color(30, 41, 59)
    for level, title, key in TOC_ENTRIES:
        page = "—"
        if toc_pages and key in toc_pages:
            page = str(toc_pages[key])
        report.toc_entry(title, page, level)

    def add_chapter(number: str, title: str, key: str, blocks: list[tuple[str, object]]) -> None:
        report.chapter(f"{number}  {title}")
        if toc_pages is None and record is not None:
            record[key] = pdf.page_no()
        for kind, payload in blocks:
            if kind == "h1":
                report.section(str(payload))
            elif kind == "h2":
                report.subsection(str(payload))
            elif kind == "h3":
                report.subsection(str(payload))
            elif kind == "p":
                report.paragraph(str(payload))
            elif kind == "li":
                report.bullet(str(payload))
            elif kind == "code":
                report.code(str(payload))
            elif kind == "table":
                rows = payload if isinstance(payload, list) else []
                report.table([[str(c) for c in row] for row in rows])
            elif kind == "figure":
                figure_path, caption, source = payload  # type: ignore[misc]
                report.figure(Path(figure_path), caption, source)

    add_chapter(
        "1",
        "INTRODUCAO",
        "intro",
        [
            ("h2", "1.1 Objetivos"),
            ("p", "Este relatorio documenta o desenvolvimento do Organizador de Estudos com IA, aplicacao web para planejamento de estudos com apoio de inteligencia artificial. O trabalho atende ao Desafio 08 do Projeto Integrador da Ford Enter."),
            ("li", "Projetar uma aplicacao de IA a partir de uma necessidade real de negocio."),
            ("li", "Integrar modelos de IA a uma solucao funcional e segura."),
            ("li", "Implementar, testar, documentar e apresentar a solucao."),
            ("li", "Aplicar boas praticas de qualidade, governanca, etica e LGPD."),
            ("h2", "1.2 Problema e justificativa"),
            ("p", "Estudantes frequentemente enfrentam dificuldade para transformar prazos, materia e disponibilidade semanal em um plano realista. A aplicacao consolida materia, objetivo, horas e assuntos em um cronograma estruturado, com tecnicas de estudo e marcacao transparente da fonte da resposta."),
            ("p", "A IA e utilizada como apoio, nao como substituta de decisiones pedagogicas; o usuario pode revisar, excluir e regerar os planos."),
            ("h2", "1.3 Metodologia"),
            ("p", "Metodologia agile leve (ciclos, backlog e roadmap), com desenvolvimento incremental e testes automatizados. O ciclo segue as acoes 1 a 6 do desafio: planejamento, desenvolvimento, implantacao, documentacao, apresentacao e envio final."),
            ("li", "Acao 1: planejamento, requisitos, proposta e plano de acao."),
            ("li", "Acoes 2 e 3: desenvolvimento, integracao de IA, ambiente, publicacao e validacao."),
            ("li", "Acoes 4 a 6: documentacao, evidencias, apresentacao e entrega no AVA."),
            ("p", "A abordagem bibliografica segue a producao em IA (RUSSELL; NORVIG, 2013) e as praticas de arquitetura de software (FOWLER, 2002), com atencao a protecao de dados (BRASIL, 2018)."),
        ],
    )

    planejamento = _clean_markdown(docs["PLANEJAMENTO.md"], strip_numbers=True)
    add_chapter("2", "PLANEJAMENTO DA SOLUCAO", "planejamento", planejamento + _action_plan_blocks())

    arquitetura = _clean_markdown(docs["ARCHITECTURE.md"], strip_numbers=True)
    api = _clean_markdown(docs["API.md"], strip_numbers=True)
    add_chapter("3", "ARQUITETURA, IMPLANTACAO E API", "arquitetura", arquitetura + api)

    etica = _clean_markdown(docs["ETIQUETA_IA.md"], strip_numbers=True)
    add_chapter("4", "DOCUMENTACAO, TESTES E EVIDENCIAS", "evidencias", etica + _evidence_blocks())

    add_chapter("5", "APRESENTACAO E RESULTADOS", "apresentacao", _presentation_blocks())
    add_chapter("6", "ENVIO FINAL E ENTREGA", "entrega", _delivery_blocks())
    add_chapter("7", "CONCLUSOES", "conclusoes", _conclusion_blocks())

    report.chapter("REFERENCIAS")
    if toc_pages is None and record is not None:
        record["referencias"] = pdf.page_no()
    references = [
        "AMAZON WEB SERVICES (AWS). Responsible AI Guide. Seattle: AWS, 2026.",
        "BRASIL. Lei nº 13.709, de 14 de agosto de 2018. Lei Geral de Protecao de Dados Pessoais (LGPD). Brasilia, DF: Presidencia da Republica, 2018.",
        "FORD ENTER. Desafio 08: Projeto Integrador - Desenvolvimento de Aplicacao com IA. [S.l.]: [S.n.], 2026.",
        "FOWLER, Martin. Patterns of Enterprise Application Architecture. Boston: Addison-Wesley Professional, 2002.",
        "GRINBERG, Miguel. Flask Web Development. 2. ed. Sebastopol, CA: O'Reilly Media, 2018.",
        "KLEPPMANN, Martin. Designing Data-Intensive Applications. Sebastopol, CA: O'Reilly Media, 2017.",
        "RUSSELL, Stuart; NORVIG, Peter. Intelligence: A Modern Approach. 3. ed. Rio de Janeiro: LTC, 2013.",
        "SCHWABER, Ken; SUTHERLAND, Jeff. Scrum: o artefato do time agil. Rio de Janeiro: DVS Editora, 2020.",
    ]
    for item in references:
        report.reference(item)

    pdf.output(str(path))


def main() -> int:
    docs = _load_docs()
    record: dict[str, int] = {}
    build_pdf(OUTPUT_PDF, docs, toc_pages=None, record=record)
    if record:
        build_pdf(OUTPUT_PDF, docs, toc_pages=record, record=None)
    print(f"PDF gerado em ABNT: {OUTPUT_PDF} ({OUTPUT_PDF.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())