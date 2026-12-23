# Planejamento do Projeto — Organizador de Estudos com IA

**Programa:** Ford Enter — Trilha Inteligência Artificial | Sprint 08 (Projeto Integrador)  
**Carga Horária:** 40 horas  
**Autor:** Alexandre Silva Santos  
**Versão do Documento:** 1.1  

---

## 1. Ata de Planejamento (Kickoff do Projeto)

- **Data:** Dia 1 da Sprint 08 (08h30 às 10h00)
- **Participante:** Alexandre Silva Santos (Product Owner / Tech Lead / Engenharia, Documentação e Qualidade)
- **Objetivo da Reunião:** Definir o problema de negócio, delimitar o escopo do MVP (Minimum Viable Product), levantar requisitos funcionais e não funcionais, estruturar o backlog Scrum e distribuir as 40 horas de execução em ambiente Windows local-first (sem privilégios de administrador).

### 1.1 Contexto e Problema de Negócio
Estudantes de cursos técnicos, graduação e trilhas de capacitação profissional (como o programa Ford Enter) enfrentam alta carga de conteúdos multidisciplinares e dificuldade para distribuir o tempo semanal de forma equilibrada. A ausência de planejamento estruturado gera procrastinação, sobrecarga cognitiva, baixa retenção de conteúdo por falta de revisão espaçada e desmotivação.

### 1.2 Proposta de Solução
Desenvolver uma aplicação web inteligente (**Organizador de Estudos com IA**) em **Flask + SQLite (padrão local)** que recebe matéria, objetivo e disponibilidade semanal de horas do estudante, utilizando **OpenRouter** como provedor preferencial de IA (com alternativa Google Gemini e **fallback determinístico local**) e validação estruturada via **Pydantic** para gerar cronogramas diários acionáveis com técnicas de revisão ativa, histórico e governança administrativa em conformidade com a LGPD.

---

## 2. Personas e Jornada do Usuário

### Persona 1 — Lucas Mendes (Estudante / Usuário Final)
- **Perfil:** 24 anos, aluno de tecnologia em transição de carreira, trabalha 8h/dia e dispõe de 10 horas semanais para estudar.
- **Dores:** Não sabe como quebrar temas extensos (ex.: Python + SQL + IA) em blocos realistas; perde tempo montando planilhas que abandona na segunda semana.
- **Jornada:**
  1. Acessa a aplicação local e realiza cadastro com aceite explícito dos termos da LGPD.
  2. Efetua login e informa matéria, objetivo e horas disponíveis na semana.
  3. Recebe o cronograma estruturado por dia com blocos de estudo e revisão ativa.
  4. Consulta o histórico de planos salvos e exclui cronogramas obsoletos.

### Persona 2 — Carla Souza (Coordenadora Pedagógica / Administradora)
- **Perfil:** 36 anos, gestora de trilha educacional que acompanha o engajamento da turma.
- **Dores:** Falta de visibilidade sobre os temas mais demandados pelos alunos e dificuldade para auditar cadastros e garantir conformidade de dados.
- **Jornada:**
  1. Autentica-se com perfil `admin`.
  2. Visualiza o painel consolidado de usuários cadastrados e planos gerados.
  3. Gerencia contas de usuários (incluindo exclusão mediante solicitação do titular, conforme LGPD) sem alterar cronogramas individuais sem justificativa.

---

## 3. Requisitos Funcionais e Não Funcionais

### 3.1 Requisitos Funcionais (RF)

| ID | Requisito | Descrição | Prioridade |
| :--- | :--- | :--- | :--- |
| **RF01** | Cadastro de usuário com LGPD | Permitir cadastro de novo aluno com nome, e-mail único, senha hash e aceite obrigatório da LGPD. | Alta |
| **RF02** | Autenticação e sessão | Permitir login (`POST /api/login`) e logout (`POST /api/logout`) com controle de sessão por perfil (`aluno` e `admin`). | Alta |
| **RF03** | Geração de plano via IA | Receber matéria, objetivo e horas semanais (`POST /gerar-plano`), consultar OpenRouter/Gemini ou fallback local e retornar cronograma estruturado. | Alta |
| **RF04** | Persistência e histórico | Salvar planos no SQLite (ou MySQL opcional) e listar o histórico do usuário (`GET /historico` / `GET /api/planos`). | Alta |
| **RF05** | Exclusão de plano | Permitir ao aluno excluir seus próprios planos salvos (`DELETE /api/planos/<id>`). | Média |
| **RF06** | Painel administrativo | Exibir lista de usuários e planos gerados para administradores (`GET /api/admin/dados`). | Média |
| **RF07** | Gestão de usuários (Admin) | Permitir ao administrador remover usuários de terceiros (`DELETE /api/admin/usuarios/<id>`), impedindo autoexclusão. | Média |

### 3.2 Requisitos Não Funcionais (RNF)

| ID | Categoria | Descrição | Critério de Verificação |
| :--- | :--- | :--- | :--- |
| **RNF01** | Segurança | Senhas armazenadas com hash criptográfico (`Werkzeug`) e consultas SQL parametrizadas contra SQL Injection. | Inspeção de código e testes de autenticação |
| **RNF02** | Confiabilidade / IA | Validação estruturada da resposta da IA (Pydantic) com fallback determinístico local em caso de falha, timeout ou ausência de chave. | Testes automatizados simulando falha e fallback |
| **RNF03** | Portabilidade Local-First | Execução completa no Windows sem privilégios de administrador (`venv` + `pip` + `SQLite`), com arquivos Docker opcionais para nuvem. | Execução local validada via `venv` e `pytest` |
| **RNF04** | Privacidade (LGPD) | Coleta mínima de dados, consentimento explícito no cadastro e ausência de envio de PII sensível no prompt da IA. | Revisão de `services/prompts.py` |
| **RNF05** | Usabilidade e Acessibilidade | Interface responsiva (desktop e mobile), contraste adequado e feedback claro de carregamento e erros. | Inspeção visual em viewport mobile e desktop |
| **RNF06** | Documentação | Documentação técnica completa em português seguindo ABNT para referências, incluindo arquitetura, API, ética e PDF final. | Revisão dos artefatos em `docs/` e PDF gerado |

---

## 4. Backlog Scrum (User Stories e Estimativas)

Escala de estimativa em **Story Points (SP)** baseada na sequência de Fibonacci (1, 2, 3, 5, 8), considerando 1 SP ≈ 1,5h de esforço líquido.

| ID | User Story | Critérios de Aceite | SP | Status |
| :--- | :--- | :--- | :---: | :--- |
| **US01** | Como estudante, quero me cadastrar aceitando a LGPD para ter acesso seguro à plataforma. | Valida campos obrigatórios, exige `lgpd=true`, rejeita e-mail duplicado (400) e grava senha em hash. | 3 | Entregue |
| **US02** | Como usuário, quero fazer login e logout para acessar minha área restrita conforme meu perfil. | Redireciona `aluno` para dashboard e `admin` para painel admin; retorna 401 em credenciais inválidas. | 3 | Entregue |
| **US03** | Como estudante, quero informar matéria, objetivo e horas para gerar um cronograma com IA. | Valida entradas (horas 1–60), aplica prompt estruturado, valida Pydantic e aciona fallback se necessário. | 5 | Entregue |
| **US04** | Como estudante, quero visualizar e excluir planos no meu histórico para gerenciar minha rotina. | Lista apenas planos do usuário logado em ordem decrescente; exclusão valida propriedade do registro. | 3 | Entregue |
| **US05** | Como administrador, quero consultar usuários e planos e remover contas para manter a governança. | Rota protegida por `tipo == 'admin'` (403 caso contrário); bloqueia exclusão da própria conta admin. | 3 | Entregue |
| **US06** | Como desenvolvedor, quero persistência SQLite local-first com opção Docker/MySQL para portabilidade. | `db.py` unificado funcionando em SQLite sem admin; `Dockerfile` e `docker-compose.yml` documentados como opcionais. | 5 | Entregue |
| **US07** | Como avaliador, quero documentação completa, ética em IA, apresentação e PDF técnico. | `README.md`, `docs/*`, `apresentacao.html` e `gerar_pdf.py` gerando `alexandre_silva_santos_desafiosprint08.pdf`. | 5 | Entregue |

**Total:** 27 Story Points distribuídos no ciclo de 40 horas.

---

## 5. Roadmap de Execução (40 Horas)

| Fase | Carga Horária | Atividades Principais | Entregáveis |
| :--- | :---: | :--- | :--- |
| **Fase 1 — Descoberta e Planejamento** | 6h | Definição do problema de negócio, personas, requisitos, backlog Scrum e modelagem de dados. | `docs/PLANEJAMENTO.md`, `schema.sql` |
| **Fase 2 — Arquitetura, Backend e IA** | 12h | Estruturação Flask, camada `db.py` (SQLite/MySQL), integração OpenRouter/Gemini com Pydantic e fallback. | `config.py`, `db.py`, `services/*`, `docs/ARCHITECTURE.md`, `docs/API.md` |
| **Fase 3 — Frontend e Experiência do Usuário** | 8h | Telas de login/cadastro LGPD, dashboard de geração/histórico e painel administrativo responsivo. | `templates/*`, `static/*` |
| **Fase 4 — Governança, Testes e Empacotamento** | 8h | Revisão de ética/LGPD, preparação Docker opcional, testes locais e guia de demo via túnel Cloudflare. | `docs/ETIQUETA_IA.md`, `Dockerfile`, `docker-compose.yml` |
| **Fase 5 — Documentação Final e Apresentação** | 6h | Consolidação do README, deck de apresentação HTML, script gerador de PDF e revisão ABNT. | `README.md`, `apresentacao.html`, `gerar_pdf.py`, PDF final |

---

## 6. Matriz de Riscos e Mitigações

| Risco | Probabilidade | Impacto | Mitigação |
| :--- | :---: | :--- | :--- |
| Indisponibilidade, timeout ou rate limit (429) da API de IA | Média | Alto | Timeout explícito (`AI_TIMEOUT_S=30`), rate limiter local e fallback determinístico que entrega cronograma válido. |
| Resposta da IA fora do formato esperado ou alucinação pedagógica | Média | Médio | Prompt com saída JSON estrita, validação Pydantic (`PlanoEstudo`) e aviso de revisão humana obrigatória. |
| Vazamento de credenciais (`OPENROUTER_API_KEY`, `SECRET_KEY`) | Baixa | Crítico | Uso estrito de variáveis de ambiente (`.env`), `.gitignore` e `.dockerignore`. |
| Ambiente restrito sem privilégios de admin ou Docker/MySQL | Alta | Alto | Arquitetura local-first baseada em `venv` + `pip` + `SQLite` sem necessidade de permissões administrativas. |
| Violação de privacidade (LGPD) em dados enviados à IA | Baixa | Alto | Minimização de dados: envio apenas de matéria, objetivo e horas ao modelo, nunca e-mail ou senha. |

---

## 7. Critérios de Aceite Mapeados aos 7 Critérios do Desafio

| Critério de Avaliação do Desafio | Como o Projeto Atende | Evidência Associada |
| :--- | :--- | :--- |
| **1. Adequação da solução ao problema de negócio** | Resolve a desorganização de estudos com geração rápida de cronogramas adaptados à carga horária real do aluno. | `docs/PLANEJAMENTO.md` + fluxo do dashboard |
| **2. Correta aplicação de recursos de IA** | Integração OpenRouter/Gemini com prompt pedagógico, validação Pydantic e fallback determinístico local. | `docs/ARCHITECTURE.md` + `services/ai_service.py` |
| **3. Qualidade técnica da implementação** | Separação em camadas, hashes de senha, queries parametrizadas, rate limit e tratamento de erros HTTP. | Repositório + `docs/API.md` |
| **4. Organização e completude da documentação** | Documentação modular (`README.md`, `docs/*`), diagramas Mermaid, ABNT e PDF técnico consolidado. | `README.md`, `docs/`, `gerar_pdf.py` |
| **5. Implantação e funcionamento da aplicação** | Execução local e publicação no Render validadas (SQLite; disco efêmero); opções documentadas (Render/Railway/PythonAnywhere/Cloudflare Tunnel) e Docker opcional. | Render: https://organizador-estudos-ia.onrender.com · GitHub: https://github.com/alexandre9710/organizador-estudos-ia |
| **6. Aplicação de princípios éticos e boas práticas de IA** | Consentimento LGPD no cadastro, minimização de PII no prompt, transparência de fonte e guia de revisão humana. | `docs/ETIQUETA_IA.md` |
| **7. Clareza e qualidade da apresentação final** | Deck HTML autocontido, responsivo e com navegação por setas cobrindo problema, arquitetura, ética e conclusões. | `apresentacao.html` |

---

## 8. Referências (ABNT)

- BRASIL. **Lei nº 13.709, de 14 de agosto de 2018**. Lei Geral de Proteção de Dados Pessoais (LGPD). Brasília, DF: Presidência da República, 2018. Disponível em: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm. Acesso em: 16 dez. 2026.
- SCHWABER, Ken; SUTHERLAND, Jeff. **Guia do Scrum**: as regras do jogo. [S.l.]: Scrum.org, 2020. Disponível em: https://scrumguides.org/. Acesso em: 16 dez. 2026.
