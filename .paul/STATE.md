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
Phase: 1 of 5 (Fundação) — Complete (3 of 3 plans)
Plan: 01-03 complete; next: Phase 2 planning
Status: Phase 1 complete, ready for Phase 2 PLAN
Last activity: 2026-12-03 14:26 — UNIFY 01-03; QUESTIONARIO.md entregue aos alunos

Progress:
- Milestone: [██░░░░░░░░] 20%
- Phase 1: [██████████] 100%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ✓        ✓     [Loop complete - Phase 1 done]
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
- Fase 2 depende das respostas do `QUESTIONARIO.md` (prazo: próxima sessão)
- Pacotes GHCR privados; tornar públicos (QUESTIONARIO §0)

## Session Continuity

Last session: 2026-12-03 14:40
Stopped at: Pausa após Fase 1 completa (01-03 fechado, QUESTIONARIO.md entregue)
Next action: ler respostas do QUESTIONARIO.md (e conferir pacotes GHCR públicos), depois /paul:plan para a Fase 2
Resume file: .paul/HANDOFF-2026-12-03.md
Resume context:
- main protegida: todo commit (inclusive PAUL) entra por PR com ci-ok verde; merge só com aprovação do usuário
- Fase 2 travada nas seções 1–4 do QUESTIONARIO.md (responsáveis, auth, storage, fila, provedor/chave, limiar)
- Pacotes GHCR privados; pull anônimo pendente (QUESTIONARIO §0)
Git strategy: branch + PR (main protegida)

---
*STATE.md — Updated after every significant action*
