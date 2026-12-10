---
phase: 02-captura-identificacao
plan: 03
subsystem: api
tags: [fastapi, postgres, skip-locked, outbox, asyncio, semaphore, httpx, plantnet]

requires:
  - phase: 02-02
    provides: C3 GET /interno/registros/{id}/foto, saída da captura entregando C4 e E3, E1 consumido em /eventos da captura
provides:
  - C4 POST /interno/tarefas (idempotente por registro) e /reprocessar
  - Workers asyncio de identificação (semáforo + orçamento diário) e de saída (E1 para captura, catálogo e mapa)
  - Consumo de E3 com lápide; adaptador Pl@ntNet atrás da interface Identificador; duplo plantnet-falso
  - Scripts do gabarito (gravar_respostas.py, calibrar.py)
affects: [02-04 compose (serviços api/workers/plantnet-falso da identificação), fase 3 catalogo e mapa (C5, C6, consumo de E1), fase 5 (carga com plantnet-falso)]

tech-stack:
  added: [psycopg-pool 3.3 (AsyncConnectionPool), httpx AsyncClient]
  patterns: [semáforo compartilhado por N workers num laço asyncio, orçamento por UPDATE atômico usados < limite, palpite guardado antes da resolução, lápide de registro apagado]

key-files:
  created:
    - modulos/identificacao/db/migracoes/{002_tarefas,003_palpite_e_apagados}.sql
    - modulos/identificacao/src/flora_identificacao/{banco,config,problemas,provedor,resolucao,interno,tarefas,eventos,saida,identificar,trabalhadores,limite,respostas_plantnet,plantnet_falso}.py
    - modulos/identificacao/tests/{apoio,duplos,test_tarefas,test_identificar,test_concorrencia,test_provedor,test_resolucao,test_eventos,test_saida,test_plantnet_falso,test_gabarito}.py
    - modulos/identificacao/gabarito/{gravar_respostas,calibrar}.py, gabarito/respostas/README.md
  modified:
    - modulos/identificacao/src/flora_identificacao/app.py, modulos/identificacao/pyproject.toml
    - modulos/identificacao/tests/{conftest,test_schema}.py
    - .env.example, README.md, uv.lock

key-decisions:
  - "Workers asyncio num laço só, semáforo compartilhado (SIMULTANEAS=10) + orçamento diário no banco (ORCAMENTO_DIA=450, dia UTC)"
  - "Foto por C3 antes de reservar orçamento: falha da captura não gasta cota"
  - "Abaixo do limiar: não consulta C5 e o nome não vira candidato"
  - "Palpite guardado na tarefa: falha de C5/C6 tenta de novo sem nova chamada paga"
  - "C4 idempotente em qualquer estado; reidentificar só pelo reprocessar"
  - "E3 grava lápide e apaga E1 não entregue do registro"
  - "Log do httpx silenciado: a api-key do Pl@ntNet vai na URL"

patterns-established:
  - "Trava tarefa antes de identificação e candidatos (worker e E3 na mesma ordem)"
  - "Configuração conferida antes de pegar a tarefa: falta de URL não queima tentativa nem cota"
  - "Exceções do provedor com `from None` e mensagem sem URL"

duration: ~2h30 (APPLY + reviews)
started: 2026-12-10T18:10:00-03:00
completed: 2026-12-10T20:30:00-03:00
description: "Identificação: fila C4 idempotente, N workers asyncio sob semáforo e orçamento chamando o Pl@ntNet, resolução C5/C6 com limiar, E1 por outbox, E3 com lápide, duplo plantnet-falso e scripts do gabarito"
type: Summary
about: "Flora Explorer JP"
---

# Phase 2 Plan 03: Identificação — Summary

**A captura cria a tarefa por C4. N workers asyncio pegam tarefas com `SKIP LOCKED`, pedem a foto por C3 e chamam o Pl@ntNet sob um semáforo compartilhado e um orçamento diário no banco. Depois resolvem a espécie (C5 exata, depois equivalentes por C6), aplicam o limiar e publicam E1 para captura, catálogo e mapa pela saída. E3 apaga os dados do registro e grava uma lápide.**

## Performance

| Metric | Value |
|--------|-------|
| Duration | ~2h30 (APPLY → reviews) |
| Tasks | 3 de 3 |
| Files | 43 alterados (código, testes, migrações, docs) |
| Testes | 102 da identificação |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: C4 idempotente e reprocessamento | Pass* | 202; o reenvio dá 200 e a mesma tarefa; reprocessar dá 200, 409 ou 404; 422 para corpo inválido; 401 sem token ou com token de sessão. *Mudado na revisão: depois da conclusão, o C4 devolve a mesma tarefa em vez de criar outra (ver Deviations) |
| AC-2: Limiar e resolução | Pass | Alta → identificado. Baixa → nao_identificado com nome. Sinônimo via C6 → identificado. Fora do catálogo → candidato. 404 → nao_identificado sem nome. Limiar gravado = configurado |
| AC-3: Falhas do provedor | Pass | 429 → depois da 00:00 UTC sem gastar tentativa. 500/timeout 3× → `rejeitada` e E1 `rejeitado`. C5 fora → reagenda e reaproveita o palpite. Retomada vencida conta tentativa |
| AC-4: Concorrência | Pass | 30 tarefas, 4 workers, semáforo 3, orçamento 20, 50–150 ms: pico 3, 20 chamadas, 10 tarefas para depois da 00:00, 20 identificações distintas |
| AC-5: E3 e saída | Pass | E3 apaga identificações, tarefa, candidatos e E1 pendente; repetido não muda nada; tipo desconhecido é ignorado; 401 sem token. Saída: 500 reagenda, 202 marca enviado; Bearer e envelope conferidos |
| AC-6: Duplo e gabarito | Pass | plantnet-falso responde os 7 cenários. `gravar_respostas.py` sem chave sai com 2. `calibrar.py` imprime a tabela e o limiar escolhido |

## Verification Results

- `ruff check` e `ruff format --check`: ok
- Migrações 002 e 003 aplicadas; reaplicar dá "nada a aplicar"
- `pytest modulos/identificacao`: 102 passed, verde em 3 rodadas seguidas
- curl: C4 202 → 200 com o mesmo `tarefa_id`; 401 sem token; reprocessar de tarefa pendente → 409
- CLI dos workers: para com SIGINT
- Prova de vermelho: `a6604f6` inverteu a asserção do pico e o CI falhou com `assert 3 > 3`; revertido em `09bb66f`
- CI do PR #14 verde

## Task Commits

| Task | Commit | Description |
|------|--------|-------------|
| Plano | `501f614` | PLAN 02-03 |
| Tarefa 1 | `2e316f4` | Migração 002, configuração, adaptador Pl@ntNet, resolução C5/C6 |
| Tarefa 2 | `44e0ddc` | C4, reprocessar, E3, workers, saída de E1 |
| Tarefa 3 | `5ebfa84` | Duplos, testes, scripts do gabarito, README |
| Prova de vermelho | `a6604f6` / `09bb66f` | Temporário e revert |
| /code-review | `8799856` | 5 correções (abaixo) |

## Skill Audit

All required skills invoked ✓
- /security-review: nenhum achado. Conferidos: auth das rotas internas, SQL parametrizado, chave do Pl@ntNet fora de logs e evidência, token interno só para os módulos internos
- /code-review: 5 achados, todos corrigidos

## Deviations from Plan

| Type | Count | Impact |
|------|-------|--------|
| Ordem/escopo no APPLY | 7 | Pequenos, sem mudança de contrato |
| Auto-fixed (code-review) | 5 | Robustez e economia de cota; C4 mais estrito que o AC-1 original |
| Deferred | 2 | Registrados em STATE |

**No APPLY:**
1. A foto é pedida por C3 antes de reservar o orçamento, para uma falha da captura não gastar cota.
2. Abaixo do limiar, o catálogo não é consultado e o nome não vira candidato.
3. `respostas_plantnet` fica no pacote, não em `tests/`, porque o `plantnet-falso` também usa. Os auxiliares dos testes ficam em `tests/apoio.py`.
4. CI sem mudança: os testes da identificação não precisam de variável nova.
5. E3 também desconta os candidatos do registro apagado.
6. `plantnet-falso` ganhou `/estatisticas` e `/estatisticas/zerar` (pico de simultâneas para a carga).
7. A terceira espera de `ESPERAS_S` (30 s) não é usada: com 3 tentativas, só as duas primeiras ocorrem.

**Auto-fixed (/code-review):**
- **Palpite guardado na tarefa** (migração 003, `tarefa.palpite`). Antes, uma falha de C5/C6 descartava o palpite e cada nova tentativa pagava outra chamada ao Pl@ntNet. Agora a nova tentativa só resolve de novo. A rejeição por catálogo tem motivo próprio (`MOTIVO_RESOLUCAO`).
- **Configuração conferida antes de pegar a tarefa** (INTERNO_TOKEN, CAPTURA/CATALOGO/MAPA_URL). Antes, uma URL ausente só aparecia depois da chamada paga e fazia a tarefa ser retomada até ser rejeitada. Um score do Pl@ntNet fora do formato vira `FalhaTemporaria`.
- **C4 idempotente em qualquer estado**: um reenvio depois da conclusão devolve a mesma tarefa (200). Antes, o reenvio da saída da captura gerava outra chamada e outro E1 com `evento_id` novo. **Isso substitui o item "nova tarefa depois de concluída" do AC-1**; reidentificar é só pelo `/reprocessar`.
- **E3 apaga o E1 ainda não entregue do registro e grava uma lápide** (`registro_apagado`, só o uuid). Um C4 que chega depois do E3 recebe `200 {tarefa_id: null}` e não cria tarefa. Antes, um E1 atrasado trazia de volta para catálogo e mapa um registro apagado.
- **E1 gravado para todo destino**: sem URL, a entrega reagenda até a URL existir. Antes, o E1 se perdia de vez.

**Deferred:**
- Um E1 já em entrega quando o E3 chega ainda pode chegar depois do E3 ao catálogo e ao mapa. Os consumidores (Fase 3) devem ignorar E1 de registro já apagado; vale levar ao CONTRATOS na Fase 3.
- Corrida estreita: um C4 entre a checagem da lápide e o INSERT, com o E3 no meio, cria uma tarefa. Ela termina `rejeitada` (C3 responde 404) sem gastar cota.

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| Porta 55432 ocupada por outro projeto (rampa-db) | Banco local em `DB_PORTA=55442`; o outro container não foi tocado |
| `uv run` em segundo plano ignorava SIGINT e travava a verificação | SIGINT direto no PID do python; tarefas paradas |
| `imagem (catalogo)` no CI: timeout ao baixar do Docker Hub | Job rodado de novo, verde (falha de infraestrutura) |

## Next Phase Readiness

**Ready:**
- 02-04 pode pôr no Compose a API da identificação (porta 8002), os workers (`python -m flora_identificacao.trabalhadores`) e o `plantnet-falso`
- A captura entrega C4 em `/interno/tarefas` e recebe E1 em `/eventos`

**Concerns:**
- Respostas reais do Pl@ntNet e a calibração do limiar dependem da chave do Lucas (`PLANTNET_CHAVE`); até lá, limiar 0,50
- C5 e C6 só existem na Fase 3: no Compose do 02-04, catálogo e mapa precisam de duplo ou de rota mínima, senão a configuração conferida no início faz os workers não pegarem tarefa

**Blockers:** None

---
*Phase: 02-captura-identificacao, Plan: 03*
*Completed: 2026-12-10*
