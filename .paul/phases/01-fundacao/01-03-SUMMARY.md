---
phase: 01-fundacao
plan: 03
subsystem: infra
tags: [docker, ghcr, github-actions, branch-protection]

requires:
  - phase: 01-fundacao
    provides: CI por módulo com ci-ok (01-01); job infra e Compose (01-02)
provides:
  - Uma imagem Docker por módulo (infra/docker/Dockerfile, ARG MODULO), não root, só com o pacote do módulo
  - Job imagem (build + teste de /saude) em todo PR, exigido pelo ci-ok
  - Job publicar: só em push na main, após ci-ok, envia ao GHCR exatamente a imagem testada
  - main protegida (PR + ci-ok obrigatório, branch atualizado, admins incluídos)
  - QUESTIONARIO.md com as decisões do grupo para as fases 2 a 5
affects: [fase 2 em diante: todo código entra por PR; servidor futuro puxa as imagens do GHCR]

tech-stack:
  added: [docker/setup-buildx-action@v3, docker/build-push-action@v6, docker/login-action@v3, actions/upload-artifact@v4, actions/download-artifact@v4, ghcr.io/astral-sh/uv:0.11.11]
  patterns:
    - "Imagem testada = imagem publicada (artefato do job imagem, sem rebuild)"
    - "latest só avança se o sha ainda for o topo de main"
    - "Compose apps só puxa imagens publicadas (pull_policy: always, sem build)"

key-files:
  created: [infra/docker/Dockerfile, .dockerignore, QUESTIONARIO.md]
  modified: [.github/workflows/ci.yml, docker-compose.yml, README.md]

key-decisions:
  - "Alvo de deploy = GHCR (sem servidor nesta fase)"
  - "Proteção de main com 0 aprovações: o gate é o CI; aprovação de colega fica para o grupo decidir (QUESTIONARIO 1.2)"
  - "Verificação do pull anônimo repassada aos alunos (visibilidade de pacote só muda pela UI)"

duration: ~25min de execução (+ espera de CI e revisões)
started: 2026-12-03T14:00:00-03:00
completed: 2026-12-03T14:26:00-03:00
description: "Uma imagem por módulo, testada em todo PR e publicada no GHCR só com ci-ok verde em main, com main protegida exigindo PR e ci-ok."
type: Summary
about: "Flora Explorer JP"
---

# Phase 1 Plan 03: Deploy condicionado ao CI verde Summary

**Uma imagem por módulo, testada em todo PR e publicada no GHCR só com `ci-ok` verde em `main`, com `main` protegida exigindo PR e `ci-ok`.**

## Performance

| Metric | Value |
|--------|-------|
| Tasks | 3 auto + 1 checkpoint (approved) |
| PR | [#4](https://github.com/ddea-ufpb/flora-explorer-jp/pull/4), merge `bacb069` |
| Run de main | [47161160457](https://github.com/ddea-ufpb/flora-explorer-jp/actions/runs/47161160457) |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Imagem por módulo que sobe e responde | Pass | 4 imagens locais: uid 10001, `/saude` com o módulo certo, só `flora_<m>` importável, sem pytest/psycopg, `/app` só com `.venv`; Compose `apps` respondeu em 8001..8004 |
| AC-2: Imagem testada em todo PR | Pass | Run de PR [47159101374](https://github.com/ddea-ufpb/flora-explorer-jp/actions/runs/47159101374): `imagem` ×4 verde, `ci-ok` verde, `publicar` skipped |
| AC-3: Publicação só com CI verde | Pass, pull pendente | Verde: `publicar` ×4 em main, tags `bacb069…` e `latest` (mesmo digest, ex. mapa `sha256:c13b28a7…`). Vermelho: prova [47158372007](https://github.com/ddea-ufpb/flora-explorer-jp/actions/runs/47158372007) (push em `prova/deploy-vermelho` com `publicar` liberado e teste quebrado → `modulo (mapa)` e `ci-ok` vermelhos, `publicar` skipped). **Pull anônimo:** `unauthorized` porque os pacotes nasceram privados; tornar públicos ficou com os alunos (QUESTIONARIO §0) |
| AC-4: main protegida | Pass | API: `contexts=["ci-ok"]`, `strict=true`, `enforce_admins=true`, PR obrigatório, sem force-push/exclusão. Push direto: `GH006: Protected branch update failed` |

## Accomplishments

- Único caminho até o registro: PR → `ci-ok` verde → merge → `ci-ok` verde em main → `publicar`
- A imagem publicada é bit a bit a que passou no teste de fumaça
- Fase 1 completa; perguntas das fases seguintes entregues aos alunos em `QUESTIONARIO.md`

## Task Commits

| Task | Commit | Type | Description |
|------|--------|------|-------------|
| Tasks 1–2 | `9bf2bc7` | feat | Dockerfile, .dockerignore, Compose apps, jobs imagem/publicar, README |
| Prova | `0189079` | test | Branch `prova/deploy-vermelho` (apagado, nunca mesclado) |
| Revisão | `4cc19a4` | fix | Achados do /code-review |
| Task 3 | — | — | Merge `bacb069`, proteção via API |

## Decisions Made

| Decision | Rationale | Impact |
|----------|-----------|--------|
| GHCR como alvo | Sem servidor disponível; imagens servem a qualquer host depois | Servidor da demo final é pergunta 8.1 do questionário |
| `publicar` envia artefato do `imagem` | /code-review: rebuild podia publicar imagem não testada (base por tag, cache evictado) | Sem checkout no job com `packages: write` |
| `latest` condicionado ao topo de main | Re-run de commit antigo não volta `latest` | Tag do sha sempre publicada |
| Compose `apps` sem `build`, `pull_policy: always` | Evita código local com nome de imagem publicada | Build local usa `flora-<m>:local` |
| 0 aprovações na proteção | Um mantenedor ativo hoje | Questionário 1.2 decide |

## Deviations from Plan

| Type | Count | Impact |
|------|-------|--------|
| Review fixes | 6 | 1 important + 5 nits, todos aplicados em `4cc19a4` |
| Deferred | 1 | Pull anônimo (visibilidade dos pacotes) |
| Scope additions | 1 | `QUESTIONARIO.md`, a pedido do usuário |

1. **Concurrency** por módulo (`publicar-<m>`) em vez de grupo único `publicar-main`: jobs da matriz não se bloqueiam.
2. **Prova vermelha** feita com o `publicar` antigo (rebuild); a correção posterior não mexeu no gate (`needs: ci-ok` + `if`), só no conteúdo publicado. O caminho novo (artefato) foi exercitado no run verde de main.
3. **actionlint** não rodou (Docker sem credential helper para puxar a imagem); YAML validado por parse e pelo próprio Actions.

### Deferred Items

- Tornar públicos `flora-captura`, `flora-identificacao`, `flora-catalogo`, `flora-mapa` no GHCR e conferir `docker pull` anônimo + `/saude` (QUESTIONARIO §0, quem tiver admin na org).

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| `docker compose up --wait` com `TAG=local` pendurou a primeira vez (imagem inexistente) | Imagens retagueadas; Compose subiu os quatro |
| `gh` sem escopo `read:packages` | Pull testado anonimamente; pendência registrada |

## Skill Audit

| Expected Skill | Invoked? | Gap? | Notes |
|----------------|----------|------|-------|
| /code-review | ✓ | - | 6 achados (1 important), todos corrigidos |
| /security-review | ✓ | - | Nenhuma vulnerabilidade (fork PR sem `packages: write`, cache gha por ref, sem injeção em `${{ }}`, imagem sem segredos) |
| /impeccable | n/a | - | Sem UI |
| dataviz | n/a | - | — |

Skill audit: All required skills invoked ✓

## Next Phase Readiness

**Ready:**
- Fundação completa: módulos, CI, banco com restrições, deploy com gate, main protegida

**Concerns:**
- Fase 2 depende das respostas do `QUESTIONARIO.md` (responsáveis, provedor e chave, storage, fila, autenticação, privacidade)
- Pacotes GHCR ainda privados

**Blockers:**
- Responsáveis de `captura` e `identificacao` (QUESTIONARIO 1.1)

---
*Phase: 01-fundacao, Plan: 03*
*Completed: 2026-12-03*
