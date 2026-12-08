---
phase: 02-captura-identificacao
plan: 01
subsystem: api
tags: [fastapi, jwt, postgis, s3, seaweedfs, multipart]

requires:
  - phase: 01-fundacao
    provides: schema e papel captura_app, CHECKs de registro, CI por módulo, imagem por módulo
provides:
  - Sessão anônima emitida pelo servidor (C1, JWT HS256)
  - Envio de registro validado e idempotente (C2) com foto bruta em bucket S3 privado
  - Fila captura.fila_compressao preenchida na mesma operação do registro
  - Limite municipal de João Pessoa (IBGE 2507507) no banco
  - SeaweedFS no Compose e no CI; CODEOWNERS
affects: [02-02 workers de compressão, 02-03 identificação, 02-04 integração, fase 3 PWA]

tech-stack:
  added: [pyjwt, minio (cliente S3), psycopg-pool, chrislusf/seaweedfs:4.57]
  patterns:
    - "Config lida na primeira rota que precisa: /saude sobe sem banco, S3 nem segredo"
    - "Erros sempre em application/problem+json; dependência fora do ar = 503"
    - "Foto sobe antes da transação; na dúvida sobre o COMMIT, objeto órfão, nunca registro sem foto"
    - "Testes de API contra banco e S3 reais, com limpeza por autor (o envio comita)"

key-files:
  created:
    - modulos/captura/src/flora_captura/{sessao,registros,armazenamento,banco,config,formato,limite,problemas}.py
    - modulos/captura/db/migracoes/002_envio.sql
    - modulos/captura/db/migracoes/003_limite_municipal.sql
    - modulos/captura/db/gerar_limite.py
    - infra/s3/iniciar.sh
    - .github/CODEOWNERS
  modified:
    - docker-compose.yml
    - .github/workflows/ci.yml
    - .env.example
    - README.md

key-decisions:
  - "SeaweedFS no lugar do MinIO: imagens oficiais do MinIO deixaram de ser públicas (decisão do usuário, 2026-12-08)"
  - "Bucket criado pelo próprio container do S3 (shell administrativo local); sem serviço de init"
  - "Checkpoint de 1 aprovação em main adiado: travaria os merges da fase com prazo em 17/12"

duration: ~1 dia (08/12)
started: 2026-12-08T00:00:00-03:00
completed: 2026-12-08T23:00:00-03:00
description: "Captura recebe foto geolocalizada: sessão anônima JWT, envio validado e idempotente com foto bruta em bucket S3 privado (SeaweedFS) e tarefa na fila de compressão"
type: Summary
about: "Flora Explorer JP"
---

# Fase 2 Plano 01: Sessão anônima, envio de registro e S3 privado — Summary

**A captura emite sessão anônima (`POST /sessao`), aceita `POST /registros` com validação por bytes, tamanho, precisão, limite de JP e data, calcula a célula no PostGIS, guarda a foto bruta num bucket S3 privado e enfileira a compressão; `GET /registros/{id}` só para o autor, sem coordenada.**

## Performance

| Metric | Value |
|--------|-------|
| Duração | ~1 dia (08/12) |
| Tarefas | 3 de 3 automáticas concluídas; checkpoint adiado |
| PRs | #11 (WIP, mergeado), #12 (revisões e UNIFY) |
| Testes da captura | 96 (eram 13) |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Sessão anônima emitida pelo servidor | Pass | `test_sessao.py`: 201 e claims; 401 sem token, outro segredo, `alg=none`, vencido, papel inválido; `autor_id` do cliente ignorado; segredo de exemplo recusado |
| AC-2: Envio válido aceito, persistido e enfileirado | Pass | 4 formatos; célula conferida contra PostGIS; objeto no bucket; tarefa `pendente` |
| AC-3: Reenvio idempotente | Pass | 200 com o mesmo id; outro autor cria o seu; 4 reenvios simultâneos → 1 registro; perdedor da corrida não deixa foto órfã |
| AC-4: Recusas com motivo | Pass | 413 (12 MB + 1, corpo grande, corpo chunked), 415, 422 precisão/fora de JP/futuro/sem fuso/intervalo; problem+json; nada gravado |
| AC-5: Consulta só pelo autor, sem coordenada | Pass | sem lat/lon/precisão; 404 para outro autor; 401 sem token; bucket 403 anônimo |
| AC-6: Divergência do EXIF marcada | Pass | ~500 m → true; ~50 m e sem EXIF → false; EXIF pela metade → 422 |
| AC-7: Processo e CI | Parcial | CI verde com PostGIS + SeaweedFS (82 testes no PR #11); prova de vermelho no run 48160342680 (1 falhou, 84 passaram); CODEOWNERS criado. **1 aprovação em main: adiada** |

## Accomplishments

- Primeira API com regra de negócio do projeto, com as regras também no schema: precisão ≤ 100 m, `UNIQUE (autor_id, client_uuid)`, `motivo` ⇔ `rejeitado`, uma tarefa de compressão por registro.
- Foto e coordenada precisa sem saída pública: nenhuma resposta traz coordenada; bucket sem identidade anônima; chave de objeto gerada no servidor.
- API resiliente a dependência fora do ar: 503 em problem+json (a fila offline do aparelho reenvia), cliente S3 com prazo curto, S3 fora da transação.

## Task Commits

| Task | Commit | Type | Description |
|------|--------|------|-------------|
| Plano | `34f5e9a` | docs | 02-01-PLAN, STATE, ROADMAP, handoff arquivado |
| Tasks 1–3 | `cfa1b0f` | feat | S3, migrações 002/003, API C1/C2, testes, CODEOWNERS, README (PR #11) |
| Endurecimento | `99ce98a` | fix | Segredo de exemplo recusado (/security-review) |
| Prova de vermelho | `c9fc62c` + `aa81a4b` | test | Asserção de 415 invertida e revertida |
| Revisão | `50956a0` | fix | 8 achados do /code-review |

## Deviations from Plan

### Summary

| Type | Count | Impact |
|------|-------|--------|
| Troca de componente | 1 | SeaweedFS no lugar do MinIO; código só fala S3 |
| Auto-fixed (revisões) | 9 | Correções essenciais, sem aumento de escopo |
| Scope additions | 1 | Compose: captura do profile apps recebe banco, S3 e segredos (previsto para 02-04) |
| Deferred | 3 | Ver abaixo |

### Detalhes

1. **SeaweedFS em vez de MinIO** (Task 1). `minio/minio` e `minio/mc` dão `pull access denied` no Docker Hub. Usuário escolheu SeaweedFS 4.57. Variáveis `S3_*` em vez de `MINIO_*`; `infra/s3/iniciar.sh` gera a config S3 do ambiente e cria o bucket na subida (um `s3-init` separado travava: o master anuncia 127.0.0.1). No CI roda com `docker run` (precisa do script montado; `services:` não serve).
2. **Arquivos fora da lista do plano:** `banco.py` (pool), `limite.py` (corta corpo grande antes do multipart), `infra/s3/iniciar.sh`, `tests/fotos_teste.py`, `tests/test_falhas.py`.
3. **Achados do /code-review (PR #11), todos corrigidos em `50956a0` ou `99ce98a`:**
   - segredo de exemplo aceito → recusado;
   - corpo chunked grande virava 400 → 413 (`HTTPException` dentro do `receive`);
   - erro no COMMIT apagava a foto mesmo com registro gravado → só apaga se o registro com certeza não existe;
   - 500 em texto quando banco/S3/config caíam → 503 em problem+json;
   - Compose `apps` sem ambiente da captura → ambiente e `depends_on`;
   - upload ao S3 dentro da transação → antes dela, com prazo curto no cliente;
   - credencial S3 com aspas quebrava o JSON → recusada na subida;
   - upload com falha na resposta deixava órfão → remoção tentada;
   - AVIF com marca `mif1` aceito como HEIC → exige marca HEVC.
4. **/security-review:** nenhuma vulnerabilidade ≥ 8; dois itens abaixo do limite (segredo de exemplo, corrigido; portas internas do SeaweedFS, adiado).

### Deferred Items

- **1 aprovação obrigatória em `main`** (checkpoint do plano, QUESTIONARIO 1.2): adiado pelo usuário para não travar os merges da fase. Aplicar com `gh api -X PATCH .../branches/main/protection/required_pull_request_reviews -f required_approving_review_count=1 -F require_code_owner_reviews=true` quando o grupo assumir os PRs.
- **Portas internas do SeaweedFS** (9333, 8080, 8888) sem autenticação, alcançáveis por outros containers da rede do Compose: isolar no 02-04 (rede dedicada ou bind local).
- **Polígono do IBGE e a faixa de praia:** ponto na areia pode cair fora; se recusar registros legítimos na coleta de campo, buffer pequeno na consulta (`db/dados/LIMITE.md`).

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| Imagens oficiais do MinIO indisponíveis | Decisão do usuário: SeaweedFS |
| `weed shell` de outro container travava | Bucket criado dentro do container do S3, com repetição até o filer responder |
| `--import-mode=importlib` não põe `tests/` no `sys.path` | `conftest.py` insere a pasta |
| `conn.info.dsn` sem senha nos testes | Auxiliar `linha()` com a URL do conftest |

## Next Phase Readiness

**Ready:**
- Registro em `recebido` com foto bruta em `brutas/<id>` e tarefa `pendente` em `captura.fila_compressao`: entrada direta dos workers do 02-02.
- `registro.motivo` e `status` prontos para o consumo de E1 (02-02).
- Padrões de config preguiçosa, problem+json e testes contra dependências reais servem de modelo para `identificacao` (02-03).

**Concerns:**
- Prazo: janela da Fase 2 (06–09/12) termina amanhã; 02-02, 02-03 e 02-04 ainda por fazer.
- GHCR privado: `docker compose --profile apps` exige login no GHCR.
- Fotos de teste são só cabeçalhos; a compressão do 02-02 vai precisar de imagens decodificáveis.

**Blockers:** None

---
*Phase: 02-captura-identificacao, Plan: 01*
*Completed: 2026-12-08*
