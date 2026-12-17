---
description: "Flora Explorer JP — current position and accumulated context"
type: ProjectState
about: "Flora Explorer JP"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-12-02)

**Core value:** Moradores de João Pessoa descobrem e registram a flora da rua com o celular; os registros viram catálogo coletivo e mapa de incidência (nativas × exóticas/invasoras) útil para gestores ambientais.
**Current focus:** v0.1 — Phases 2 e 3 completas; Phase 5 completa (medição). Phase 4 fora da entrega de 17/12

## Current Position

Milestone: v0.1 Initial Release
Phase: 5 of 5 (Medição e fechamento) — Complete (1 of 1 plan)
Plan: 05-01 (medição) — completo, loop fechado
Status: Entrega de 17/12 pronta; implantação por um comando (demo e produção)
Last activity: 2026-12-17 — instalação, README de operação e DEFESA.md, fora do ciclo de planos, a pedido do usuário

Progress:
- Milestone: [████████░░] 80% (a Phase 4 foi adiada)
- Phase 2: [██████████] 100%
- Phase 3: [██████████] 100%
- Phase 5: [██████████] 100%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ✓        ✓     [Loop complete - 05-01]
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
- Fase 3 (QUESTIONARIO-FASE3, PR #19): catálogo, telas 5–6, esqueleto da PWA e Playwright = Lucas; mapa, telas 1–4 e 7 = Deivily; foto na mesma origem do app (nginx repassa `/<bucket>/` ao S3 com o `Host` original), sem domínio próprio; mapa da demo por carga sintética via E1/E3 (`dados.sintetico`), sem coleta de campo; k contado na célula inteira antes dos filtros; invasora só aparece na tela quando houver alguma; lápide do E3 sem prazo
- Fase 3 (PR #18): LIMIAR calibrado em 0,75 (precisão 94%, 16/17; cobertura 42%); resultado do calibrar.py reproduzido em 15/12
- 03-01: eventos do catálogo entram por fila própria e workers os aplicam; totais por consulta, sem contador; carga sintética e Locust ficam no 03-02
- 03-01 (revisão): falha passageira de evento tenta sem limite (E3 nunca é descartado); travar os pares antes de mudar a contribuição; datas de evento limitadas ao que o Python lê, até 2099 (mínimo revisto no 03-02). Repetir no mapa
- 15/12: Fase 4 fora da entrega de 17/12; a ordem é Fase 3 e depois a medição (Fase 5)
- 15/12: o usuário considera feitas as revisões do Deivily (respostas do PR #19 e CONTRATOS do PR #20)
- 03-02: k = 3 fixo dentro da materialized view, sem variável que o reduza; rotas do mapa públicas, sem token; 65% das ocorrências do GBIF (2.989 de 4.573) não têm espécie no catálogo e contam como "origem não informada"
- 03-03: token de sessão no IndexedDB, não no localStorage (o service worker precisa dele); nginx com lista de rotas permitidas; confirmação sem mapa; Playwright das telas 1–4 adiantado do 03-04
- 03-03: visual aprovado pelo usuário pelas imagens; teste no celular (AC-8) não feito, seguimos sem ele por decisão dele em 15/12
- 03-04: trava própria para a sessão; uma leitura recusada não troca a sessão da pessoa; só os tiles do OpenStreetMap levam Referer; e2e com a carga da demo e sem internet
- 05-01: medição só no stack `flora-medicao`, que recusa identificador que não seja o plantnet-falso; SeaweedFS reserva volumes para as fotos ao iniciar

- 17/12: `infra/implantar.sh demo|producao` instala só com Docker, construindo as imagens na máquina (GHCR fechado); produção = Caddy com HTTPS, Pl@ntNet real obrigatório, atraso de 24 h e sem dado sintético; um modo por pasta

### Deferred Issues
- Scripts de infra conectam como superusuário + SET ROLE; trocar por conexão direta `<m>_app` antes de banco persistente compartilhado (/security-review 01-02). A API da captura já conecta direto como `captura_app`
- 1 aprovação obrigatória em main + `require_code_owner_reviews` (QUESTIONARIO 1.2; checkpoint do 02-01, adiado)
- Polígono IBGE corta a faixa de praia: buffer na consulta se recusar registros legítimos
- Saída tenta para sempre, inclusive em 4xx; estado terminal + alerta quando houver painel de operação (/code-review 02-02)
- E1 já em entrega quando chega o E3 pode chegar depois dele: catálogo e mapa devem ignorar E1 de registro apagado (levar ao CONTRATOS na Fase 3) (/code-review 02-03)
- LIMIAR 0,75: amostra pequena e fotos talvez vistas no treino; rever com registros reais (PR #18)
- Pool de captura e identificação não fecha quando o banco está fora (corrigido só em catálogo/mapa) (/code-review 02-04)
- Pytest local divide o banco com os workers do Compose: banco de teste separado se incomodar (02-04)
- `test_concorrencia` do catálogo: 1 falha não explicada em 15/12, seguida de 122 rodadas limpas; guardar a saída se voltar
- Mapa: consulta contínua estima a hora de uma captura anônima; lotes diários resolveriam (decisão do grupo, /security-review 03-02)
- Mapa: leituras isoladas de cerca de 2 s só no encerramento do Locust (05-01); não isolado com outra ferramenta
- Celular real: o usuário informou em 17/12 que já foi testado; aparelho, navegador e resultados por tela não registrados
- Hospedagem: lista do que falta antes de abrir ao público em README, "Produção num servidor", passo 6

### Blockers/Concerns
- Prazo curto: 2026-12-17
- Demo: Pl@ntNet real configurado e testado nesta máquina em 17/12 (`PLANTNET_URL` só com o endereço base); não rodar `fluxo.py` nem Playwright com ele, que gastam cota
- Túnel da Cloudflare: em 15/12 os endereços não entraram no DNS (erro 1016); ter o USB como plano B na demo
- Máquina da demo: resolvida pelo usuário em 15/12 (casas dos alunos e laboratório). Hospedagem: a definir depois
- GHCR: a organização bloqueia pacotes públicos ("disabled by organization administrators"); depende do dono da org (QUESTIONARIO §0)

## Session Continuity

Last session: 2026-12-17
Stopped at: implantação e DEFESA.md prontos
Next action: o grupo preenche DEFESA.md (decisão, vídeo, teste de aceitação) e ensaia na máquina da defesa
Resume file: .paul/phases/05-medicao/05-01-SUMMARY.md
Resume context:
- main protegida: todo commit (inclusive PAUL) entra por PR com ci-ok verde; merge só com aprovação do usuário
- Branch: paul/deploy-demo-hospedagem
- Porta 55432 ocupada por outro projeto nesta máquina: exportar `DB_PORTA=55442` antes de compose/testes
- Stack inteiro, com `export ATRASO_PUBLICACAO_H=0`: `infra/e2e/subir.sh` + `uv run --package flora-captura python infra/e2e/fluxo.py`; parar os *-trabalhadores (captura, identificacao, catalogo, mapa) antes do pytest local
Git strategy: branch + PR (main protegida)

---
*STATE.md — Updated after every significant action*
