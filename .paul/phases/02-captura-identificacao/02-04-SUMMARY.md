---
phase: 02-captura-identificacao
plan: 04
subsystem: infra
tags: [docker-compose, seaweedfs, e2e, github-actions, fastapi, postgres]

requires:
  - phase: 02-02
    provides: workers e saída da captura, C3, E1 consumido, DELETE + E3
  - phase: 02-03
    provides: C4, workers da identificação, plantnet-falso, E1 por outbox, E3 com lápide
provides:
  - C5 GET /interno/especies/resolver (catálogo) e C6 GET /interno/equivalencias (mapa), reais sobre os seeds
  - Compose com 9 serviços (APIs, workers, plantnet-falso, db, s3) e docker-compose.local.yml
  - infra/e2e/subir.sh + fluxo.py; job e2e exigido pelo ci-ok
affects: [fase 3 (catálogo e mapa consomem E1/E3 que já esperam na fila; PWA usa o Compose), fase 5 (latências do e2e como ponto de partida)]

tech-stack:
  added: [psycopg-pool no catálogo e no mapa]
  patterns: [override de Compose para build local com nome :local, e2e que faz o papel da PWA, segredos aleatórios por execução no CI]

key-files:
  created:
    - modulos/catalogo/src/flora_catalogo/{config,banco,interno,problemas,especies}.py
    - modulos/mapa/src/flora_mapa/{config,banco,interno,problemas,equivalencias}.py
    - modulos/{catalogo/tests/test_resolver,mapa/tests/test_equivalencias}.py
    - docker-compose.local.yml, infra/e2e/{subir.sh,fluxo.py}
  modified:
    - modulos/{catalogo,mapa}/src/*/app.py, modulos/{catalogo,mapa}/{pyproject.toml,tests/conftest.py}
    - docker-compose.yml, infra/s3/iniciar.sh, .github/workflows/ci.yml, .env.example, README.md, uv.lock

key-decisions:
  - "C5/C6 reais no catálogo e no mapa (em vez de duplos), só as consultas; consumo de E1/E3 fica na Fase 3"
  - "docker-compose.local.yml constrói flora-<m>:local; o arquivo principal continua só puxando o GHCR"
  - "PLANTNET_URL padrão do Compose = plantnet-falso; o real só com PLANTNET_URL e PLANTNET_CHAVE no .env"
  - "SeaweedFS: só o S3 fora do loopback; IAM embutido desligado"

patterns-established:
  - "Nome científico normalizado igual ao seed: espaços colapsados, sinal de híbrido colado ao epíteto"
  - "Pool que não abre é fechado na hora"

duration: ~1h30
started: 2026-12-10T19:50:00-03:00
completed: 2026-12-10T21:30:00-03:00
description: "Fluxo captura → identificação → E1 → DELETE/E3 no Docker Compose e no CI, com C5/C6 reais, workers, plantnet-falso e SeaweedFS só com o S3 exposto"
type: Summary
about: "Flora Explorer JP"
---

# Phase 2 Plan 04: Fluxo ponta a ponta no Compose — Summary

**A fatia da Fase 2 roda inteira no Docker Compose. O teste ponta a ponta faz o papel da PWA:**
1. abre a sessão e envia uma foto com GPS no EXIF;
2. a captura comprime a foto e tira o EXIF;
3. a identificação pede a foto, chama o `plantnet-falso` e resolve a espécie pelo C5 real (Opuntia dillenii, 1613);
4. o resultado volta à captura pelo E1;
5. o DELETE apaga os dados também na identificação (E3).

O teste roda no job `e2e` do CI, que o `ci-ok` passou a exigir.

## Performance

| Metric | Value |
|--------|-------|
| Duration | ~1h30 (APPLY → reviews) |
| Tasks | 3 de 3 |
| Files | 31 alterados (+1603 / −40) |
| Testes | catálogo 27, mapa 22 (eram 2 e 2 de schema/saúde); captura 162 e identificação 102 inalterados |
| E2E local | envio → identificado em 4,3 s; DELETE → E3 aplicado em 1,0 s |
| Job e2e no CI | ~81 s |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: C5 real | Pass | Maiúsculas, autor e espaços extras; híbridos ("Citrus × limon"); 404 problem+json; 422; 401 em 3 variantes; 503 sem token ou sem banco |
| AC-2: C6 real | Pass | Os dois lados do par; os 27 pares `mesma_especie`/alta devolvidos; os 4 `mesma_especie=false` nunca; nome sem par dá []; variedade e nome com autor; 401; 503 |
| AC-3: Compose sobe tudo | Pass | 9 serviços up (APIs healthy); uid 10001 em todos; portas só em 127.0.0.1; PLANTNET_URL padrão = plantnet-falso |
| AC-4: Fluxo ponta a ponta | Pass | identificado 1613 / 0,87; foto 1200×900 sem EXIF; tarefa concluída; E1 enviado à captura e pendente para catálogo e mapa; E3 apaga identificação, tarefa e E1 pendente, e grava a lápide |
| AC-5: SeaweedFS só com S3 | Pass | De outro container: 9333, 8080, 8888, 18888, 19333 e 18080 recusadas; 8333 aberta; bucket e healthcheck ok |
| AC-6: CI prova o fluxo | Pass | e2e verde; a prova de vermelho (`a1a2095`) falhou com "espécie inesperada"; revertida em `0c21812` |

## Verification Results

- `ruff check .` e `ruff format --check .`: ok
- `pytest` dos 4 módulos verde (com os workers do Compose parados, ver Issues)
- `docker compose ... --profile apps config`: válido nos dois arranjos (GHCR e local)
- `infra/e2e/subir.sh` + `fluxo.py`: verde localmente (DB_PORTA=55442)
- Nenhum segredo novo versionado; no CI, o `.env` é gerado com `openssl rand` a cada execução
- CI do PR #15 verde

## Task Commits

| Task | Commit | Description |
|------|--------|-------------|
| Plano | `34c9c33` | PLAN 02-04 |
| Tarefa 1 | `0cf715e` | C5 no catálogo e C6 no mapa |
| Tarefa 2 | `a1f8789` | Compose, override local, SeaweedFS, subir.sh |
| Tarefa 3 | `265e4aa` + `8b23d91` | fluxo.py, job e2e, README; subir.sh executável |
| Prova de vermelho | `a1a2095` / `0c21812` | Temporário e revert |
| /code-review | `8c94277` | 3 correções (abaixo) |

## Skill Audit

All required skills invoked ✓
- /security-review: nenhum achado. Verificados: auth de C5/C6, SQL parametrizado, segredos, portas, job e2e (`pull_request`, `contents: read`, sem `secrets.*`)
- /code-review: 3 achados, todos corrigidos

## Deviations from Plan

| Type | Count | Impact |
|------|-------|--------|
| Escopo no APPLY | 2 | Pequenos |
| Auto-fixed (code-review) | 3 | Correção de resolução de nomes; robustez |
| Deferred | 2 | Registrados em STATE |

**No APPLY:**
1. A API IAM embutida no S3 do SeaweedFS foi desligada (`-s3.iam=false`). O plano não previa; as identidades vêm só do arquivo gerado no script.
2. O `subir.sh` perdeu o bit de execução no git, porque o disco do WSL não o preserva. O primeiro CI deu `Permission denied`; corrigido com `git update-index --chmod=+x`.

**Auto-fixed (/code-review):**
- **Híbridos não resolviam:** o seed grava "Citrus ×limon", mas "Citrus × limon" virava "Citrus ×". C5 e C6 agora colam o sinal de híbrido ao epíteto ("×", "x" ou "X" isolado) como no seed.
- **C6 não usava o binômio:** um nome com autor ou variedade ("Caesalpinia echinata Lam.") não achava o par. O C6 agora procura o nome normalizado e o binômio dele; o seed tem pares com `var.`, que continuam funcionando.
- **Pool que não abre ficava vivo:** com o banco fora, cada requisição ao C5 ou ao C6 criava um pool que continuava tentando conectar. Agora o pool é fechado na falha (timeout de 5 s).

**Deferred:**
- A captura e a identificação têm o mesmo padrão de pool que não fecha quando o banco está fora: código anterior a este plano, fora do escopo. Corrigir quando houver motivo para mexer nesses módulos.
- Pytest local com o Compose de pé: os workers do Compose compartilham o banco e pegam as tarefas dos testes. Hoje o README manda pará-los antes. Separar o banco de teste (outro database, ou schema por execução) fica para quando incomodar.

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| `subir.sh: Permission denied` no CI | Bit de execução gravado no índice do git |
| 1 teste da captura e 1 da identificação falharam localmente com o stack de pé | Os workers do Compose pegavam as tarefas dos testes; com eles parados, tudo verde. Aviso no README e no STATE |

## Next Phase Readiness

**Ready:**
- Fase 3 parte de um Compose que já sobe captura e identificação. Os E1 e E3 destinados ao catálogo e ao mapa esperam na fila das saídas e são entregues quando `/eventos` existir neles.
- O C5 e o C6 já estão de pé; a Fase 3 amplia catálogo e mapa a partir daí.
- A PWA (Fase 3) pode apontar para `127.0.0.1:8001` e baixar as fotos por `127.0.0.1:8333`.

**Concerns:**
- O CONTRATOS ainda precisa da regra "consumidor ignora E1 de registro apagado" (pendência do 02-03).
- O limiar ainda não foi calibrado com o Pl@ntNet real (falta a chave).
- O GHCR da organização não publica pacotes: fora do CI, só o build local funciona.

**Blockers:** None

---
*Phase: 02-captura-identificacao, Plan: 04*
*Completed: 2026-12-10*
