## W01 · Entrar no painel

- **Superfície · ator:** painel web · professor e pesquisador
- **Objetivo:** entrar no painel com a conta Google autorizada.
- **Chega de / vai para:** acesso direto ao endereço do painel ou sessão expirada → P01 (professor) · G01 (pesquisador)
- **Mostra:** nome do sistema, frase "Painel para professores e pesquisadores", botão "Entrar com Google", nota "O acesso é liberado pela equipe do projeto".
- **Coleta:** `id_token` · string (Google) · obrigatório.
- **Ações:**
  - "Entrar com Google" (primário) → `criarSessao` (`origem = painel`) → por `usuario.papel`: P01 ou G01
- **Estados:**
  - carregando: botão "Entrando…" desabilitado
  - vazio: não se aplica
  - erro: 401 → "Não conseguimos entrar com essa conta"; `SEM_ACESSO_PAINEL` (403) → "Esta conta não tem acesso ao painel. Fale com a equipe do projeto." (REQ-03)
  - sucesso: redireciona pelo papel (REQ-01, REQ-03)
  - offline: "Sem conexão. Verifique sua internet." e botão desabilitado
  - sem permissão: chegada por sessão expirada mostra "Sua sessão expirou. Entre de novo." (REQ-04); conta de adolescente → mesma mensagem de `SEM_ACESSO_PAINEL`
- **Regras:** papel vem da lista de acesso do deploy (REQ-03); o painel não cria contas de adolescente.
- **Requisitos · contrato:** REQ-01, REQ-03, REQ-04 · `POST /auth/sessao` (`criarSessao`)
- **Acessibilidade:** tela operável só por teclado; mensagem de erro em região *live* e associada ao botão.
- **Anexo:** —
