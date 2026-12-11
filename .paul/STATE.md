---
description: "Flora Explorer JP — current position and accumulated context"
type: ProjectState
about: "Flora Explorer JP"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-12-02)

**Core value:** Moradores de João Pessoa descobrem e registram a flora da rua com o celular; os registros viram catálogo coletivo e mapa de incidência (nativas × exóticas/invasoras) útil para gestores ambientais.
**Current focus:** v0.1 — Phase 2 completa; questionário da Fase 3 na main (PR #16), aguardando respostas

## Current Position

Milestone: v0.1 Initial Release
Phase: 2 of 5 (Captura + Identificação) — Complete (4 of 4 plans)
Plan: 02-04 complete (PR #15); next: Phase 3 (planejar 03-01)
Status: Loop closed, phase complete, ready for next PLAN
Last activity: 2026-12-10 — QUESTIONARIO-FASE3.md mergeado (PR #16); sessão pausada

Progress:
- Milestone: [████░░░░░░] 40%
- Phase 2: [██████████] 100%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ✓        ✓     [Loop complete - Phase 2 complete]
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
- Fase 2 (QUESTIONARIO, PR #7): captura = Deivily (`dbreno`), identificação = Lucas (`LucasGabrielFontes`); sessão anônima emitida pelo servidor (JWT HS256, `SESSAO_SEGREDO`); foto nunca pública; S3 privado com URL assinada 5 min; fila no Postgres (`SKIP LOCKED`), tarefa da identificação via `POST /interno/tarefas`; Pl@ntNet único provedor (500/dia, 20 simultâneas); limiar inicial 0,50; k ≥ 3 + `ATRASO_PUBLICACAO_H`
- Fase 2 dividida em 4 planos por módulo; PRs #8, #9 e #10 (CONTRATOS.md, especificações, gabarito) mergeados em 08/12
- 02-01: SeaweedFS 4.57 no lugar do MinIO (imagens oficiais do MinIO deixaram de ser públicas); bucket criado pelo próprio container; variáveis `S3_*`
- 02-01: config da API lida na primeira rota que precisa (/saude sem dependências); erros em problem+json, dependência fora = 503; foto sobe antes da transação
- 02-01: checkpoint de 1 aprovação em main adiado pelo usuário (não travar merges até 17/12)
- 02-02: compressão e entregas por outbox (`captura.saida`, sem FK); workers por CLI `python -m flora_captura.trabalhadores`; tomada com prazo + SKIP LOCKED; travar fila antes de registro
- 02-02: URL assinada pública (`S3_ENDPOINT_PUBLICO`) só para a PWA; C3 usa o endpoint interno; `INTERNO_TOKEN` único entre módulos
- 02-03: identificação com workers asyncio (um laço, semáforo compartilhado); foto por C3 antes de reservar orçamento; abaixo do limiar não consulta C5 nem vira candidato; log do httpx silenciado (api-key na URL)
- 02-04: C5/C6 reais no catálogo e no mapa (sobre os seeds) em vez de duplos; docker-compose.local.yml constrói flora-<m>:local (GHCR da org não publica); PLANTNET_URL padrão do Compose = plantnet-falso; SeaweedFS só com S3 exposto e IAM embutido desligado; job e2e exigido pelo ci-ok
- 02-03 (revisão): palpite guardado na tarefa (falha de C5/C6 não paga outra chamada); C4 idempotente em qualquer estado (reidentificar só por /reprocessar); E3 grava lápide e apaga E1 pendente; E1 gravado para todo destino, mesmo sem URL

### Deferred Issues
- Scripts de infra conectam como superusuário + SET ROLE; trocar por conexão direta `<m>_app` antes de banco persistente compartilhado (/security-review 01-02). A API da captura já conecta direto como `captura_app`
- 1 aprovação obrigatória em main + `require_code_owner_reviews` (QUESTIONARIO 1.2; checkpoint do 02-01, adiado)
- Polígono IBGE corta a faixa de praia: buffer na consulta se recusar registros legítimos
- Saída tenta para sempre, inclusive em 4xx; estado terminal + alerta quando houver painel de operação (/code-review 02-02)
- E1 já em entrega quando chega o E3 pode chegar depois dele: catálogo e mapa devem ignorar E1 de registro apagado (levar ao CONTRATOS na Fase 3) (/code-review 02-03)
- Calibrar LIMIAR com respostas reais do Pl@ntNet (precisa de PLANTNET_CHAVE do Lucas)
- Pool de captura e identificação não fecha quando o banco está fora (corrigido só em catálogo/mapa) (/code-review 02-04)
- Pytest local divide o banco com os workers do Compose: banco de teste separado se incomodar (02-04)

### Blockers/Concerns
- Prazo curto: 2026-12-17
- Janela da Fase 2 (06–09/12) termina em 09/12 com 2 planos pendentes
- GHCR: a organização bloqueia pacotes públicos ("disabled by organization administrators"); depende do dono da org (QUESTIONARIO §0)

## Session Continuity

Last session: 2026-12-10
Stopped at: PR #15 e PR #16 (QUESTIONARIO-FASE3.md) mergeados; aguardando respostas dos alunos (prazo proposto 11/12, 12h)
Next action: conferir respostas do QUESTIONARIO-FASE3.md na main, depois /paul:plan para a Phase 3 (03-01 catálogo)
Resume file: .paul/HANDOFF-2026-12-10.md
Resume context:
- main protegida: todo commit (inclusive PAUL) entra por PR com ci-ok verde; merge só com aprovação do usuário
- Sem resposta até o prazo: planejar com as sugestões padrão do questionário
- Porta 55432 ocupada por outro projeto nesta máquina: exportar `DB_PORTA=55442` antes de compose/testes
- Stack inteiro: `infra/e2e/subir.sh` + `uv run --package flora-captura python infra/e2e/fluxo.py`; parar os *-trabalhadores antes do pytest local
Git strategy: branch + PR (main protegida)

---
*STATE.md — Updated after every significant action*
