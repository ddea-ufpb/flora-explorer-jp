---
phase: 01-fundacao
plan: 01
subsystem: infra
tags: [uv, fastapi, pytest, ruff, github-actions]

requires: []
provides:
  - Workspace uv com quatro pacotes de módulo (flora-captura, flora-identificacao, flora-catalogo, flora-mapa)
  - App FastAPI por módulo com GET /saude
  - CI por módulo com job agregador ci-ok, comprovadamente vermelho quando deve
affects: [01-02 banco, 01-03 deploy/proteção de branch, todas as fases seguintes]

tech-stack:
  added: [uv workspace, fastapi[standard], pytest, ruff, httpx, actions/checkout@v4, astral-sh/setup-uv@v6]
  patterns:
    - "Módulo = pacote flora-<m> em modulos/<m>/src/flora_<m>/, tests em modulos/<m>/tests/"
    - "Sem import entre módulos; contrato entre eles via HTTP/CONTRATOS.md"
    - "CI: matriz por módulo sem fail-fast + ci-ok como check único exigível"

key-files:
  created: [pyproject.toml, uv.lock, .python-version, .github/workflows/ci.yml, modulos/*/pyproject.toml, modulos/*/src/flora_*/app.py, modulos/*/tests/test_saude.py]
  modified: [README.md]

key-decisions:
  - "Dependência dos módulos é fastapi[standard] (CLI + uvicorn) em vez de fastapi"
  - "push só em main; PRs validados pelo evento pull_request"
  - "pytest com --import-mode=importlib para rodar todos os módulos a partir da raiz"

patterns-established:
  - "Nome de módulo como constante MODULO em app.py"
  - "Dados do Trabalho 2 (coleta/, enriquecimento/) fora do lint e intocados"

duration: ~90min
started: 2026-12-02T15:21:35-03:00
completed: 2026-12-02T16:49:40-03:00
description: "Quatro módulos FastAPI num workspace uv, com CI por módulo no GitHub Actions comprovadamente vermelho para teste quebrado e erro de lint."
type: Summary
about: "Flora Explorer JP"
---

# Phase 1 Plan 01: Scaffold dos módulos + CI Summary

**Quatro módulos FastAPI num workspace uv, com CI por módulo no GitHub Actions comprovadamente vermelho para teste quebrado e erro de lint.**

## Performance

| Metric | Value |
|--------|-------|
| Duration | ~90 min (inclui espera do GitHub Actions) |
| Started | 2026-12-02T15:21:35-03:00 |
| Completed | 2026-12-02T16:49:40-03:00 |
| Tasks | 3 de 3 (2 auto + 1 checkpoint aprovado) |
| Files modified | 21 (+ .paul/) |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Cada módulo roda e testa sozinho | Pass | `uv run --package flora-<m> pytest` passa nos 4; grep não acha import cruzado. Texto do AC corrigido para `uv sync --all-packages` (achado da revisão) |
| AC-2: Rota de saúde por módulo | Pass | Testes nos 4 módulos; `fastapi dev` do mapa respondeu `{"modulo":"mapa","status":"ok"}` |
| AC-3: CI verde no estado correto | Pass | [46940721762](https://github.com/ddea-ufpb/flora-explorer-jp/actions/runs/46940721762), [46940799158](https://github.com/ddea-ufpb/flora-explorer-jp/actions/runs/46940799158), após correções [46956286231](https://github.com/ddea-ufpb/flora-explorer-jp/actions/runs/46956286231) |
| AC-4: CI falha quando deve | Pass | Teste quebrado: [46941257323](https://github.com/ddea-ufpb/flora-explorer-jp/actions/runs/46941257323) (`mapa`: `assert 200 == 500`, `ci-ok` vermelho). Lint: [46942807681](https://github.com/ddea-ufpb/flora-explorer-jp/actions/runs/46942807681) (`captura`: `F401`, `ci-ok` vermelho) |
| AC-5: Dados do Trabalho 2 intocados | Pass | `git diff --stat main -- 'modulos/*/coleta' 'modulos/*/enriquecimento'` vazio; excluídos no ruff |

## Accomplishments

- Cada módulo é um pacote independente, testável e executável sozinho
- Gate de CI com evidência objetiva de vermelho para teste e para lint, e check único `ci-ok` pronto para a proteção de branch (01-03)
- README com "Como rodar" verificado na prática

## Task Commits

| Task | Commit | Type | Description |
|------|--------|------|-------------|
| Tasks 1–2 | `f38eed3` | feat | Workspace, módulos, CI, README, .paul/ |
| Task 3 | `35a0699`, `b9e5e2f` | test | Commits de prova no branch `prova/ci-vermelho` (apagado) |
| Revisão | `d54759e` | fix | Achados do /code-review |

PR: https://github.com/ddea-ufpb/flora-explorer-jp/pull/2 (aberto, não mesclado)

## Files Created/Modified

| File | Change | Purpose |
|------|--------|---------|
| `pyproject.toml` | Created | Workspace uv, deps dev, ruff, isort first-party, pytest importlib |
| `uv.lock`, `.python-version` | Created | Lock único; Python 3.12 |
| `modulos/<m>/pyproject.toml` (×4) | Created | Pacote `flora-<m>`, dep `fastapi[standard]` |
| `modulos/<m>/src/flora_<m>/app.py` (×4) | Created | FastAPI + `GET /saude` |
| `modulos/<m>/tests/test_saude.py` (×4) | Created | Teste da rota de saúde |
| `.github/workflows/ci.yml` | Created | Matriz por módulo + `ci-ok` |
| `README.md` | Modified | Estrutura e "Como rodar" |

## Decisions Made

| Decision | Rationale | Impact |
|----------|-----------|--------|
| `fastapi[standard]` nos módulos | `fastapi dev` do README exige o extra; servidor será necessário no Compose | Traz uvicorn e httpx2 (some o aviso de depreciação do TestClient) |
| `push` só em `main` | Evita matriz em dobro em PR | PRs validados por `pull_request`; main validada no push |
| `--import-mode=importlib` | Quatro `test_saude.py` colidiam ao rodar da raiz | `uv run pytest` na raiz roda os 4 módulos |
| isort `known-first-party` = pacotes `flora_*` | Ordenação de imports estável entre local e CI | — |

## Deviations from Plan

### Summary

| Type | Count | Impact |
|------|-------|--------|
| Auto-fixed | 5 | Correções essenciais, sem aumento de escopo |
| Scope additions | 0 | — |
| Deferred | 0 | — |

**Total impact:** Correções necessárias para o plano funcionar como descrito; nenhuma mudança de escopo.

### Auto-fixed Issues

1. **Lint — ordenação de imports instável**: ruff via `flora_*` como terceiros. Fix: `known-first-party`. Task 1. Verificado com `ruff check`.
2. **Dependência — README com comando quebrado**: `fastapi dev` exigia `fastapi[standard]`. Fix: troca da dependência nos 4 módulos. Task 2. Verificado subindo o servidor e chamando `/saude`.
3. **Docs — `uv sync` não instala os módulos** (/code-review): README e AC-1 passam a usar `uv sync --all-packages`. Commit `d54759e`.
4. **Testes — colisão de `test_saude.py` na raiz** (/code-review): `--import-mode=importlib`. `uv run pytest` → 4 passed. Commit `d54759e`.
5. **CI — runs duplicados em PR** (/code-review): `push` limitado a `main`. Run seguinte teve só o evento `pull_request`. Commit `d54759e`.

### Deferred Items

None.

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| Troca `httpx` → `httpx2` negada pelo classificador de permissões (pacote não verificado) | Mantido `httpx`; o aviso sumiu porque `fastapi[standard]` já traz `httpx2` |
| API do GitHub mostrou o job `captura` "in_progress" com o run concluído | Log do job conferido: lint, formatação e teste passaram; status atualizou depois |
| Push do segundo commit de prova levou ~6 min para disparar o CI | Esperado; run veio e falhou pelo motivo certo |

## Skill Audit

| Expected Skill | Invoked? | Gap? | Notes |
|----------------|----------|------|-------|
| /code-review | ✓ | - | medium, sobre o PR #2; 4 achados (nit), 3 corrigidos, 1 resolvido neste commit de UNIFY |
| /impeccable | n/a | - | Sem UI |
| /security-review | n/a | - | Sem auth/rotas públicas/storage |
| dataviz | n/a | - | optional |

Skill audit: All required skills invoked ✓

## Next Phase Readiness

**Ready:**
- Lugar para o código de cada módulo e gate de CI funcionando
- `ci-ok` como nome estável para exigir na proteção de `main`

**Concerns:**
- PR #2 ainda não mesclado; `main` sem proteção de branch até o 01-03
- Repositório público: nenhum segredo pode entrar (chaves de identificador vão para `.env`/secrets)

**Blockers:**
- None para o 01-02. O desenho do schema seria melhor com `CONTRATOS.md` e `modelo-dados.md` no repo (ainda ausentes).

---
*Built with PAUL Framework v1.4 · https://chrisai.cv/skool · https://youtube.com/@chris-ai-systems*
*Phase: 01-fundacao, Plan: 01*
*Completed: 2026-12-02*
