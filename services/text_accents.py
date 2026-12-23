"""Restauração determinística de acentos em saídas de IA.

O modelo pode omitir acentos/cedilhas mesmo com instruções explícitas. Esta
camada só corrige palavras portuguesas conhecidas; não remove caracteres e
não altera nomes próprios/termos técnicos que não estejam no mapa.
"""

from __future__ import annotations

import re

_ACENTOS = {
    "acao": "ação",
    "acoes": "ações",
    "aprovacao": "aprovação",
    "atencao": "atenção",
    "aplicacao": "aplicação",
    "aplicacoes": "aplicações",
    "apresentacao": "apresentação",
    "apresentacoes": "apresentações",
    "arquitetura": "arquitetura",
    "avaliacao": "avaliação",
    "avaliacoes": "avaliações",
    "basico": "básico",
    "basicos": "básicos",
    "cadastro": "cadastro",
    "comunicacao": "comunicação",
    "comprometimento": "comprometimento",
    "configuracao": "configuração",
    "conteudo": "conteúdo",
    "conteudos": "conteúdos",
    "correcao": "correção",
    "criacao": "criação",
    "desenvolvimento": "desenvolvimento",
    "disponivel": "disponível",
    "disponiveis": "disponíveis",
    "educacao": "educação",
    "estrategia": "estratégia",
    "estrategias": "estratégias",
    "espacamento": "espaçamento",
    "pratico": "prático",
    "pratica": "prática",
    "praticas": "práticas",
    "dicionarios": "dicionários",
    "funcoes": "funções",
    "anotacoes": "anotações",
    "evidencia": "evidência",
    "evidencias": "evidências",
    "exercicio": "exercício",
    "exercicios": "exercícios",
    "explicacao": "explicação",
    "extensao": "extensão",
    "formacao": "formação",
    "gestao": "gestão",
    "governanca": "governança",
    "historico": "histórico",
    "historicoss": "históricos",
    "implementacao": "implementação",
    "implementacoes": "implementações",
    "informacao": "informação",
    "integracao": "integração",
    "integracoes": "integrações",
    "introducao": "introdução",
    "limitacao": "limitação",
    "limitacoes": "limitações",
    "logica": "lógica",
    "logicas": "lógicas",
    "manha": "manhã",
    "manhas": "manhãs",
    "matricula": "matrícula",
    "materia": "matéria",
    "materias": "matérias",
    "memoria": "memória",
    "navegacao": "navegação",
    "nao": "não",
    "observacao": "observação",
    "observacoes": "observações",
    "opcao": "opção",
    "opcoes": "opções",
    "posicao": "posição",
    "precisa": "precisa",
    "producao": "produção",
    "recuperacao": "recuperação",
    "referencia": "referência",
    "referencias": "referências",
    "relatorio": "relatório",
    "relatorios": "relatórios",
    "remetente": "remetente",
    "reponsabilidade": "responsabilidade",
    "repositorio": "repositório",
    "requisicao": "requisição",
    "requisicoes": "requisições",
    "revisao": "revisão",
    "sessao": "sessão",
    "sessoes": "sessões",
    "simulacao": "simulação",
    "simulacoes": "simulações",
    "solucao": "solução",
    "sugestao": "sugestão",
    "tecnica": "técnica",
    "tecnicas": "técnicas",
    "tecnico": "técnico",
    "tecnicos": "técnicos",
    "topico": "tópico",
    "topicos": "tópicos",
    "validacao": "validação",
    "validacoes": "validações",
    "variavel": "variável",
    "variaveis": "variáveis",
    "visao": "visão",
}

_PALAVRA = re.compile(r"\b[A-Za-zÀ-ÿ']+\b")


def _com_caixa(original: str, corrigido: str) -> str:
    if original.isupper():
        return corrigido.upper()
    if original[:1].isupper():
        return corrigido[:1].upper() + corrigido[1:]
    return corrigido


def restaurar_acentos(texto: str) -> str:
    """Substitui formas sem acento conhecidas pela grafia portuguesa."""

    def substituir(match: re.Match[str]) -> str:
        palavra = match.group(0)
        corrigido = _ACENTOS.get(palavra.lower())
        if corrigido is None:
            return palavra
        return _com_caixa(palavra, corrigido)

    return _PALAVRA.sub(substituir, texto)