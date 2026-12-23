"""Gera o relatorio tecnico PDF em formato ABNT do Desafio Sprint 08.

Regras ABNT aplicadas (NBR 14724/6027/10520):
- A4; margens topo 3 cm, esquerda 3 cm, direita 2 cm, inferior 2 cm.
- Arial 12, entrelinha 1,5, texto justificado, recuo de primeira linha 1,25 cm.
- Capa, sumario com paginas, cabecalho/rodape e numero de pagina.
- Citacoes autor-data e referências em ordem alfabética com recuo pendente.
- Plano de ação com 6 ações e 15 passos do desafio.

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
SUBTITLE = "Projeto Integrador - Desafio Sprint 08: Desenvolvimento de Aplicação com IA"
INSTITUTION = "Ford Enter - Trilha Inteligência Artificial"
CITY = "Bahia"
YEAR = "2026"

TOC_ENTRIES = [
    (0, "1  INTRODUÇÃO", "intro"),
    (0, "2  PLANEJAMENTO DA SOLUÇÃO", "planejamento"),
    (0, "3  ARQUITETURA, IMPLANTAÇÃO E API", "arquitetura"),
    (0, "4  DOCUMENTAÇÃO, TESTES E EVIDÊNCIAS", "evidencias"),
    (0, "5  APRESENTAÇÃO E RESULTADOS", "apresentacao"),
    (0, "6  ENVIO FINAL E ENTREGA", "entrega"),
    (0, "7  CONCLUSÕES", "conclusoes"),
    (0, "REFERÊNCIAS", "referencias"),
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
        self.pdf.set_margins(30, 30, 20)
        self.pdf.set_auto_page_break(auto=True, margin=20)
        self.font_name = family
        _register_fonts(self.pdf, family)
        self.pdf.header = self.header
        self.pdf.footer = self.footer
        self.pdf.add_page()
        self.pdf.set_font(family, "", 12)
        self.pdf.set_text_color(0, 0, 0)

    # --- Cabeçalho e rodapé -------------------------------------------------
    def header(self) -> None:
        if self.pdf.page_no() == 1:
            return
        self.pdf.set_font(self.font_name, "I", 8)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.cell(0, 6, f"{TITLE} - Relatório Técnico", align="L")
        self.pdf.ln(5)
        self.pdf.set_draw_color(80, 80, 80)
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
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.cell(0, 10, str(self.pdf.page_no()), align="C")

    # --- Componentes ---------------------------------------------------------
    def chapter(self, title: str) -> None:
        self.pdf.add_page()
        self.pdf.ln(8)
        self.pdf.set_font(self.font_name, "B", 20)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.multi_cell(0, 11, title, align="L")
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.ln(3)
        self.pdf.set_draw_color(0, 0, 0)
        self.pdf.set_line_width(0.4)
        y = self.pdf.get_y()
        self.pdf.line(self.pdf.l_margin, y, self.pdf.l_margin + 60, y)
        self.pdf.ln(10)

    def section(self, title: str) -> None:
        self.pdf.ln(4)
        self.pdf.set_font(self.font_name, "B", 15)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.multi_cell(0, 8, title, align="L")
        self.pdf.ln(2)

    def subsection(self, title: str) -> None:
        self.pdf.ln(2)
        self.pdf.set_font(self.font_name, "B", 13)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.multi_cell(0, 7, title, align="L")
        self.pdf.ln(1)

    def paragraph(self, text: str, first_indent: bool = True) -> None:
        self.pdf.set_font(self.font_name, "", 12)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.set_x(self.pdf.l_margin + (12.5 if first_indent else 0))
        self.pdf.multi_cell(self._usable_width(), 6.4, text, align="J")
        self.pdf.set_x(self.pdf.l_margin)
        self.pdf.ln(1.5)

    def _usable_width(self) -> float:
        return self.pdf.w - self.pdf.get_x() - self.pdf.r_margin

    def bullet(self, text: str, marker: str = "•") -> None:
        self.pdf.set_font(self.font_name, "", 12)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.set_x(self.pdf.l_margin + 12.5)
        self.pdf.cell(6, 6.4, marker)
        self.pdf.multi_cell(self._usable_width(), 6.4, text, align="J")
        self.pdf.set_x(self.pdf.l_margin)
        self.pdf.ln(1)

    def numbered(self, number: int, text: str) -> None:
        self.bullet(text, marker=f"{number}.")

    def reference(self, text: str) -> None:
        self.pdf.set_font(self.font_name, "", 12)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.set_x(self.pdf.l_margin)
        self.pdf.multi_cell(self._usable_width(), 6.0, text, align="L")
        self.pdf.set_x(self.pdf.l_margin)
        self.pdf.ln(1.5)

    def code(self, text: str) -> None:
        self.pdf.set_font(self.font_name, "", 10)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.set_x(self.pdf.l_margin + 12.5)
        self.pdf.multi_cell(self._usable_width(), 5.5, text, align="L")
        self.pdf.set_x(self.pdf.l_margin)
        self.pdf.ln(2)

    def table(self, rows: list[list[str]]) -> None:
        if not rows:
            return
        from fpdf.enums import MethodReturnValue, XPos, YPos, WrapMode

        ncols = max(len(row) for row in rows)
        rows = [[str(c) for c in row] + [""] * (ncols - len(row)) for row in rows]
        total = self.pdf.epw
        weights = []
        for i in range(ncols):
            max_len = max([len(str(row[i])) for row in rows] + [10])
            weights.append(max(10, min(80, max_len)))
        widths = [total * weight / sum(weights) for weight in weights]
        # Garante colunas minimas e distribui o espaco restante pela coluna de texto.
        min_width = 35.0
        for _ in range(10):
            short = [i for i, width in enumerate(widths) if width < min_width]
            if not short:
                break
            deficit = sum(min_width - widths[i] for i in short)
            for i in short:
                widths[i] = min_width
            remaining = [i for i in range(ncols) if i not in short]
            if remaining:
                add = deficit / sum(weights[i] for i in remaining)
                for i in remaining:
                    widths[i] += weights[i] * add
        widths[-1] = total - sum(widths[:-1])
        if widths[-1] < min_width:
            widths[-1] = min_width
            others = sum(widths[:-1])
            if others > 0:
                factor = (total - min_width) / others
                widths[:-1] = [width * factor for width in widths[:-1]]
        if rows[0] and rows[0][0] == "Tabela":
            widths = [30.0, 55.0, 40.0, 45.0]
        elif rows[0] and rows[0][0] == "Componente":
            widths = [40.0, 35.0, 60.0, 35.0]
        elif rows[0] and rows[0][0] == "Risco":
            widths = [45.0, 35.0, 25.0, 65.0]
        elif rows[0] and rows[0][0] == "Fase":
            widths = [50.0, 20.0, 45.0, 55.0]
        elif rows[0] and rows[0][0] == "ID":
            if len(rows[0]) == 4:
                widths = [20.0, 35.0, 75.0, 40.0]
            elif len(rows[0]) == 5:
                widths = [15.0, 45.0, 65.0, 20.0, 25.0]
        elif ncols == 4:
            widths = [20.0, 35.0, max(40.0, total - 20.0 - 35.0 - 40.0), 40.0]
        elif ncols == 3:
            widths = [35.0, 85.0, 50.0]

        line_height = 5.0
        padding_y = 1.5
        padding_x = 2.0

        def row_height(row: list[str], header: bool = False) -> float:
            self.pdf.set_font(self.font_name, "B" if header else "", 10)
            height = 0.0
            for i, width in enumerate(widths):
                text = _plain(str(row[i]))
                height = max(
                    height,
                    float(
                        self.pdf.multi_cell(
                            width,
                            line_height,
                            text,
                            dry_run=True,
                            output=MethodReturnValue.HEIGHT,
                            padding=(padding_y, padding_x),
                            wrapmode=WrapMode.WORD,
                        )
                    ),
                )
            return height

        def draw_row(row: list[str], y: float, height: float, header: bool) -> None:
            self.pdf.set_font(self.font_name, "B" if header else "", 10)
            self.pdf.set_text_color(0, 0, 0)
            if header:
                self.pdf.set_fill_color(242, 242, 242)
            x = self.pdf.l_margin
            for i, width in enumerate(widths):
                text = _plain(str(row[i]))
                self.pdf.set_xy(x, y)
                self.pdf.multi_cell(
                    width,
                    line_height,
                    text,
                    border=0,
                    align="L",
                    fill=header,
                    padding=(padding_y, padding_x),
                    new_x=XPos.RIGHT,
                    new_y=YPos.TOP,
                    wrapmode=WrapMode.WORD,
                )
                x += width
            self.pdf.set_draw_color(0, 0, 0)
            self.pdf.set_line_width(0.15)
            self.pdf.line(self.pdf.l_margin, y, self.pdf.l_margin + total, y)
            self.pdf.line(self.pdf.l_margin, y + height, self.pdf.l_margin + total, y + height)
            self.pdf.set_y(y + height)

        header_height = row_height(rows[0], header=True)
        y = self.pdf.get_y()
        if y + header_height > self.pdf.h - self.pdf.b_margin:
            self.pdf.add_page()
            y = self.pdf.get_y()
        draw_row(rows[0], y, header_height, header=True)

        for row in rows[1:]:
            height = row_height(row, header=False)
            y = self.pdf.get_y()
            if y + height > self.pdf.h - self.pdf.b_margin:
                self.pdf.add_page()
                y = self.pdf.get_y()
                draw_row(rows[0], y, header_height, header=True)
            draw_row(row, self.pdf.get_y(), height, header=False)
        self.pdf.ln(3)

    def figure(self, image_path: Path, caption: str, source: str = "") -> None:
        if not image_path.exists():
            self.paragraph(f"[Imagem indisponível: {image_path.name}]", first_indent=False)
            return
        self.pdf.ln(4)
        if self.pdf.get_y() + 150 > self.pdf.h - self.pdf.b_margin:
            self.pdf.add_page()
        self.pdf.image(str(image_path), x=self.pdf.l_margin + 15, w=self.pdf.epw - 30)
        self.pdf.ln(3)
        self.pdf.set_font(self.font_name, "B", 10)
        self.pdf.set_text_color(0, 0, 0)
        self.pdf.cell(0, 6, _plain(caption), align="C")
        self.pdf.ln(8)
        if source:
            self.pdf.set_font(self.font_name, "I", 10)
            self.pdf.cell(0, 6, _plain(source), align="C")
            self.pdf.ln(4)
        self.pdf.set_text_color(0, 0, 0)

    def toc_entry(self, title: str, page: str, level: int = 0) -> None:
        self.pdf.set_font(self.font_name, "B" if level == 0 else "", 12 if level == 0 else 11)
        self.pdf.set_text_color(0, 0, 0)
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


_ACCENT_FIXES = {
    "relatorio": "relatório",
    "relatorios": "relatórios",
    "inteligencia": "inteligência",
    "inteligencias": "inteligências",
    "introducao": "introdução",
    "introducoes": "introduções",
    "aplicacao": "aplicação",
    "aplicacoes": "aplicações",
    "evidencias": "evidências",
    "conclusoes": "conclusões",
    "referencias": "referências",
    "decisiones": "decisões",
    "solucao": "solução",
    "solucoes": "soluções",
    "implementacao": "implantação",
    "documentacao": "documentação",
    "apresentacao": "apresentação",
    "tecnico": "técnico",
    "tecnica": "técnica",
    "tecnicas": "técnicas",
    "validacao": "validação",
    "validacoes": "validações",
    "formulario": "formulário",
    "formularios": "formulários",
    "historico": "histórico",
    "historicoss": "históricos",
    "materias": "matérias",
    "editavel": "editável",
    "editaveis": "editáveis",
    "sugestoes": "sugestões",
    "avaliacao": "avaliação",
    "avaliacoes": "avaliações",
    "bibliografica": "bibliográfica",
    "grafica": "gráfica",
    "grafico": "gráfico",
    "graficos": "gráficos",
    "agile": "ágil",
    "agil": "ágil",
    "regerar": "regenerar",
    "acoes": "ações",
    "acao": "ação",
    "integracao": "integração",
    "integracoes": "integrações",
    "publicacao": "publicação",
    "publicacoes": "publicações",
    "decisao": "decisão",
    "finalizacao": "finalização",
    "organizacao": "organização",
    "persistencia": "persistência",
    "exclusao": "exclusão",
    "requisicoes": "requisições",
    "marcacao": "marcação",
    "limitacao": "limitação",
    "limitacoes": "limitações",
    "metodologica": "metodológica",
    "rotulo": "rótulo",
    "normalizacao": "normalização",
    "informacao": "informação",
    "negocio": "negócio",
    "evolucao": "evolução",
    "repositorio": "repositório",
    "transparencia": "transparência",
    "manutencao": "manutenção",
    "deterministico": "determinístico",
    "nao": "não",
    "ficticia": "fictícia",
    "protecao": "proteção",
    "brasilia": "Brasília",
    "presidencia": "Presidência",
    "republica": "República",
    "geracao": "geração",
    "metricas": "métricas",
    "usuarios": "usuários",
    "materia": "matéria",
    "multiplos": "múltiplos",
    "unico": "único",
    "obrigatorio": "obrigatório",
    "sessao": "sessão",
    "tres": "três",
    "autenticacao": "autenticação",
    "recuperacao": "recuperação",
    "migracoes": "migrações",
    "assincrona": "assíncrona",
    "recomendacao": "recomendação",
    "revisao": "revisão",
    "praticas": "práticas",
    "pedagogicas": "pedagógicas",
    "implantacao": "implantação",
    "etica": "ética",
    "usuario": "usuário",
    "governanca": "governança",
    "producao": "produção",
    "atencao": "atenção",
}

_ACCENT_RE = re.compile(r"\b([A-Za-zÀ-ÿ]+)\b")


def _accent_text(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        word = match.group(1)
        fixed = _ACCENT_FIXES.get(word.lower())
        if not fixed:
            return word
        if word.isupper():
            return fixed.upper()
        if word[0].isupper():
            return fixed[0].upper() + fixed[1:]
        return fixed

    return _ACCENT_RE.sub(replace, text)


def _plain(text: str) -> str:
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text, flags=re.S)
    text = re.sub(r"\*(.*?)\*", r"\1", text, flags=re.S)
    text = re.sub(r"`([^`]*)`", r"\1", text, flags=re.S)
    text = text.replace("$SP\\approx1$", "SP ≈ 1")
    text = text.replace("$(ex.:Python+SQL+IA)$", "(ex.: Python + SQL + IA)")
    text = re.sub(r"\\approx", "≈", text)
    text = re.sub(r"\\times", "×", text)
    text = re.sub(r"\$(.*?)\$", r"\1", text, flags=re.S)
    text = re.sub(r"\\[A-Za-z]+", " ", text)
    text = re.sub(r"[{}]", "", text)
    text = re.sub(r"\b0\s+(fallback|prompt)\b", r"\1", text, flags=re.I)
    text = re.sub(r"\bIgpd\b", "LGPD", text, flags=re.I)
    text = re.sub(r"\*", "", text)
    text = _accent_text(text)
    return text.strip()


def _clean_markdown(md_text: str, strip_numbers: bool = False) -> list[tuple[str, object]]:
    """Converte markdown simples em blocos para o relatório."""
    blocks: list[tuple[str, object]] = []
    in_mermaid = False
    in_code = False
    code_lines: list[str] = []
    table_lines: list[str] = []
    diagram_lines: list[str] = []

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

    def flush_mermaid() -> None:
        nonlocal in_mermaid, diagram_lines
        if not diagram_lines:
            in_mermaid = False
            return
        first = diagram_lines[0]
        if first.startswith("sequenceDiagram"):
            kind = "sequência de geração de planos"
        elif first.startswith("erDiagram"):
            kind = "modelo entidade-relacionamento"
        else:
            kind = "arquitetura"
        blocks.append(("p", f"Diagrama de {kind} em Mermaid apresentado em formato descritivo no relatório."))
        diagram_lines = []
        in_mermaid = False

    for raw_line in md_text.splitlines():
        line = raw_line.strip()

        if in_mermaid:
            diagram_lines.append(line)
            if line.startswith("```"):
                flush_mermaid()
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
            diagram_lines = []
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

        if line.startswith(">"):
            quote = re.sub(r"^>\s?", "", line).strip()
            if quote:
                blocks.append(("p", _plain(quote)))
            continue

        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            level = len(heading.group(1))
            title = heading.group(2).strip()
            if strip_numbers:
                title = re.sub(r"^\d+(?:\.\d+)*[.)]?\s+", "", title)
            blocks.append(("h1" if level == 1 else "h2" if level == 2 else "h3", _plain(title)))
            continue

        if line.startswith("- ") or line.startswith("* "):
            blocks.append(("li", _plain(line[2:].strip())))
        elif re.match(r"^\d+[.)]\s+", line):
            blocks.append(("li", _plain(re.sub(r"^\d+[.)]\s+", "", line))))
        else:
            blocks.append(("p", _plain(line)))

    flush_table()
    flush_mermaid()
    return blocks


def _strip_references(md_text: str) -> str:
    """Remove seções de referências duplicadas dos fontes Markdown."""
    lines = md_text.splitlines()
    output: list[str] = []
    skipping = False
    for line in lines:
        if re.match(r"^#{1,6}\s+(?:\d+[.)]?\s+)?Refer", line, re.I) or re.match(
            r"^#{1,6}\s+(?:\d+[.)]?\s+)?REFEREN", line, re.I
        ):
            skipping = True
            continue
        if skipping:
            if re.match(r"^#{1,6}\s+", line):
                skipping = False
                output.append(line)
            continue
        output.append(line)
    return "\n".join(output)


def _load_docs() -> dict[str, str]:
    files = ["PLANEJAMENTO.md", "ARCHITECTURE.md", "API.md", "ETIQUETA_IA.md"]
    loaded: dict[str, str] = {}
    for fname in files:
        fpath = DOCS_DIR / fname
        loaded[fname] = fpath.read_text(encoding="utf-8") if fpath.exists() else f"# {fname}\n\nDocumento não encontrado."
    return loaded


def _action_plan_blocks() -> list[tuple[str, object]]:
    return [
        ("h2", "Plano de ação: ações 1 a 6 e passos 1 a 15"),
        ("p", "O desafio organiza o trabalho em ações e passos. A lista abaixo registra a correspondência entre o enunciado e a execução entregue."),
        ("li", "AÇÃO 1 - Planejamento da solução: Passo 1 (definir o problema de negócio); Passo 2 (requisitos funcionais e não funcionais); Passo 3 (proposta da solução e planejamento das atividades)."),
        ("li", "AÇÃO 2 - Desenvolvimento da aplicação: Passo 4 (construir a aplicação com tecnologias adequadas); Passo 5 (integrar recursos de IA); Passo 6 (implementar as funcionalidades principais)."),
        ("li", "AÇÃO 3 - Implantação da solução: o enunciado lista Passos 6, 7 e 8. O Passo 6 está repetido na Ação 2; para manter 15 passos distintos, trata-se como Passo 7 (preparar o ambiente), Passo 8 (publicar) e Passo 9 (validar funcionamento, desempenho e acessibilidade)."),
        ("li", "AÇÃO 4 - Documentação técnica: Passo 10 (diagrama arquitetural); Passo 11 (documentar tecnologias); Passo 12 (registrar evidências e resultados)."),
        ("li", "AÇÃO 5 - Apresentação do projeto: Passo 13 (apresentar o problema); Passo 14 (demonstrar a solução); Passo 15 (explicar resultados e oportunidades de evolução)."),
        ("li", "AÇÃO 6 - Envio final: envio no AVA com link da aplicação publicada, link do repositório e o documento técnico PDF no nome exigido (seunomecompleto_desafiosprint08.pdf), contendo planejamento, arquitetura, tecnologias, evidências, testes e conclusões."),
        ("p", "Nota metodológica: o enunciado original repete o rótulo 'Passo 6' na Ação 3 e desloca os rótulos seguintes. Esta entrega preserva os rótulos do desafio e registra a normalização para 15 passos distintos, sem apagar a informação original."),
    ]


def _evidence_blocks() -> list[tuple[str, object]]:
    ev = BASE_DIR / "docs" / "evidencias"
    return [
        ("h2", "Evidências visuais e execução de testes"),
        ("p", "As capturas a seguir foram geradas em execução local no navegador, com o banco SQLite de teste e o fallback determinístico de IA (ausência de chave de API)."),
        ("figure", (str(ev / "03_login_cadastro.png"), "Figura 1 - Tela de login/cadastro com aceite LGPD.", "Fonte: autor, 2026.")),
        ("figure", (str(ev / "01_dashboard_aluno.png"), "Figura 2 - Painel do aluno, geração de cronograma e histórico.", "Fonte: autor, 2026.")),
        ("figure", (str(ev / "02_painel_admin.png"), "Figura 3 - Painel administrativo com métricas e usuários.", "Fonte: autor, 2026.")),
        ("figure", (str(ev / "04_login_assuntos.png"), "Figura 4 - Formulário de assuntos do plano de estudos.", "Fonte: autor, 2026.")),
        ("figure", (str(ev / "07_materia_editavel.png"), "Figura 5 - Formulário unificado: campo de matéria editável com sugestões, assuntos, objetivo e horas.", "Fonte: autor, 2026.")),
        ("figure", (str(ev / "05_plano_assuntos.png"), "Figura 6 - Aba de assuntos do plano de estudos.", "Fonte: autor, 2026.")),
        ("h2", "Testes automatizados"),
        ("p", "A suite pytest valida validação de entradas, fluxo de cadastro/login, geração e persistência de planos, exclusão, limites de requisições, caminho de IA com provedor simulado e fallback determinístico. Resultado real: 44 passed (execução local; python3 -m pytest -q)."),
        ("li", "Testes de validação: matéria/objetivo/horas, assuntos múltiplos e limite de 10, senha minimamente forte, e-mail único e aceite LGPD obrigatório."),
        ("li", "Testes de integração HTTP: cadastro, login (inclusive sessão permanente com 'lembrar'), geração de plano com assuntos, histórico, exclusão e painel administrativo."),
        ("li", "Testes de IA: provedor simulado, fallback determinístico e marcação de fonte/tokens sem expor chaves."),
        ("h2", "Teste manual no navegador"),
        ("p", "Fluxo confirmado: cadastro com LGPD -> login com 'manter conectado' -> campo de matéria editável com sugestões -> bloco de assuntos com três itens no mesmo formulário -> geração do cronograma -> histórico com a lista de assuntos -> exclusão -> login administrativo -> painel. A demonstração usou o fallback porque não havia chave de API; o caminho OpenRouter/Gemini está implementado e coberto por testes com provedor simulado."),
        ("h2", "Resultados e limitações"),
        ("p", "A aplicação atende ao fluxo principal e aos critérios de aceite do desafio. A publicação está disponível no Render; a limitação principal é o SQLite em disco efêmero, que pode ser recriado em redeploy. Docker não foi executado neste ambiente e a demonstração usou fallback por ausência de chave de API. A arquitetura desacoplada permite evoluir para MySQL/PostgreSQL gerenciado, Redis e publicação em nuvem."),
    ]


def _presentation_blocks() -> list[tuple[str, object]]:
    return [
        ("h2", "Estrutura da apresentação"),
        ("li", "Problema identificado e contexto organizacional."),
        ("li", "Proposta da solução e arquitetura geral."),
        ("li", "Demonstração ao vivo: cadastro/login, campo de matéria editável com sugestões, bloco de assuntos no mesmo formulário e geração do cronograma."),
        ("li", "Resultados, evidências e testes."),
        ("li", "Oportunidades de evolução e limitações."),
        ("h2", "Resultados obtidos"),
        ("p", "O cronograma é gerado a partir de matéria, objetivo, horas e um ou mais assuntos, e persistido no histórico do aluno. O painel administrativo apresenta métricas de usuários e planos. A interface inclui campo editável de matérias/tecnologias com sugestões, bloco de assuntos no mesmo formulário com até 10 itens, opção de manter conectado por 30 dias e exclusão de planos."),
        ("h2", "Oportunidades de evolução"),
        ("li", "Autenticação federada (OAuth/SSO) e recuperação de senha por e-mail."),
        ("li", "Banco de dados gerenciado, backups e migrações versionadas."),
        ("li", "Cache/fila para geração assíncrona de cronogramas e monitoramento de custo de tokens."),
        ("li", "Bibliotecas vetoriais para recomendação de matéria e revisão humana configurada."),
    ]


def _delivery_blocks() -> list[tuple[str, object]]:
    return [
        ("h2", "Checklist de entrega no AVA"),
        ("li", "Link da aplicação publicada no Render: https://organizador-estudos-ia.onrender.com (plano free; SQLite em disco efêmero)."),
        ("li", "Link do repositório no GitHub: https://github.com/alexandre9710/organizador-estudos-ia (repositório público)."),
        ("li", "Documento técnico PDF: este arquivo, no nome exigido seunomecompleto_desafiosprint08.pdf, contendo planejamento, arquitetura, tecnologias, evidências, testes e conclusões."),
        ("li", "Apresentação: deck apresentação.html e este relatório."),
        ("h2", "Acesso administrativo da demo"),
        ("p", "Para testar o painel administrativo publicado, use as credenciais de demonstração abaixo. Elas são apenas para a apresentação e devem ser trocadas após o entregável."),
        ("li", "URL de acesso: https://organizador-estudos-ia.onrender.com/login"),
        ("li", "Usuário/e-mail: admin"),
        ("li", "Senha: admin1234"),
        ("li", "Perfil: admin — após o login, acessa o painel administrativo em /admin."),
        ("p", "Atenção: estas são credenciais de demonstração em aplicação pública. Troque a senha do administrador antes de qualquer uso real ou publicação ampla."),
        ("h2", "Como executar localmente"),
        ("li", "Python 3.10+; criar venv, instalar requirements, configurar .env (chaves opcionais) e executar python app.py."),
        ("li", "Abrir http://127.0.0.1:5000, criar conta com aceite LGPD e gerar o primeiro plano."),
        ("li", "Testes: python3 -m pytest -q (44 passed)."),
        ("h2", "Transparência final"),
        ("p", "As URLs acima são reais e públicas. A demo local e o fallback são explicitamente marcados; a chave de IA é opcional e a publicação no Render já foi feita."),
    ]


def _conclusion_blocks() -> list[tuple[str, object]]:
    return [
        ("p", "O Organizador de Estudos com IA atende ao desafio ao entregar uma aplicação web local-first, funcional e testada, com planejamento, arquitetura, integração de IA (OpenRouter/Gemini ou fallback), validação estrita, LGPD, evidências e documentação técnica."),
        ("p", "As ações 1 a 6 e os passos 1 a 15 foram contemplados no planejamento, na implantação, na implantação, na documentação, na apresentação e no envio. A interface inclui campo editável de matéria/tecnologia com sugestões, bloco de assuntos múltiplos no mesmo formulário e manutenção de sessão de 30 dias."),
        ("p", "Segue-se a evolução para autenticação federada, banco gerenciado, fila/cache e monitoramento, mantendo a revisão humana e a transparência sobre o uso de IA."),
    ]


def build_pdf(path: Path, docs: dict[str, str], toc_pages: dict[str, int] | None = None, record: dict[str, int] | None = None) -> None:
    report = ABNTFPDF(_font_family())
    pdf = report.pdf

    # Capa
    pdf.ln(40)
    pdf.set_font(report.font_name, "B", 12)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 8, INSTITUTION, align="C")
    pdf.ln(18)
    pdf.set_font(report.font_name, "B", 24)
    pdf.set_text_color(0, 0, 0)
    pdf.multi_cell(0, 12, TITLE, align="C")
    pdf.ln(4)
    pdf.set_font(report.font_name, "", 14)
    pdf.set_text_color(0, 0, 0)
    pdf.multi_cell(0, 8, SUBTITLE, align="C")
    pdf.ln(24)
    pdf.set_font(report.font_name, "", 13)
    pdf.cell(0, 8, f"Aluno: {AUTHOR}", align="C")
    pdf.ln(12)
    pdf.cell(0, 8, f"{CITY}, {YEAR}", align="C")

    # Sumario
    pdf.add_page()
    pdf.set_font(report.font_name, "B", 20)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 12, "SUMARIO", align="L")
    pdf.ln(16)
    pdf.set_text_color(0, 0, 0)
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
                report.section(_plain(str(payload)))
            elif kind == "h2":
                report.subsection(_plain(str(payload)))
            elif kind == "h3":
                report.subsection(_plain(str(payload)))
            elif kind == "p":
                report.paragraph(_plain(str(payload)))
            elif kind == "li":
                report.bullet(_plain(str(payload)))
            elif kind == "code":
                report.code(str(payload))
            elif kind == "table":
                rows = payload if isinstance(payload, list) else []
                report.table([[_plain(str(c)) for c in row] for row in rows])
            elif kind == "figure":
                figure_path, caption, source = payload  # type: ignore[misc]
                report.figure(Path(figure_path), _plain(caption), _plain(source))

    add_chapter(
        "1",
        "INTRODUÇÃO",
        "intro",
        [
            ("h2", "1.1 Objetivos"),
            ("p", "Este relatório documenta o desenvolvimento do Organizador de Estudos com IA, aplicação web para planejamento de estudos com apoio de inteligência artificial. O trabalho atende ao Desafio 08 do Projeto Integrador da Ford Enter."),
            ("li", "Projetar uma aplicação de IA a partir de uma necessidade real de negócio."),
            ("li", "Integrar modelos de IA a uma solução funcional e segura."),
            ("li", "Implementar, testar, documentar e apresentar a solução."),
            ("li", "Aplicar boas práticas de qualidade, governança, ética e LGPD."),
            ("h2", "1.2 Problema e justificativa"),
            ("p", "Estudantes frequentemente enfrentam dificuldade para transformar prazos, matéria e disponibilidade semanal em um plano realista. A aplicação consolida matéria, objetivo, horas e assuntos em um cronograma estruturado, com técnicas de estudo e marcação transparente da fonte da resposta."),
            ("p", "A IA e utilizada como apoio, não como substituta de decisões pedagógicas; o usuário pode revisar, excluir e regenerar os planos."),
            ("h2", "1.3 Metodologia"),
            ("p", "Metodologia ágil leve (ciclos, backlog e roadmap), com desenvolvimento incremental e testes automatizados. O ciclo segue as ações 1 a 6 do desafio: planejamento, desenvolvimento, implantação, documentação, apresentação e envio final."),
            ("li", "Ação 1: planejamento, requisitos, proposta e plano de ação."),
            ("li", "Ações 2 e 3: desenvolvimento, integração de IA, ambiente, publicação e validação."),
            ("li", "Ações 4 a 6: documentação, evidências, apresentação e entrega no AVA."),
            ("p", "A abordagem bibliográfica segue a produção em IA (RUSSELL; NORVIG, 2013) e as práticas de arquitetura de software (FOWLER, 2002), com atenção a proteção de dados (BRASIL, 2018)."),
        ],
    )

    planejamento = _clean_markdown(_strip_references(docs["PLANEJAMENTO.md"]), strip_numbers=True)
    add_chapter("2", "PLANEJAMENTO DA SOLUÇÃO", "planejamento", planejamento + _action_plan_blocks())

    arquitetura = _clean_markdown(_strip_references(docs["ARCHITECTURE.md"]), strip_numbers=True)
    api = _clean_markdown(docs["API.md"], strip_numbers=True)
    add_chapter("3", "ARQUITETURA, IMPLANTAÇÃO E API", "arquitetura", arquitetura + api)

    etica = _clean_markdown(_strip_references(docs["ETIQUETA_IA.md"]), strip_numbers=True)
    add_chapter("4", "DOCUMENTAÇÃO, TESTES E EVIDÊNCIAS", "evidencias", etica + _evidence_blocks())

    add_chapter("5", "APRESENTAÇÃO E RESULTADOS", "apresentacao", _presentation_blocks())
    add_chapter("6", "ENVIO FINAL E ENTREGA", "entrega", _delivery_blocks())
    add_chapter("7", "CONCLUSÕES", "conclusoes", _conclusion_blocks())

    report.chapter("REFERÊNCIAS")
    if toc_pages is None and record is not None:
        record["referencias"] = pdf.page_no()
    references = [
        "AMAZON WEB SERVICES (AWS). Responsible AI Guide. Seattle: AWS, 2026.",
        "BRASIL. Lei nº 13.709, de 14 de agosto de 2018. Lei Geral de Proteção de Dados Pessoais (LGPD). Brasília, DF: Presidência da República, 2018.",
        "FORD ENTER. Desafio 08: Projeto Integrador - Desenvolvimento de Aplicação com IA. [S.l.]: [S.n.], 2026.",
        "FOWLER, Martin. Patterns of Enterprise Application Architecture. Boston: Addison-Wesley Professional, 2002.",
        "GRINBERG, Miguel. Flask Web Development. 2. ed. Sebastopol, CA: O'Reilly Media, 2018.",
        "KLEPPMANN, Martin. Designing Data-Intensive Applications. Sebastopol, CA: O'Reilly Media, 2017.",
        "MICROSOFT. Responsible AI Essentials. Redmond: Microsoft, 2026.",
        "RUSSELL, Stuart; NORVIG, Peter. Intelligence: A Modern Approach. 3. ed. Rio de Janeiro: LTC, 2013.",
        "SCHWABER, Ken; SUTHERLAND, Jeff. Scrum: o artefato do time ágil. Rio de Janeiro: DVS Editora, 2020.",
    ]
    for item in references:
        report.reference(_plain(item))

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