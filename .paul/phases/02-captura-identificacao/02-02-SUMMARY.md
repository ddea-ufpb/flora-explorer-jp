---
phase: 02-captura-identificacao
plan: 02
subsystem: api
tags: [fastapi, postgres, skip-locked, outbox, pillow, pillow-heif, s3, presigned-url, httpx]

requires:
  - phase: 02-01
    provides: registro em recebido, foto bruta em brutas/<id>, tarefa pendente em fila_compressao; config preguiçosa, problem+json, S3 fora da transação
provides:
  - Workers de compressão concorrentes (JPEG 1600 px q80 sem EXIF) e de saída (outbox)
  - C3 GET /interno/registros/{id}/foto; E1 POST /eventos; GET /registros/{id} completo; DELETE /registros/{id} com E3
  - CLI python -m flora_captura.trabalhadores --compressao N --saida M
affects: [02-03 identificacao (consome C3, recebe C4, publica E1), 02-04 compose (serviço dos workers), catalogo e mapa (consomem E3), fase 5 (carga)]

tech-stack:
  added: [pillow 13, pillow-heif 1.9, httpx 0.29]
  patterns: [tomada com prazo + FOR UPDATE SKIP LOCKED, outbox na mesma transação, idempotência por evento_id, último ocorrido_em vence]

key-files:
  created:
    - modulos/captura/db/migracoes/004_processamento.sql
    - modulos/captura/src/flora_captura/{compressao,saida,trabalhadores,interno,eventos}.py
    - modulos/captura/tests/{imagens_teste,servidor_falso,test_compressao,test_saida,test_interno,test_eventos,test_apagar}.py
  modified:
    - modulos/captura/src/flora_captura/{registros,armazenamento,config,app,limite,problemas}.py
    - modulos/captura/tests/{conftest,test_schema}.py
    - .github/workflows/ci.yml, .env.example, README.md

key-decisions:
  - "Saída sem FK para registro: E3 e remoção de objeto sobrevivem ao registro apagado"
  - "URL assinada: endpoint público (S3_ENDPOINT_PUBLICO) para a PWA, interno para C3"
  - "E1 de registro ainda em recebido → 409 sem consumir o evento"

patterns-established:
  - "Toda transação que trava fila e registro trava a fila primeiro (evita deadlock)"
  - "Workers: nenhuma transação aberta durante S3, HTTP ou decodificação; confirmação confere que a tomada ainda é a dona (prazo)"

duration: ~1h30
started: 2026-12-08T18:25:00-03:00
completed: 2026-12-08T19:45:00-03:00
description: "Captura processa o registro: workers concorrentes comprimem sem EXIF, outbox entrega C4/E3, C3 e E1 prontos, autor consulta com foto assinada e apaga com E3"
type: Summary
about: "Flora Explorer JP"
---

# Phase 2 Plan 02: Captura processa o registro — Summary

**N workers comprimem a foto para JPEG 1600 px q80 sem EXIF com `SKIP LOCKED`, cada registro exatamente uma vez. A saída (outbox) entrega C4, E3 e as remoções no S3 pelo menos uma vez. C3 e E1 funcionam, e o autor consulta com `foto_url` assinada e apaga com E3.**

## Performance

| Metric | Value |
|--------|-------|
| Duration | ~1h30 (plano → reviews) |
| Tasks | 3 de 3 |
| Files | 30 alterados (+2431 / −56), código + testes + docs |
| Testes | 162 da captura (eram 96) |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Compressão remove EXIF e grava a versão final | Pass | 4 formatos. `getexif()` vazio e sem `icc_profile`, `comment` ou `xmp`. Orientação 6 aplicada (3000×2000 → 1067×1600). A bruta some depois da entrega da saída. C4 sai com o corpo exato do contrato |
| AC-2: Exatamente uma vez | Pass | 4 threads × 20 registros: 20 C4 e 20 chaves finais distintas. Tarefa de prazo vencido é retomada; tarefa no prazo não é |
| AC-3: Foto ilegível ou falha temporária | Pass | JPEG truncado, PNG de 400 MP e de 64 MP → `rejeitado` com motivo. S3 fora → 2 reagendamentos e rejeição na 3ª tentativa. Worker morto também conta tentativa |
| AC-4: Saída pelo menos uma vez | Pass | 500 → reagenda, 202 → `enviado`. Bearer conferido. Envelope E3 com o mesmo `evento_id` para todos os destinos. 2 workers × 10 itens = 10 requisições distintas |
| AC-5: C3 só para módulo interno | Pass | URL baixa a foto sem EXIF. 401 sem token, com token errado, com Basic e com token de sessão. 404 em `recebido` e para registro inexistente |
| AC-6: E1 idempotente | Pass | Os 3 resultados. Repetido não tem efeito. Mais antigo não sobrescreve. Tipo desconhecido é ignorado. 6 variantes inválidas → 422. Inexistente → 200. Sem token → 401 |
| AC-7: Consulta completa e remoção | Pass | GET traz `identificacao` e `foto_url`, sem coordenada. DELETE → 204, cascata e 2 E3. A saída apaga bruta e final. Outro autor, sem token ou segundo DELETE → 404 ou 401 |

## Verification Results

- `uv run ruff check modulos/captura infra` e `ruff format --check`: ok
- Migração 004 aplicada e reaplicada ("nada a aplicar")
- `pytest modulos/captura/tests`: 162 passed (3 rodadas seguidas verdes)
- Imagem `captura`: `/saude` responde, e Pillow, pillow-heif e os workers importam
- CLI dos workers: sobe e para com SIGINT (rc 0)
- CI do PR #13 verde (`192bf12`)
- Prova de vermelho: asserção "sem EXIF" invertida em `1f91b11` deixou o CI vermelho (4 falhas, 152 passaram); revertida em `99ff3f7`

## Task Commits

| Task | Commit | Description |
|------|--------|-------------|
| Plano | `18f4621` | PLAN 02-02 |
| Tarefas 1–3 | `f644a51` | Migração, workers, rotas, testes, CI, README |
| Prova de vermelho | `1f91b11` / `99ff3f7` | Temporário e revert |
| Ponto em aberto do APPLY | `a800f25` | E1 antes da compressão → 409 |
| /security-review | `fe54259` | Comentário JPEG descartado |
| /code-review | `192bf12` | 7 correções (abaixo) |

## Skill Audit

All required skills invoked ✓
- /security-review: sem achados ≥ 8. O item abaixo do limiar (comentário JPEG COM copiado) foi corrigido
- /code-review (high): 9 achados; 7 corrigidos, 2 registrados (abaixo)

## Deviations from Plan

| Type | Count | Impact |
|------|-------|--------|
| Scope additions | 2 | Pequenas e compatíveis com os contratos |
| Auto-fixed (reviews) | 9 | Robustez; nenhuma mudança de contrato |
| Deferred | 2 | Registrados em STATE |

**Scope additions:**
1. `GET /registros/{id}` traz também `motivo`, um campo além de C2, para o explorador ver por que o registro foi rejeitado (QUESTIONARIO 4.5). É compatível: só acrescenta.
2. E1 para registro ainda em `recebido` → 409 sem gravar `evento_recebido`, e o publicador reenvia. Sem isso, o CHECK de chave por estágio daria 503 para sempre.

**Auto-fixed (reviews):**
- DELETE trava a fila antes do registro, na mesma ordem dos workers. Sem isso, havia risco de deadlock entre o DELETE em cascata e a conclusão da compressão.
- C3 assina com o endpoint interno. Com `S3_ENDPOINT_PUBLICO` definido, a identificação receberia um host que não alcança.
- O limite de pixels é conferido no código. O filtro de warnings é global ao processo e não protegia os workers, que são threads.
- Retomar tarefa de prazo vencido conta tentativa. Antes, uma foto que derruba o decodificador seria retomada para sempre.
- `POST /eventos` tem limite de corpo de 64 KB, aplicado antes da checagem do token.
- E1 de registro rejeitado na compressão (sem foto final) é ignorado. Antes, dava 500 e reenvio eterno.
- 409 ganhou o título "Conflito".
- A foto comprimida não leva mais o comentário JPEG da original.

**Deferred (code-review, nit):**
- E3 não é gravado para destino sem URL configurada. O plano aceitou isso; no 02-04, configurar `CATALOGO_URL` e `MAPA_URL` antes de abrir para uso.
- A saída tenta para sempre, inclusive em 4xx permanente (espera máxima de 10 min). Isso segue a entrega pelo menos uma vez; um estado terminal `falhou` com alerta fica para quando houver painel de operação.

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| Worker da verificação da CLI ficou órfão em segundo plano e consumiu tarefas dos testes | Processo encerrado; suíte verde 3× seguidas |
| `POST /registros` responde 202 (não 201) | Teste ajustado ao contrato |

## Next Phase Readiness

**Ready:**
- 02-03 (identificação) pode consumir C3, receber C4 em `/interno/tarefas` e publicar E1 em `{CAPTURA_URL}/eventos` com `INTERNO_TOKEN`
- Padrão de outbox e de tomada com prazo reaproveitável pela identificação

**Concerns:**
- O `INTERNO_TOKEN` é único para todos os módulos: qualquer módulo pode se passar por outro. Decisão de arquitetura (CONTRATOS §1)
- Workers fora do Compose até o 02-04

**Blockers:** None

---
*Phase: 02-captura-identificacao, Plan: 02*
*Completed: 2026-12-08*
