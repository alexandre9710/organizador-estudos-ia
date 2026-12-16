# Ética, Governança de IA e Conformidade LGPD

Este documento estabelece as diretrizes de uso responsável de Inteligência Artificial, avaliação de riscos, limitações técnicas e conformidade com a Lei Geral de Proteção de Dados Pessoais (**LGPD — Lei nº 13.709/2018**) no projeto **Organizador de Estudos com IA**.

---

## 1. Avaliação de Risco do Sistema de IA

| Categoria de Risco | Nível | Descrição do Risco | Controle Implementado |
| :--- | :---: | :--- | :--- |
| **Alucinação Pedagógica** | Médio | O modelo pode sugerir carga horária incompatível, referências inexistentes ou ordem subótima de tópicos. | Prompt restritivo, validação estruturada com Pydantic (`PlanoEstudo`) e aviso explícito para revisão humana. |
| **Vazamento de PII para LLM** | Baixo | Envio acidental de dados pessoais identificáveis (e-mail, nome completo, senha) para API externa de IA. | Minimização estrita: `services/prompts.py` envia apenas matéria, objetivo e horas disponíveis. |
| **Viés ou Conteúdo Inadequado** | Baixo | Geração de linguagem desmotivadora ou recomendações fora do escopo educacional. | Diretriz de tom pedagógico no prompt e filtros nativos dos provedores (OpenRouter / Google Gemini). |
| **Dependência / Indisponibilidade** | Médio | Falha, timeout ou rate limit na API externa comprometendo a experiência do estudante. | Fallback determinístico local (`generate_fallback_plan`) garantindo continuidade imediata do serviço. |
| **Acesso Indevido a Dados** | Baixo | Exposição de planos de terceiros ou funções administrativas a usuários comuns. | Controle de sessão `HttpOnly`, RBAC (`aluno` vs `admin`) e verificação de propriedade por `usuario_id`. |

---

## 2. Uso Responsável e Limitações do Modelo

1. **Natureza Assistiva:** A IA atua exclusivamente como ferramenta de apoio ao planejamento de estudos — **não substitui** professores, orientadores pedagógicos, ementas oficiais de cursos ou diagnósticos psicopedagógicos.
2. **Limitações Conhecidas:**
   - O modelo não conhece o nível prévio real de proficiência do estudante além do que foi informado no campo *objetivo*.
   - Pode estimar de forma otimista o tempo necessário para tópicos complexos.
   - Não possui acesso em tempo real ao calendário acadêmico específico da instituição do aluno.
   - Quando o fallback local é acionado, o cronograma segue uma estrutura pedagógica padrão (Recuperação Ativa, Prática Deliberada e Espaçamento), sem personalização semântica avançada.
3. **Transparência:** Cada resposta registra e exibe sua origem (`openrouter`, `gemini` ou `fallback`), deixando claro quando houve geração por IA ou por regra local.

---

## 3. Conformidade com a LGPD (Lei nº 13.709/2018)

### 3.1 Princípios Aplicados
- **Finalidade e Adequação:** Os dados coletados (`nome`, `email`, `senha`, `materia`, `objetivo`, `horas_disponiveis`) são utilizados exclusivamente para autenticação e geração/armazenamento de cronogramas de estudo.
- **Necessidade (Minimização):** Não são coletados dados sensíveis (saúde, biometria, documentos civis como CPF/RG) nem enviados identificadores pessoais ao provedor de IA.
- **Consentimento Expresso:** O cadastro (`POST /api/cadastrar`) exige marcação explícita do aceite LGPD (`lgpd = true`), bloqueando cadastros sem consentimento.
- **Segurança:** Senhas são protegidas por hash criptográfico irreversível (`Werkzeug`) e cookies usam `HttpOnly` e `SameSite=Lax`.

### 3.2 Retenção e Eliminação de Dados
- **Dados de Conta e Planos:** Mantidos no banco local (SQLite) ou opcional (MySQL) enquanto a conta estiver ativa para viabilizar o histórico de estudos.
- **Direito à Eliminação (Art. 18 da LGPD):**
  - O aluno pode excluir planos individuais a qualquer momento via `DELETE /api/planos/<id>`.
  - A exclusão da conta pelo administrador (`DELETE /api/admin/usuarios/<id>`) remove o usuário e, por integridade referencial (`ON DELETE CASCADE`), apaga automaticamente todos os seus cronogramas vinculados.
- **Logs Operacionais:** Logs de aplicação não devem registrar senhas, chaves de API ou tokens de sessão.

---

## 4. Roteiro de Revisão Humana

### 4.1 Roteiro de Revisão pelo Aluno (Antes de Seguir o Plano)
1. **Conferir Carga Horária:** Verificar se a soma dos minutos sugeridos por dia corresponde à disponibilidade real informada.
2. **Validar Pré-requisitos:** Checar se a sequência de tópicos respeita a ementa da disciplina ou curso.
3. **Ajustar Ritmo:** Adaptar blocos de revisão ativa (Pomodoro, flashcards, exercícios) conforme dificuldade pessoal.
4. **Descartar se Necessário:** Caso o plano não esteja aderente, excluir no histórico e refinar o campo *objetivo* com mais contexto.

### 4.2 Roteiro de Revisão pelo Administrador (Governança Contínua)
1. **Auditoria Periódica:** Consultar `GET /api/admin/dados` para verificar integridade dos cadastros e volume de planos gerados.
2. **Atendimento ao Titular:** Processar solicitações de exclusão de conta com agilidade, confirmando a remoção em cascata.
3. **Monitoramento de Cota e Abuso:** Observar acionamentos frequentes de rate limit (`429`) ou fallback.
4. **Revisão de Credenciais:** Rotacionar periodicamente `OPENROUTER_API_KEY`, `GEMINI_API_KEY` e `SECRET_KEY`.

---

## 5. Referências (ABNT)

- AMAZON WEB SERVICES (AWS). **Responsible AI Guide**. Seattle: AWS, 2026. Disponível em: https://aws.amazon.com/machine-learning/responsible-ai/. Acesso em: 16 dez. 2026.
- BRASIL. **Lei nº 13.709, de 14 de agosto de 2018**. Lei Geral de Proteção de Dados Pessoais (LGPD). Brasília, DF: Presidência da República, 2018. Disponível em: https://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.htm. Acesso em: 16 dez. 2026.
- MICROSOFT. **Norma de IA Responsável da Microsoft (Microsoft Responsible AI Standard)**. Redmond, WA: Microsoft, 2024. Disponível em: https://www.microsoft.com/ai/responsible-ai. Acesso em: 16 dez. 2026.
