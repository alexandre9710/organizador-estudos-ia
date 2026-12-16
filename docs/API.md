# Documentação da API — Organizador de Estudos com IA

Este documento especifica o contrato de interface HTTP/JSON entre o cliente (frontend/consumidores) e o backend Flask do **Organizador de Estudos com IA**.

- **URL Base Local:** `http://127.0.0.1:5000`
- **Formato de Dados:** `application/json` (UTF-8)
- **Autenticação:** Baseada em cookie de sessão HTTP (`session`) assinado pelo Flask (`HttpOnly`, `SameSite=Lax`).

> **Nota sobre compatibilidade:** Como o backend e o frontend pertencem a frentes paralelas em evolução, este documento registra o contrato alvo unificado, indicando eventuais aliases presentes na versão inicial de `app.py` (ex.: `/sair` para logout e `/api/admin/excluir-usuario/<id>` para remoção de usuário).

---

## 1. Resumo dos Endpoints

| Método | Rota | Autenticação / Perfil | Descrição |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/cadastrar` | Pública | Cadastra novo usuário (`aluno`) com aceite LGPD |
| `POST` | `/api/login` | Pública | Autentica usuário e inicia sessão |
| `POST` | `/api/logout` | Autenticado (`aluno` ou `admin`) | Encerra a sessão atual |
| `POST` | `/gerar-plano` | Autenticado (`aluno` ou `admin`) | Gera cronograma de estudos via IA/fallback e salva no banco |
| `GET` | `/historico` *(alias `/api/planos`)* | Autenticado (`aluno` ou `admin`) | Lista planos salvos do usuário autenticado |
| `DELETE` | `/api/planos/<id>` | Autenticado (dono do plano) | Exclui um plano específico do usuário |
| `GET` | `/api/admin/dados` | Admin (`tipo == 'admin'`) | Lista todos os usuários e planos do sistema |
| `DELETE` | `/api/admin/usuarios/<id>` | Admin (`tipo == 'admin'`) | Exclui usuário de terceiro (em cascata) |

---

## 2. Detalhamento dos Endpoints

### 2.1 `POST /api/cadastrar`
Cria uma nova conta de estudante. Exige aceite explícito da LGPD (`lgpd: true`).

- **Autenticação:** Não requerida.
- **Request Body:**
```json
{
  "nome": "Lucas Mendes",
  "email": "lucas.mendes@exemplo.com",
  "senha": "Estudos2026",
  "lgpd": true
}
```
- **Respostas:**
  - `200 OK` / `201 Created`:
    ```json
    { "mensagem": "Cadastro realizado com sucesso! Faça login para continuar." }
    ```
  - `400 Bad Request`: Campos obrigatórios ausentes, e-mail inválido, senha fora do padrão, `lgpd != true` ou e-mail já cadastrado.
  - `500 Internal Server Error`: Erro inesperado de persistência.

- **Exemplo `curl`:**
```bash
curl -X POST http://127.0.0.1:5000/api/cadastrar \
  -H "Content-Type: application/json" \
  -d '{"nome":"Lucas Mendes","email":"lucas@exemplo.com","senha":"Estudos2026","lgpd":true}'
```

---

### 2.2 `POST /api/login`
Autentica o usuário e grava o cookie de sessão (`Set-Cookie`).

- **Autenticação:** Não requerida.
- **Request Body:**
```json
{
  "email": "lucas@exemplo.com",
  "senha": "Estudos2026"
}
```
- **Respostas:**
  - `200 OK`:
    ```json
    { "tipo": "aluno" }
    ```
  - `400 Bad Request`: E-mail ou senha não informados.
  - `401 Unauthorized`: Credenciais inválidas.

- **Exemplo `curl` (salvando cookie em `cookies.txt`):**
```bash
curl -c cookies.txt -X POST http://127.0.0.1:5000/api/login \
  -H "Content-Type: application/json" \
  -d '{"email":"lucas@exemplo.com","senha":"Estudos2026"}'
```

---

### 2.3 `POST /api/logout`
Limpa a sessão ativa do usuário. *(Obs.: na rota web legada também existe `GET /sair` com redirecionamento).*

- **Autenticação:** Requer sessão ativa.
- **Respostas:**
  - `204 No Content`: corpo vazio (sessão encerrada).
  - `401 Unauthorized`: Usuário não autenticado.

- **Exemplo `curl`:**
```bash
curl -b cookies.txt -X POST http://127.0.0.1:5000/api/logout
```

---

### 2.4 `POST /gerar-plano`
Valida os parâmetros de estudo, consulta o provedor de IA (OpenRouter preferencial, Gemini opcional ou fallback determinístico local), valida a saída com Pydantic e persiste o plano no banco.

- **Autenticação:** Requer sessão ativa.
- **Request Body:**
```json
{
  "materia": "Estruturas de Dados em Python",
  "objetivo": "Dominar listas, pilhas, filas e árvores para entrevista técnica",
  "horas": 10
}
```
- **Regras de Validação:** `materia` (1–150 chars), `objetivo` (1–500 chars), `horas` (inteiro entre `1` e `60`).
- **Respostas:**
  - `200 OK`:
    ```json
    {
      "cronograma": "Plano de Estudos: Estruturas de Dados em Python\n[fonte: openrouter]\n...",
      "fonte": "openrouter",
      "usou_fallback": false
    }
    ```
  - `400 Bad Request`: Campos ausentes ou inválidos.
  - `401 Unauthorized`: Sessão expirada ou ausente.
  - `429 Too Many Requests`: Limite `RATE_LIMIT_PER_MIN` excedido.

- **Exemplo `curl`:**
```bash
curl -b cookies.txt -X POST http://127.0.0.1:5000/gerar-plano \
  -H "Content-Type: application/json" \
  -d '{"materia":"Python e SQL","objetivo":"Projeto Integrador","horas":8}'
```

---

### 2.5 `GET /historico` ou `GET /api/planos`
Retorna a lista de planos de estudo pertencentes exclusivamente ao usuário autenticado, ordenados do mais recente para o mais antigo.

- **Autenticação:** Requer sessão ativa.
- **Respostas:**
  - `200 OK`:
    ```json
    [
      {
        "id": 1,
        "materia": "Python e SQL",
        "objetivo": "Projeto Integrador",
        "horas_disponiveis": 8,
        "cronograma_ia": "Plano de Estudos: Python e SQL..."
      }
    ]
    ```
  - `401 Unauthorized`: Não autorizado.

- **Exemplo `curl`:**
```bash
curl -b cookies.txt -X GET http://127.0.0.1:5000/historico
```

---

### 2.6 `DELETE /api/planos/<id>`
Exclui um plano de estudo do histórico do próprio usuário autenticado.

- **Autenticação:** Requer sessão ativa e propriedade do registro (`planos_estudo.usuario_id == session['usuario_id']`).
- **Respostas:**
  - `200 OK`:
    ```json
    { "mensagem": "Plano removido com sucesso." }
    ```
  - `401 Unauthorized`: Sessão ausente.
  - `403 Forbidden`: Tentativa de excluir plano pertencente a outro usuário.
  - `404 Not Found`: Plano não encontrado.

- **Exemplo `curl`:**
```bash
curl -b cookies.txt -X DELETE http://127.0.0.1:5000/api/planos/1
```

---

### 2.7 `GET /api/admin/dados`
Retorna a visão consolidada de usuários cadastrados (sem hashes de senha) e planos gerados para auditoria administrativa.

- **Autenticação:** Requer sessão com `tipo == 'admin'`.
- **Respostas:**
  - `200 OK`:
    ```json
    {
      "usuarios": [
        {
          "id": 2,
          "nome": "Lucas Mendes",
          "email": "lucas@exemplo.com",
          "tipo": "aluno",
          "data_criacao": "16/12/2026 10:00"
        }
      ],
      "planos": [
        {
          "id": 1,
          "aluno": "Lucas Mendes",
          "materia": "Python e SQL",
          "objetivo": "Projeto Integrador",
          "horas_disponiveis": 8
        }
      ]
    }
    ```
  - `403 Forbidden`: Usuário não autenticado como administrador.

- **Exemplo `curl`:**
```bash
curl -b admin_cookies.txt -X GET http://127.0.0.1:5000/api/admin/dados
```

---

### 2.8 `DELETE /api/admin/usuarios/<id>`
Remove a conta de um usuário e, por integridade referencial (`ON DELETE CASCADE`), todos os seus planos vinculados. Bloqueia a autoexclusão do administrador logado. *(Obs.: na rota legada também existe `DELETE /api/admin/excluir-usuario/<id>`).*

- **Autenticação:** Requer sessão com `tipo == 'admin'`.
- **Respostas:**
  - `200 OK`:
    ```json
    { "mensagem": "Usuário removido com sucesso." }
    ```
  - `400 Bad Request`: Tentativa de excluir a própria conta administrativa.
  - `403 Forbidden`: Acesso negado para perfil não-admin.
  - `404 Not Found`: Usuário informado não existe.

- **Exemplo `curl`:**
```bash
curl -b admin_cookies.txt -X DELETE http://127.0.0.1:5000/api/admin/usuarios/2
```

---

## 3. Tabela Consolidada de Códigos de Erro

| Código HTTP | Significado | Exemplo de Retorno |
| :---: | :--- | :--- |
| `400` | Erro de validação ou regra de negócio | `{"erro": "Informe um numero inteiro de horas entre 1 e 60."}` |
| `401` | Sessão ausente/expirada ou credenciais inválidas | `{"erro": "Sessão expirada. Faça login novamente."}` |
| `403` | Perfil sem permissão ou acesso a recurso de terceiro | `{"erro": "Acesso negado"}` |
| `404` | Recurso não localizado | `{"erro": "Plano não encontrado."}` |
| `429` | Limite de requisições por minuto atingido | `{"erro": "Limite de requisições excedido. Tente novamente em instantes."}` |
| `500` | Falha interna inesperada | `{"erro": "Erro interno do servidor."}` |
