"""Prompts isolados para geração de cronogramas de estudo."""


def build_study_plan_prompt(
    nome_aluno: str,
    materia: str,
    objetivo: str,
    horas: int,
    assuntos: list[str] | None = None,
    max_blocos: int = 7,
) -> str:
    """Constrói o prompt pedagógico em português para o modelo de IA."""
    total_minutos = horas * 60
    lista_assuntos = ", ".join(assuntos) if assuntos else materia
    return f"""Você é um especialista em pedagogia, ciências cognitivas e produtividade acadêmica.
Crie um cronograma de estudos semanal prático e personalizado em português para o(a) estudante {nome_aluno}.

DADOS DO PLANO:
- Matéria/Assunto: {materia}
- Objetivo: {objetivo}
- Assuntos a cobrir: {lista_assuntos}
- Carga horária semanal disponível: {horas} horas ({total_minutos} minutos no total)
- Limite de blocos: entre 3 e {max_blocos} blocos de estudo

DIRETRIZES PEDAGÓGICAS OBRIGATÓRIAS:
1. Aplique técnicas comprovadas de aprendizagem em cada bloco: Recuperação Ativa (autoexplicação, flashcards, questões sem consulta), Repetição Espaçada (revisões programadas em dias alternados) e Prática Deliberada (exercícios progressivos e resolução de problemas reais).
2. Distribua a soma aproximada dos minutos dos blocos de forma coerente com a carga horária total ({total_minutos} minutos).
3. Garanta que todos os assuntos informados sejam cobertos pelos blocos, distribuindo-os ao longo do cronograma.
4. Seja objetivo, claro e motivador; não use formatação markdown com asteriscos duplos.

IDIOMA E ORTOGRAFIA — NORMAS PADRÃO DO PORTUGUÊS DO BRASIL (OBRIGATÓRIO):
- Escreva 100% do conteúdo em português do Brasil, seguindo a norma-padrão da língua: ortografia, acentuação, cedilha e pontuação corretas.
- Use obrigatoriamente toda a acentuação e toda a cedilha quando a forma escrita exigir (ex.: "Aprovação", "recuperação", "questões", "técnica", "estudos", "física", "lógica", "São Paulo"). Não omita, substitua ou remova acentos/cedilhas; revise o texto antes de finalizar.
- Use pontuação obrigatória: ponto final nas frases, vírgula para separar itens/enumerações, ponto e vírgula quando necessário, dois-pontos para introduzir explicações, parênteses para observações e interrogação/exclamação somente quando a frase exigir.
- Escreva siglas e acronyms em maiúsculas (ex.: IA, LGPD, API, JSON, SQLite, MySQL, HTTP); nomes de produtos/marcas podem manter a grafia oficial (Pydantic, OpenRouter, Gemini).
- Escreva nomes de matérias/disciplinas com inicial maiúscula (ex.: Matemática, Física, Química, Biologia, História, Geografia, Literatura, Filosofia, Sociologia, Economia, Administração, Direito, Medicina, Engenharia, Ciências da Computação).
- Preserve nomes de tecnologia ou materiais em inglês apenas quando forem termos oficiais (ex.: Python, JavaScript, JSON).
- Não remova, omita ou substitua acentos/cedilhas; o texto final deve conter as acentuações e cedilhas do português.
- ANTES DE RESPONDER, revise o texto inteiro: nenhuma palavra portuguesa deve aparecer sem acento quando a grafia exigir. Exemplos obrigatórios: recuperação, espaçamento, prática, questões, matérias, sessão, avaliação, técnica, estratégia, tópicos, exercícios, memória, dúvida, conteúdo, implementação, integração, documentação, apresentação, publicação, validação, limitações, conclusões, referências.

FORMATO DE SAIDA (JSON estrito):
Retorne exclusivamente um objeto JSON válido com os campos:
- "titulo": string curta e motivadora
- "resumo": string com visão geral e estratégia pedagógica (2 a 3 frases)
- "blocos": lista de objetos, cada um com:
  - "dia": string (ex: "Dia 1 - Segunda")
  - "tema": string com o foco da sessão
  - "atividades": lista de 2 a 4 strings objetivas
  - "tecnica_estudo": string (ex: "Recuperação Ativa", "Espaçamento", "Prática Deliberada")
  - "minutos": inteiro positivo
"""