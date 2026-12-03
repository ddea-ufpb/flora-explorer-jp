---
phase: 01-fundacao
plan: 02
subsystem: database
tags: [postgres, postgis, docker-compose, psycopg, github-actions]

requires:
  - phase: 01-fundacao
    provides: workspace uv com os quatro módulos e CI com ci-ok (01-01)
provides:
  - Postgres 17 + PostGIS 3.5 no Docker Compose (só em 127.0.0.1, porta configurável)
  - Um schema e um papel LOGIN por módulo, sem acesso cruzado
  - Migrações por módulo idempotentes (infra/db/migrar.py) e seeds do Trabalho 2 idempotentes
  - Regras de produto no DDL com testes que provam a rejeição, rodando no CI contra PostGIS real
affects: [01-03 deploy, fase 2 captura/identificação, fase 3 catálogo/mapa]

tech-stack:
  added: [postgis/postgis:17-3.5, psycopg[binary]]
  patterns:
    - "Migração = modulos/<m>/db/migracoes/NNN_nome.sql, aplicada com SET ROLE <m>_app e registrada em <m>.schema_migracao"
    - "Regra de produto que importa vira CHECK no banco, com teste do inválido e do válido"
    - "Teste de banco falha (não pula) sem banco configurado"

key-files:
  created: [docker-compose.yml, .env.example, infra/db/init/20_schemas_e_papeis.sh, infra/db/_conexao.py, infra/db/migrar.py, infra/db/carregar_seeds.py, modulos/*/db/migracoes/001_*.sql, modulos/*/tests/conftest.py, modulos/*/tests/test_schema.py]
  modified: [.github/workflows/ci.yml, README.md, pyproject.toml, modulos/*/pyproject.toml, uv.lock]

key-decisions:
  - "Init como script shell (20_*.sh) para receber as senhas dos papéis via psql -v, sem senha no SQL versionado"
  - "DATABASE_URL opcional: sem ela, URL montada de POSTGRES_PASSWORD + DB_PORTA"
  - "Migrações 001 corrigidas no lugar (banco ainda só local/CI, nada publicado)"

patterns-established:
  - "foto_chave = chave de objeto por lista de caracteres permitidos, nunca URL"
  - "Comparação de texto em CHECK com COLLATE \"C\""

duration: ~3h (inclui revisões)
started: 2026-12-02T16:54:44-03:00
completed: 2026-12-03T13:50:00-03:00
description: "PostGIS no Compose com schema e papel por módulo, regras de produto no DDL provadas por testes, seeds do Trabalho 2 idempotentes e CI contra banco real."
type: Summary
about: "Flora Explorer JP"
---

# Phase 1 Plan 02: Banco com restrições no schema Summary

**PostGIS no Compose com schema e papel por módulo, regras de produto no DDL provadas por testes, seeds do Trabalho 2 idempotentes e CI contra banco real.**

## Performance

| Metric | Value |
|--------|-------|
| Duration | ~3h (APPLY + /code-review + /security-review + correções) |
| Started | 2026-12-02T16:54:44-03:00 |
| Completed | 2026-12-03 |
| Tasks | 3 de 3 |
| Testes | 52 passando na raiz (48 de schema + 4 de saúde) |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Um schema e um papel por módulo | Pass | Init cria `<m>_app` e schema `<m>` com `REVOKE ALL FROM PUBLIC`; teste do `mapa` recebe `InsufficientPrivilege` em `catalogo.especie_catalogo` |
| AC-2: Migrações idempotentes | Pass | `migrar.py` 2× em volume novo: segunda execução "nada a aplicar" nos 4 módulos |
| AC-3: Seeds sem edição e idempotentes | Pass | 872 / 2121 / 4573 / 31 após 1ª e 2ª carga; `git diff main -- 'modulos/*/enriquecimento'` vazio |
| AC-4: Regras de produto no banco | Pass | CHECK de identificação (contraprova: remover o CHECK derruba 3 testes); foto_chave nunca URL (inclui ` https://`, `//host`, `s3://`, `/abs`, `..`); célula `31985:<E>:<N>`; enums de origem/ameaça/licença |
| AC-5: Geometria PostGIS | Pass | `geom` gerada em SRID 4326 com GIST; `ST_Within` no bbox de JP em captura e mapa |
| AC-6: CI com banco real | Pass | Serviço PostGIS no CI; run verde [46965993614](https://github.com/ddea-ufpb/flora-explorer-jp/actions/runs/46965993614); após as correções da revisão, ver PR #3 |

## Accomplishments

- Regras que importam para o produto são garantia do banco, não convenção de aplicação
- Independência entre módulos materializada também na persistência (papel por schema)
- Ambiente local reproduzível: `docker compose up -d db --wait` + migrar + seeds, tudo idempotente

## Task Commits

| Task | Commit | Type | Description |
|------|--------|------|-------------|
| Tasks 1–3 | `25f443b` | feat | Compose, init, migrar/seeds, migrações 001, testes, CI, README |
| Revisão | `2d240ab` | fix | Achados do /code-review (URL do banco, foto_chave, collation, bit +x, lint de infra, docs) |

PR: https://github.com/ddea-ufpb/flora-explorer-jp/pull/3 (empilhado sobre #2)

## Decisions Made

| Decision | Rationale | Impact |
|----------|-----------|--------|
| Init em `20_schemas_e_papeis.sh` (plano previa `00_*.sql`) | Senhas dos papéis vêm do ambiente via `psql -v`; nenhum segredo no repo público | Mesmo script roda no entrypoint do Compose e no CI |
| Porta do host configurável (`DB_PORTA`) | Postgres nativo do WSL ocupava 5432 | Local usa 55432; padrão continua 5432 |
| `DATABASE_URL` opcional | `.env.example` fixava porta e senha, divergindo de `DB_PORTA`/`POSTGRES_PASSWORD` | Uma fonte de verdade para a conexão |
| Corrigir 001 no lugar, sem 002 | Banco nunca saiu de local/CI efêmero | Quem já tinha volume local recria com `docker compose down -v` |

## Deviations from Plan

### Summary

| Type | Count | Impact |
|------|-------|--------|
| Auto-fixed | 4 | Necessários para rodar no ambiente real |
| Review fixes | 6 | Achados do /code-review, todos aplicados |
| Deferred | 1 | Endurecimento sugerido pelo /security-review |

### Auto-fixed Issues

1. **Init `.sql` → `.sh`**: senhas por variável sem versionar segredo.
2. **Porta 5432 ocupada no WSL**: `DB_PORTA` no Compose e no `.env`.
3. **README**: seção de banco no lugar certo e estrutura atualizada.
4. **Grupo dev por módulo** (`pytest`, `psycopg[binary]`): `uv run --package` acha as dependências de teste.

### Review fixes (/code-review, commit `2d240ab`)

1. **Important — `.env.example`**: `DATABASE_URL` fixa (porta 5432 e senha de exemplo) divergia de `DB_PORTA`/`POSTGRES_PASSWORD`. Agora opcional; scripts e testes montam a URL.
2. **`foto_chave`**: negação de `^https?://` deixava passar ` https://`, `//host`, `s3://`. Agora lista de caracteres permitidos + sem `//`, `..`, barra inicial; 5 casos novos nos testes. (Regex do PG limita repetição a 255, por isso `*` + `length <= 512`.)
3. **`binomio_a < binomio_b`**: `COLLATE "C"`, independente da collation do banco.
4. **Parser do `.env`**: tira aspas como o Compose.
5. **Init sem bit de execução**: entrypoint fazia `source` e o `set -euo pipefail` vazava; agora `100755`.
6. **`infra/` fora do lint do CI**: novo job `infra`, exigido pelo `ci-ok`.

Docs atualizadas a pedido: README com status da Fase 1, regras do DDL por módulo e configuração da conexão.

### Deferred Items

- **/security-review (não bloqueante):** `migrar.py`/`carregar_seeds.py` conectam como superusuário e fazem `SET ROLE <m>_app`. Um trigger plantado por quem tem a credencial de um módulo poderia fazer `RESET ROLE` e escalar. Hoje sem caminho realista (confiança 3/10). Rever quando as APIs conectarem com o papel do módulo e houver banco persistente compartilhado: conectar direto como `<m>_app` com `DB_SENHA_<M>`.

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| `uv sync --locked` sem `--all-packages` desinstala os membros localmente | Local usa `--all-packages`; CI usa `uv run --package` |
| `invalid repetition count(s)` com `{0,511}` | PG limita a 255; trocado por `*` + `length` |

## Skill Audit

| Expected Skill | Invoked? | Gap? | Notes |
|----------------|----------|------|-------|
| /code-review | ✓ | - | 6 achados (1 important, 5 nit), todos corrigidos em `2d240ab` |
| /security-review | ✓ | - | Nenhuma vulnerabilidade de alta confiança; 1 candidata descartada (3/10) e registrada como diferida |
| /impeccable | n/a | - | Sem UI |
| dataviz | n/a | - | optional |

Skill audit: All required skills invoked ✓

## Next Phase Readiness

**Ready:**
- Schema por módulo pronto para a Fase 2 (`captura.registro`, `identificacao.identificacao`)
- `ci-ok` agrega módulos + infra: nome estável para a proteção de `main` no 01-03

**Concerns:**
- `autor_id` sem FK até existir tabela de usuários (Fase 2)
- Endurecimento do acesso dos scripts de infra (diferido acima)

**Blockers:**
- None para o 01-03 (alvo de deploy a decidir)

---
*Phase: 01-fundacao, Plan: 02*
*Completed: 2026-12-03*
