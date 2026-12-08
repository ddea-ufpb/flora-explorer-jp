---
description: "Flora Explorer JP — current position and accumulated context"
type: ProjectState
about: "Flora Explorer JP"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-12-02)

**Core value:** Moradores de João Pessoa descobrem e registram a flora da rua com o celular; os registros viram catálogo coletivo e mapa de incidência (nativas × exóticas/invasoras) útil para gestores ambientais.
**Current focus:** v0.1 — Phase 2 Captura + Identificação (aguardando QUESTIONARIO.md)

## Current Position

Milestone: v0.1 Initial Release
Phase: 2 of 5 (Captura + Identificação) — Planning
Plan: 02-01 created, awaiting approval (fase dividida em 4 planos: 02-01 captura/envio, 02-02 captura/workers+C3/C4/E1/E3, 02-03 identificação, 02-04 integração)
Status: PLAN created, ready for APPLY
Last activity: 2026-12-08 — Created .paul/phases/02-captura-identificacao/02-01-PLAN.md

Progress:
- Milestone: [██░░░░░░░░] 20%
- Phase 2: [░░░░░░░░░░] 0%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ○        ○     [Plan created, awaiting approval]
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
- Fase 2 (QUESTIONARIO, PR #7): captura = Deivily (`dbreno`), identificação = Lucas (`LucasGabrielFontes`); sessão anônima emitida pelo servidor (JWT HS256, `SESSAO_SEGREDO`); foto nunca pública; MinIO privado com URL assinada 5 min; fila no Postgres (`SKIP LOCKED`), tarefa da identificação via `POST /interno/tarefas`; Pl@ntNet único provedor (500/dia, 20 simultâneas); limiar inicial 0,50; k ≥ 3 + `ATRASO_PUBLICACAO_H`
- Fase 2 dividida em 4 planos por módulo; PRs #8, #9 e #10 (CONTRATOS.md, especificações, gabarito) entram antes do APPLY do 02-01

### Deferred Issues
- Scripts de infra conectam como superusuário + SET ROLE; trocar por conexão direta `<m>_app` antes de banco persistente compartilhado (/security-review 01-02)

### Blockers/Concerns
- Artefatos de entrada listados no README ausentes do repo: `CONTRATOS.md`, FI-01 de cada integrante, teste de independência, telas e arquitetura do Trabalho 1 (ADR-0003, ADR-0006, REQ-70..73, `modelo-dados.md`)
- Prazo curto: 2026-12-17
- PRs #8, #9, #10 abertos (CI verde): merge antes do APPLY do 02-01
- GHCR: a organização bloqueia pacotes públicos ("disabled by organization administrators"); depende do dono da org (QUESTIONARIO §0)
- 1 aprovação obrigatória em main (checkpoint do 02-01): PRs do PAUL passam a depender de aprovação de Deivily ou Lucas

## Session Continuity

Last session: 2026-12-08
Stopped at: Plan 02-01 created
Next action: merge dos PRs #8, #9, #10; revisar e aprovar o plano, depois /paul:apply .paul/phases/02-captura-identificacao/02-01-PLAN.md
Resume file: .paul/phases/02-captura-identificacao/02-01-PLAN.md
Resume context:
- main protegida: todo commit (inclusive PAUL) entra por PR com ci-ok verde; merge só com aprovação do usuário
- Branch do plano: paul/plan-02-01 (inclui o commit de pausa do PR #6, que pode ser fechado)
Git strategy: branch + PR (main protegida)

---
*STATE.md — Updated after every significant action*
