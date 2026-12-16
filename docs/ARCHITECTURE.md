# Arquitetura da Solução — Organizador de Estudos com IA

Este documento descreve as decisões arquiteturais, o fluxo de processamento com Inteligência Artificial, o modelo de dados relacional, as estratégias de resiliência, segurança e os pontos de evolução do sistema **Organizador de Estudos com IA**.

---

## 1. Decisões Técnicas (Architecture Decision Records — ADR)

| Componente | Tecnologia Escolhida | Justificativa Técnica | Alternativas Consideradas |
| :--- | :--- | :--- | :--- |
| **Backend Web** | **Python + Flask** | Microframework leve, baixa sobrecarga de configuração, integração nativa com Jinja2 e fácil execução local ou via Gunicorn. | Django (peso excessivo para o escopo de 40h), FastAPI (ótimo para APIs puras, mas exige camada extra para templates SSR simples). |
| **Banco de Dados** | **SQLite 3 (padrão local)** + **MySQL 8.0 (opcional)** | SQLite elimina dependências de servidor e privilégios administrativos no Windows, viabilizando execução e testes imediatos via `db.py` (`UnifiedConnection`). MySQL 8.0 permanece suportado para implantação em container. | PostgreSQL (equivalente ao MySQL), uso exclusivo de MySQL (inviabilizaria execução local sem servidor instalado). |
| **Provedor de IA** | **OpenRouter (preferencial)** + **Google Gemini (opcional)** | A API compatível com OpenAI do OpenRouter permite flexibilidade de modelos (padrão `google/gemini-2.5-flash`) com saída em JSON (`response_format`). O SDK `google-genai` atua como alternativa direta. | Acoplamento rígido a um único fornecedor (maior risco de indisponibilidade). |
| **Validação de Dados** | **Pydantic + Validador de Entrada** | Garante tipagem forte e validação de esquema (`PlanoEstudo` e `BlocoEstudo`) sobre o JSON retornado pelo LLM, além de regras de negócio em `services/validation.py`. | Validação manual ad-hoc (propensa a quebras por variação de formato do LLM). |
| **Resiliência de IA** | **Fallback Determinístico Local** | Em caso de ausência de chave, timeout, erro HTTP 429 ou JSON inválido, `generate_fallback_plan` gera um cronograma estruturado com técnicas pedagógicas válidas. | Retornar erro HTTP 500 ao usuário (degradação total da experiência). |
| **Servidor WSGI** | **Gunicorn** | Servidor HTTP WSGI maduro para ambientes Linux/nuvem (Render, Railway, Docker). | Waitress, servidor de desenvolvimento Werkzeug (não recomendado para produção). |

---

## 2. Visão Geral da Arquitetura (Diagrama Mermaid)

```mermaid
flowchart LR
    U[Navegador / Usuário<br/>Aluno ou Admin] -->|HTTP/HTTPS + Cookie de Sessão| G[Flask / Gunicorn WSGI]
    G --> VAL[Validação de Entrada<br/>services/validation.py]
    VAL --> RL[Rate Limiter<br/>services/rate_limiter.py]
    RL --> AI[Serviço de IA<br/>services/ai_service.py]
    AI -->|1. Preferencial| OR[OpenRouter API<br/>JSON Estruturado]
    AI -->|2. Alternativo| GEM[Google Gemini API]
    OR -->|JSON| PYD[Validação Pydantic<br/>PlanoEstudo]
    GEM -->|JSON| PYD
    AI -.->|Erro / Timeout / 429 / Sem Chave| FB[Fallback Determinístico Local]
    PYD --> DB[(SQLite Padrão<br/>ou MySQL 8.0 Opcional)]
    FB --> DB
```

---

## 3. Fluxo de Dados da Inteligência Artificial

O pipeline de geração de cronogramas segue sete etapas determinísticas e auditáveis:

```mermaid
sequenceDiagram
    autonumber
    actor Aluno
    participant Flask as Flask (/gerar-plano)
    participant Val as Validador + Rate Limiter
    participant Prompt as Construtor de Prompt
    participant IA as Provedor IA (OpenRouter / Gemini)
    participant Schema as Validador Pydantic (PlanoEstudo)
    participant FB as Fallback Local
    participant DB as Banco (SQLite / MySQL)

    Aluno->>Flask: POST /gerar-plano {materia, objetivo, horas}
    Flask->>Val: Verifica sessão, campos e cota por minuto
    alt Dados inválidos, sessão ausente ou rate limit
        Val-->>Aluno: HTTP 400 / 401 / 429 com JSON de erro
    else Requisição válida
        Val->>Prompt: Monta prompt pedagógico (sem PII sensível)
        Prompt->>IA: Solicita resposta JSON com timeout (AI_TIMEOUT_S=30s)
        alt Resposta recebida dentro do timeout
            IA-->>Schema: Retorna JSON estruturado
            Schema->>Schema: Valida titulo, resumo e blocos (PlanoEstudo)
            alt JSON inválido ou fora do esquema
                Schema->>FB: Aciona generate_fallback_plan()
                FB-->>Flask: PlanoEstudo padrão (fonte='fallback')
            else JSON válido
                Schema-->>Flask: PlanoEstudo validado (fonte='openrouter'/'gemini')
            end
        else Sem chave, timeout, erro de rede ou HTTP 429
            IA-->>FB: Exceção capturada / chave ausente
            FB-->>Flask: PlanoEstudo padrão (fonte='fallback')
        end
        Flask->>DB: INSERT INTO planos_estudo (SQL parametrizado)
        DB-->>Flask: ID do plano persistido
        Flask-->>Aluno: HTTP 200 {cronograma, fonte, usou_fallback}
    end
```

### Detalhamento das Etapas
1. **Request:** O cliente envia `POST /gerar-plano` autenticado via cookie de sessão.
2. **Validação:** `services/validation.py` valida `materia` (1–150 caracteres), `objetivo` (1–500 caracteres) e `horas` (inteiro entre 1 e 60), e `services/rate_limiter.py` aplica o limite por minuto (`RATE_LIMIT_PER_MIN`).
3. **Prompt:** `services/prompts.py` constrói o prompt com instruções pedagógicas e formato JSON estrito, utilizando **apenas matéria, objetivo e horas** (sem enviar nome completo, e-mail ou senha).
4. **Provedor IA (JSON):** `AIService` tenta primeiramente o **OpenRouter** (`OPENROUTER_API_KEY`); se ausente ou falhar, tenta **Google Gemini** (`GEMINI_API_KEY`), respeitando `AI_TIMEOUT_S`.
5. **Validação Pydantic:** A resposta é validada contra o modelo `PlanoEstudo` (`titulo`, `resumo`, lista `blocos` com `dia`, `tema`, `atividades`, `tecnica_estudo`, `minutos`).
6. **Fallback Local:** Caso os provedores externos falhem ou não possuam chave configurada, `generate_fallback_plan()` distribui os minutos totais em blocos diários com técnicas de Recuperação Ativa, Prática Deliberada e Espaçamento.
7. **Persistência no Banco:** O plano formatado, o JSON estruturado (`cronograma_json`), a `fonte`, `tokens_usados` e `usou_fallback` são gravados em `planos_estudo` vinculados ao `usuario_id`.

---

## 4. Modelo de Dados (SQLite Padrão / MySQL Opcional)

A camada `db.py` (`UnifiedConnection` e `UnifiedCursor`) abstrai as diferenças de dialeto entre SQLite e MySQL, ativando `PRAGMA foreign_keys = ON` no SQLite.

```mermaid
erDiagram
    USUARIOS ||--o{ PLANOS_ESTUDO : possui
    USUARIOS {
        int id PK
        text nome
        text email UK
        text senha
        text tipo
        bool aceite_lgpd
        timestamp criado_em
        timestamp atualizado_em
    }
    PLANOS_ESTUDO {
        int id PK
        int usuario_id FK
        text materia
        text objetivo
        int horas_disponiveis
        text cronograma_ia
        text cronograma_json
        text fonte
        int tokens_usados
        bool usou_fallback
        timestamp criado_em
        timestamp atualizado_em
    }
```

### Dicionário de Tabelas

#### Tabela `usuarios`
| Coluna | Tipo (SQLite / MySQL) | Restrições | Descrição |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` / `INT` | `PRIMARY KEY AUTOINCREMENT` | Identificador único do usuário. |
| `nome` | `TEXT` / `VARCHAR(120)` | `NOT NULL` | Nome de exibição do usuário. |
| `email` | `TEXT` / `VARCHAR(180)` | `NOT NULL UNIQUE` | E-mail único utilizado para autenticação. |
| `senha` | `TEXT` / `VARCHAR(255)` | `NOT NULL` | Hash criptográfico da senha (`Werkzeug`). |
| `tipo` | `TEXT` / `ENUM('aluno','admin')` | `NOT NULL DEFAULT 'aluno'` | Perfil de autorização (RBAC). |
| `aceite_lgpd` | `INTEGER` / `BOOLEAN` | `NOT NULL DEFAULT 0` | Registro explícito de consentimento LGPD. |
| `criado_em` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Data/hora de criação do registro. |
| `atualizado_em` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Data/hora da última atualização. |

#### Tabela `planos_estudo`
| Coluna | Tipo (SQLite / MySQL) | Restrições | Descrição |
| :--- | :--- | :--- | :--- |
| `id` | `INTEGER` / `INT` | `PRIMARY KEY AUTOINCREMENT` | Identificador único do plano. |
| `usuario_id` | `INTEGER` / `INT` | `NOT NULL, FK -> usuarios(id) ON DELETE CASCADE` | Dono do plano; remoção do usuário apaga seus planos. |
| `materia` | `TEXT` / `VARCHAR(150)` | `NOT NULL` | Disciplina ou tema informado. |
| `objetivo` | `TEXT` / `VARCHAR(500)` | `NOT NULL` | Objetivo de aprendizagem do estudante. |
| `horas_disponiveis` | `INTEGER` / `INT` | `NOT NULL` | Carga horária semanal (1 a 60 horas). |
| `cronograma_ia` | `TEXT` / `LONGTEXT` | `NOT NULL` | Versão textual limpa do cronograma. |
| `cronograma_json` | `TEXT` / `LONGTEXT` | `NULL` | Representação JSON validada pelo Pydantic. |
| `fonte` | `TEXT` / `VARCHAR(32)` | `NOT NULL DEFAULT 'fallback'` | Origem da geração (`openrouter`, `gemini`, `fallback`). |
| `tokens_usados` | `INTEGER` / `INT` | `NOT NULL DEFAULT 0` | Total de tokens reportados pelo provedor. |
| `usou_fallback` | `INTEGER` / `BOOLEAN` | `NOT NULL DEFAULT 0` | Indica se houve acionamento do fallback local. |
| `criado_em` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Data/hora de geração do plano. |
| `atualizado_em` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` | Data/hora da última atualização. |

---

## 5. Estratégia de Erro, Timeout e Rate Limit

- **Timeouts:** Chamadas externas ao OpenRouter e Gemini respeitam `AI_TIMEOUT_S` (padrão `30` segundos); workers Gunicorn operam com `--timeout 60`.
- **Rate Limit:** Controlado por janela deslizante em `services/rate_limiter.py` via `RATE_LIMIT_PER_MIN` (padrão `10` req/min). Excesso retorna HTTP `429` sem consumir cota externa.
- **Erros de Validação (HTTP 400):** Campos ausentes, formato de e-mail inválido, senha fraca (< 8 caracteres ou sem letra/número), `horas` fora de `1..60` ou ausência de aceite LGPD.
- **Autenticação e Autorização (HTTP 401/403):** Sessão ausente retorna `401`; acesso de `aluno` a rotas `/api/admin/*` retorna `403`.

---

## 6. Segurança e Boas Práticas

1. **Gestão de Segredos:** `SECRET_KEY`, `OPENROUTER_API_KEY`, `GEMINI_API_KEY` e credenciais de banco são lidas exclusivamente via variáveis de ambiente (`.env` ignorado no Git e no Docker).
2. **Hashing de Senhas:** Armazenamento exclusivo via `werkzeug.security.generate_password_hash` e verificação via `check_password_hash`.
3. **Prevenção a SQL Injection:** Consultas SQL 100% parametrizadas (`?` no SQLite, `%s` no MySQL via `UnifiedCursor`).
4. **Proteção de Sessão:** Cookies configurados com `SESSION_COOKIE_HTTPONLY=True` e `SESSION_COOKIE_SAMESITE='Lax'`.
5. **Minimização de PII:** Nenhum dado pessoal identificável é enviado nos prompts de IA.

---

## 7. Escalabilidade e Melhorias Futuras

- **Curto Prazo:** Paginação nos endpoints de histórico e painel administrativo; exportação de cronogramas em formato `.ics` (calendário).
- **Médio Prazo:** Migração para banco gerenciado (PostgreSQL/MySQL) com pool de conexões e cache Redis para prompts equivalentes.
- **Longo Prazo:** Fila assíncrona (Celery/RQ) para geração em lote e telemetria estruturada (OpenTelemetry/Prometheus).

---

## 8. Referências (ABNT)

- FOWLER, Martin. **Patterns of enterprise application architecture**. Boston: Addison-Wesley Professional, 2002.
- KLEPPMANN, Martin. **Designing data-intensive applications**: the big ideas behind reliable, scalable, and maintainable systems. Sebastopol, CA: O'Reilly Media, 2017.
- RUSSELL, Stuart; NORVIG, Peter. **Inteligência artificial**. 3. ed. Rio de Janeiro: LTC, 2013.
