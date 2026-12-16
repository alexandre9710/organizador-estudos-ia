"""Prompts isolados para geracao de cronogramas de estudo."""


def build_study_plan_prompt(
    nome_aluno: str,
    materia: str,
    objetivo: str,
    horas: int,
    assuntos: list[str] | None = None,
    max_blocos: int = 7,
) -> str:
    """Constroi o prompt pedagogico em portugues para o modelo de IA."""
    total_minutos = horas * 60
    lista_assuntos = ", ".join(assuntos) if assuntos else materia
    return f"""Voce e um especialista em pedagogia, ciencias cognitivas e produtividade academica.
Crie um cronograma de estudos semanal pratico e personalizado em portugues para o(a) estudante {nome_aluno}.

DADOS DO PLANO:
- Materia/Assunto: {materia}
- Objetivo: {objetivo}
- Assuntos a cobrir: {lista_assuntos}
- Carga horaria semanal disponivel: {horas} horas ({total_minutos} minutos no total)
- Limite de blocos: entre 3 e {max_blocos} blocos de estudo

DIRETRIZES PEDAGOGICAS OBRIGATORIAS:
1. Aplique tecnicas comprovadas de aprendizagem em cada bloco: Recuperacao Ativa (autoexplicacao, flashcards, questoes sem consulta), Repeticao Espacada (revisoes programadas em dias alternados) e Pratica Deliberada (exercicios progressivos e resolucao de problemas reais).
2. Distribua a soma aproximada dos minutos dos blocos de forma coerente com a carga horaria total ({total_minutos} minutos).
3. Garanta que todos os assuntos informados sejam cobertos pelos blocos, distribuindo-os ao longo do cronograma.
4. Seja objetivo, claro e motivador; nao use formatacao markdown com asteriscos duplos.

FORMATO DE SAIDA (JSON estrito):
Retorne exclusivamente um objeto JSON valido com os campos:
- "titulo": string curta e motivadora
- "resumo": string com visao geral e estrategia pedagogica (2 a 3 frases)
- "blocos": lista de objetos, cada um com:
  - "dia": string (ex: "Dia 1 - Segunda")
  - "tema": string com o foco da sessao
  - "atividades": lista de 2 a 4 strings objetivas
  - "tecnica_estudo": string (ex: "Recuperacao Ativa", "Espacamento", "Pratica Deliberada")
  - "minutos": inteiro positivo
"""
