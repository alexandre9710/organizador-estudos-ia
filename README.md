# Organizador de Estudos com IA

Projeto Integrador do programa **Ford Enter — Trilha Inteligência Artificial (Sprint 08)**, desenvolvido por **Alexandre Silva Santos**.

Aplicação web em **Flask** para geração personalizada de cronogramas de estudo com **Inteligência Artificial** (OpenRouter como provedor preferencial, suporte opcional ao Google Gemini direto e **fallback determinístico local**), validação estruturada com **Pydantic** e persistência em **SQLite** (padrão local) ou **MySQL 8.0** (opcional via Docker).

> **Nota de entrega:** Este projeto segue abordagem **local-first** (Windows sem privilégios administrativos, `venv` + `pip` + `SQLite`). Execução local validada; publicação no Render: https://organizador-estudos-ia.onrender.com; repositório: https://github.com/alexandre9710/organizador-estudos-ia. Capturas de tela em `docs/evidencias/`; o PDF técnico está em `alexandre_silva_santos_desafiosprint08.pdf`. Os arquivos Docker são opcionais e **não foram executados/validados** neste ambiente.

---

## 1. Visão e Problema de Negócio

Estudantes de cursos técnicos, graduação e trilhas de capacitação frequentemente enfrentam dificuldade para transformar metas amplas (ex.: *"aprender Python para análise de dados em 10h/semana"*) em rotinas diárias realistas. A falta de estrutura gera procrastinação, sobrecarga cognitiva e baixa retenção de conteúdo.

O **Organizador de Estudos com IA** resolve esse problema oferecendo:
- **Geração guiada de cronogramas:** o aluno informa matéria, objetivo e horas semanais disponíveis e recebe um plano dividido em blocos diários com técnicas de estudo ativo (Recuperação Ativa, Espaçamento e Prática Deliberada).
- **Resiliência garantida:** caso a API externa de IA falhe, atinja limite de requisições ou retorne formato inválido, um gerador determinístico local assume automaticamente sem interromper o usuário.
- **Histórico e governança:** alunos consultam e excluem seus planos; administradores auditam cadastros e gerenciam contas em conformidade com a **LGPD (Lei nº 13.709/2018)**.

---

## 2. Arquitetura da Solução

```mermaid
flowchart LR
    U[Navegador / Usuário<br/>Aluno ou Admin] -->|HTTP/HTTPS + Cookie de Sessão| APP[Aplicação Flask<br/>app.py / Rotas]
    APP --> VAL[Validação de Entrada<br/>services/validation.py]
    VAL --> RL[Rate Limiter<br/>services/rate_limiter.py]
    RL --> AI[Orquestrador de IA<br/>services/ai_service.py]
    AI -->|1º Preferencial| OR[OpenRouter API<br/>JSON Estruturado]
    AI -->|2º Opcional| GEM[Google Gemini API]
    OR -->|JSON| PYD[Validação Pydantic<br/>PlanoEstudo]
    GEM -->|JSON| PYD
    AI -.->|Erro / Timeout / 429 / Sem Chave| FB[Fallback Determinístico Local]
    PYD --> DB[(SQLite Local Padrão<br/>ou MySQL 8.0 Opcional)]
    FB --> DB
```

---

## 3. Stack Tecnológica

| Camada | Tecnologia | Finalidade |
| :--- | :--- | :--- |
| **Backend Web** | Python 3.10+ / Flask | Rotas web, sessões HTTP, APIs REST e renderização de templates |
| **Inteligência Artificial** | OpenRouter API (preferencial), Google Gemini SDK (opcional) | Geração de cronogramas em JSON estruturado |
| **Validação e Contratos** | Pydantic | Validação estrita do JSON retornado pelos modelos de IA |
| **Banco de Dados** | SQLite 3 (padrão local) / MySQL 8.0 (opcional) | Persistência relacional com integridade referencial (`ON DELETE CASCADE`) |
| **Segurança** | Werkzeug (`generate_password_hash`), variáveis `.env` | Hashing de senhas, proteção de sessão e isolamento de credenciais |
| **Servidor / Deploy** | Gunicorn, Render / Railway, Docker (opcional) | Execução em produção WSGI |

---

## 4. Pré-requisitos

- **Python 3.10+** (instalado no usuário, sem necessidade de privilégios de administrador no Windows)
- **Git** (opcional, para clonar o repositório)
- **Chave de API OpenRouter** (`OPENROUTER_API_KEY`) ou **Google Gemini** (`GEMINI_API_KEY`) — *opcional para testes locais*, pois o sistema opera normalmente com o fallback determinístico quando nenhuma chave é configurada.
- **Docker / MySQL:** **não obrigatórios** para desenvolvimento ou testes locais (SQLite é o banco padrão).

---

## 5. Instalação no Windows (sem privilégios de administrador)

Abra o **PowerShell** ou **Prompt de Comando** na pasta do projeto:

```powershell
# 1. Acessar a pasta do projeto
cd C:\caminho\para\organizador-estudos-ia

# 2. Criar ambiente virtual isolado (sem admin)
python -m venv .venv

# 3. Ativar o ambiente virtual (PowerShell)
.\.venv\Scripts\Activate.ps1
# (Se usar cmd.exe: .\.venv\Scripts\activate.bat)

# 4. Atualizar pip e instalar dependências
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install python-dotenv pydantic requests pytest
```

> Caso o PowerShell bloqueie scripts locais, execute uma única vez no escopo do usuário atual (sem admin):  
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

---

## 6. Variáveis de Ambiente (`.env.example`)

Copie `.env.example` para `.env` na raiz do projeto e preencha conforme seu ambiente:

```powershell
copy .env.example .env
```

| Variável | Padrão | Descrição |
| :--- | :--- | :--- |
| `SECRET_KEY` | *(efêmera se vazia)* | Chave secreta para assinatura dos cookies de sessão Flask |
| `FLASK_DEBUG` | `false` | Ativa modo debug (`true` apenas em desenvolvimento) |
| `SESSION_COOKIE_SECURE` | `false` | Defina `true` em produção com HTTPS |
| `DB_BACKEND` | `sqlite` | Banco de dados: `sqlite` (padrão) ou `mysql` |
| `DB_PATH` | `organizador_estudos.db` | Caminho do arquivo SQLite |
| `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` | `localhost`, `3306`, ... | Credenciais MySQL (usadas apenas se `DB_BACKEND=mysql`) |
| `OPENROUTER_API_KEY` | *(vazio)* | Chave da API OpenRouter (provedor preferencial) |
| `OPENROUTER_MODEL` | definido no `.env` | Modelo utilizado via OpenRouter |
| `GEMINI_API_KEY` | *(vazio)* | Chave alternativa opcional do Google Gemini direto |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Modelo Gemini direto |
| `AI_TIMEOUT_S` | `30` | Timeout em segundos para chamadas de IA |
| `RATE_LIMIT_PER_MIN` | `10` | Limite de gerações de plano por minuto por usuário |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME` | *(vazio)* | Credenciais opcionais para criação inicial de admin via `seed.py` |

---

## 7. Como Rodar, Testar e Usar

### Executar a aplicação localmente
```powershell
python app.py
```
Acesse no navegador: `http://127.0.0.1:5000`

### Criar administrador inicial (opcional, via `seed.py`)
Defina `ADMIN_EMAIL` e `ADMIN_PASSWORD` no `.env` e execute:
```powershell
python seed.py
```

### Executar testes
```powershell
pytest -v
```

### Fluxo de uso
1. **Cadastro / Login:** Acesse `/login`, crie uma conta de aluno marcando o aceite da LGPD e faça login.
2. **Gerar Plano:** No painel do aluno, informe **Matéria**, **Objetivo** e **Horas disponíveis na semana** (1 a 60).
3. **Histórico:** Consulte planos gerados anteriormente e exclua os que não desejar manter.
4. **Painel Admin:** Usuários com perfil `admin` visualizam estatísticas de usuários/planos e podem remover contas de terceiros.

---

## 8. Publicar (Opções de Implantação e Demo Temporária)

A execução principal do projeto é **local-first** (Windows sem privilégios administrativos, `venv` + `pip` + `SQLite`). Caso o aluno decida publicar posteriormente, seguem as opções disponíveis:

### Opção A — Demonstração Rápida Sem Conta (Túnel Temporário Cloudflare)
Para compartilhar uma demonstração ao vivo sem criar conta em provedores de nuvem, utilize o `cloudflared` (binário portátil, sem necessidade de admin):
1. Em um terminal, mantenha a aplicação Flask rodando localmente em `http://127.0.0.1:5000`.
2. Em outro terminal, execute:
```powershell
cloudflared tunnel --url http://127.0.0.1:5000
```
3. O comando exibirá uma URL pública temporária (`https://*.trycloudflare.com`). **Importante:** a URL é temporária, muda a cada execução e exige que o processo local permaneça ativo durante a apresentação.

### Opção B — Provedores PaaS (Render / Railway / PythonAnywhere)
- **Render / Railway:** conecte o repositório GitHub, configure as variáveis de ambiente (`.env.example`) e use o comando de inicialização `gunicorn -w 2 -b 0.0.0.0:$PORT app:app` (em Linux).
- **PythonAnywhere:** ideal para apps Flask com SQLite sem necessidade de Docker; configure o WSGI apontando para `app.py` e defina as variáveis de ambiente no painel Web.

### Opção C — Containers Docker (Opcional)
Os arquivos `Dockerfile`, `docker-compose.yml` e `.dockerignore` estão incluídos para ambientes com Docker disponível, porém **não foram executados nem validados neste ambiente Windows sem admin**.

- **Status de implantação:** publicado no Render em https://organizador-estudos-ia.onrender.com (plano free; SQLite em disco efêmero).
- **Link do repositório:** https://github.com/alexandre9710/organizador-estudos-ia (repositório público).

---

## 9. Governança, Ética em IA e LGPD

O projeto adota princípios de IA Responsável e conformidade com a **Lei Geral de Proteção de Dados Pessoais (Lei nº 13.709/2018)**:
- **Minimização de dados:** apenas matéria, objetivo e carga horária são enviados ao provedor de IA — **nenhum dado pessoal identificável (e-mail, nome completo ou senha)** é transmitido no prompt.
- **Consentimento explícito:** o cadastro exige aceite expresso dos termos da LGPD (`aceite_lgpd`).
- **Transparência e revisão humana:** todo plano indica sua fonte (`openrouter`, `gemini` ou `fallback`) e requer revisão crítica pelo estudante antes da adoção.
- **Direito à eliminação:** planos podem ser excluídos pelo aluno e contas removidas pelo administrador com exclusão em cascata (`ON DELETE CASCADE`).

Consulte os detalhes completos em [`docs/ETIQUETA_IA.md`](docs/ETIQUETA_IA.md).

---

## 10. Documentação Complementar

- [`docs/PLANEJAMENTO.md`](docs/PLANEJAMENTO.md) — Problema, requisitos, personas, backlog Scrum, roadmap de 40h e critérios do desafio
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Decisões arquiteturais, pipeline de IA, modelo de dados e segurança
- [`docs/API.md`](docs/API.md) — Contrato completo dos endpoints REST com exemplos `curl`
- [`docs/ETIQUETA_IA.md`](docs/ETIQUETA_IA.md) — Riscos, limitações da IA, LGPD e roteiro de revisão humana
- [`apresentacao.html`](apresentacao.html) — Apresentação executiva interativa (11 slides)
- [`gerar_pdf.py`](gerar_pdf.py) — Gerador do relatório técnico `alexandre_silva_santos_desafiosprint08.pdf`

---

## 11. Referências (ABNT)

- BRASIL. **Lei nº 13.709, de 14 de agosto de 2018**. Lei Geral de Proteção de Dados Pessoais (LGPD). Brasília, DF: Presidência da República, 2018. Disponível em: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm. Acesso em: 16 dez. 2026.
- GRINBERG, Miguel. **Flask web development**: developing web applications with Python. 2. ed. Sebastopol, CA: O'Reilly Media, 2018.
- RUSSELL, Stuart; NORVIG, Peter. **Inteligência artificial**. 3. ed. Rio de Janeiro: LTC, 2013.
