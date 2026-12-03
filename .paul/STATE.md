---
description: "Flora Explorer JP — current position and accumulated context"
type: ProjectState
about: "Flora Explorer JP"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-12-02)

**Core value:** Moradores de João Pessoa descobrem e registram a flora da rua com o celular; os registros viram catálogo coletivo e mapa de incidência (nativas × exóticas/invasoras) útil para gestores ambientais.
**Current focus:** v0.1 — Phase 1 Fundação

## Current Position

Milestone: v0.1 Initial Release
Phase: 1 of 5 (Fundação) — Applying (2 of 3 plans complete)
Plan: 01-03 applying (Tasks 1–2 feitas; checkpoint de merge pendente)
Status: APPLY em andamento
Last activity: 2026-12-03 14:40 — PR #4 com imagens, CI e revisões aplicadas

Progress:
- Milestone: [█░░░░░░░░░] 13%
- Phase 1: [██████░░░░] 67%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ◐        ○     [Applying - checkpoint de merge]
```

## Accumulated Context

### Decisions
- PAUL único na raiz do repo (não por módulo, apesar do README prever init por módulo)
- Stack: FastAPI + PWA React + PostgreSQL/PostGIS + Docker Compose
- Identificador configurável (Pl@ntNet, iNaturalist, outros)
- Fatia mínima ponta a ponta antes de gamificação
- 01-01: módulos = pacotes `flora-<m>` sem import cruzado; CI com `ci-ok` como check único; `fastapi[standard]`
- 01-03: deploy = imagens no GHCR publicadas só após ci-ok verde em main; main protegida (PR + ci-ok, admins incluídos)
- 01-02: schema + papel LOGIN por módulo; regras de produto em CHECK; `DATABASE_URL` opcional (POSTGRES_PASSWORD + DB_PORTA); migrações 001 corrigidas no lugar

### Deferred Issues
- Política de borrão/recorte de pessoa ou residência nas fotos (bloqueia exposição pública de imagem)
- Proposta C4 (`especie_nome_popular`) aguarda aceite do grupo
- Scripts de infra conectam como superusuário + SET ROLE; trocar por conexão direta `<m>_app` antes de banco persistente compartilhado (/security-review 01-02)

### Blockers/Concerns
- Artefatos de entrada listados no README ausentes do repo: `CONTRATOS.md`, FI-01 de cada integrante, teste de independência, telas e arquitetura do Trabalho 1 (ADR-0003, ADR-0006, REQ-70..73, `modelo-dados.md`)
- Responsáveis de `captura` e `identificacao` a definir
- Prazo curto: 2026-12-17
- `main` sem proteção de branch até o 01-03

## Session Continuity

Last session: 2026-12-03 14:10
Stopped at: APPLY 01-03, checkpoint human-verify (merge do PR #4)
Next action: aprovar merge do PR #4; depois Task 3 (publicação verificada + proteção de main)
Resume file: .paul/phases/01-fundacao/01-03-PLAN.md

---
*STATE.md — Updated after every significant action*
