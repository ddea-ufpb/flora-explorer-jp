# Flora Explorer JP

Exploração urbana com propósito: fotografar a flora de João Pessoa, identificar a espécie e
transformar o resultado em catálogo coletivo e mapa de incidência.

> **Status:** Fase 1 (Fundação) em andamento. Já existem os quatro módulos FastAPI (só a rota
> `GET /saude`), o CI por módulo, o banco Postgres/PostGIS com schema e papel por módulo, restrições
> de dados no DDL e os seeds do Trabalho 2 carregados, e o deploy: uma imagem por módulo no GHCR,
> publicada só com o CI verde em `main`. O planejamento fica em [`.paul/`](.paul/ROADMAP.md).
>
> **Antes da próxima sessão:** responder o [`QUESTIONARIO.md`](QUESTIONARIO.md) (decisões das fases 2 a 5).
>
> **Disciplina:** DINF00071 — Desenvolvimento Dirigido por Especificação com Agentes · CI/UFPB · 2026.2

---

## O problema

A cidade tem uma flora que quem mora nela não enxerga: a pessoa passa todo dia pela mesma árvore e
não sabe o nome dela, nem se é nativa, nem se é uma espécie invasora tomando o lugar de outra. Do
outro lado, quem gere o verde urbano não tem levantamento atualizado — o inventário, quando existe,
é caro, pontual e envelhece rápido.

Há gente com celular na rua todo dia passando por essa informação. Ninguém está coletando.

## O que o sistema faz

O explorador fotografa uma planta, o sistema identifica a espécie com apoio de um modelo de visão,
o registro entra num catálogo pessoal e coletivo, e o conjunto vira um mapa de incidência que
distingue nativas de exóticas e invasoras. A gamificação existe para sustentar a coleta ao longo do
tempo — sem ela, a base morre na terceira semana.

## Quem usa

| Papel | O que precisa |
|---|---|
| Explorador (morador, estudante) | Descobrir o que tem na rua dele e ter motivo para voltar amanhã |
| Gestor ambiental / pesquisador | Ver onde há concentração de invasoras e como isso muda no tempo |
| Escola | Usar a coleta como atividade de campo |

## Fora de escopo (preliminar — o grupo fecha e justifica)

- Identificação de fauna: outro problema, outro modelo.
- Treinar um classificador botânico próprio: o sistema usa um identificador, não o produz.
- Laudo técnico ou valor legal da identificação: o resultado é indicativo e assumido como tal.
- Rede social completa: perfis, seguir, comentar.

## Módulos

Um repositório, quatro módulos independentes. Cada módulo tem persistência, API, componente
concorrente, desempenho medido e testes — os cinco, sozinho.

| # | Módulo | Responsável | O que faz |
|---|---|---|---|
| 1 | `captura` | Deivily Breno | Recebe foto geolocalizada, valida, comprime, enfileira e persiste o registro |
| 2 | `identificacao` | Lucas Gabriel | Consulta o identificador, aplica limiar de confiança e guarda o resultado com a evidência |
| 3 | `catalogo` | Lucas Gabriel | Catálogo pessoal e coletivo, missões, pontuação e progressão |
| 4 | `mapa` | Deivily Breno | Consultas geoespaciais, incidência por espécie e painel do gestor |

**Contrato principal:** o registro de observação — foto, coordenada, espécie sugerida e confiança.
Captura publica; identificação enriquece; catálogo e mapa leem. Os contratos entre módulos (HTTP
C1–C9, eventos E1 e E3) e o duplo de cada um estão em [`CONTRATOS.md`](CONTRATOS.md).

**Confiança não é detalhe:** abaixo do limiar, o registro entra como *não identificado* e continua
valendo como ocorrência. Dizer a espécie errada com segurança é pior do que não dizer.

## Dados e privacidade

A foto é tirada na rua e **pode capturar o que não deveria**: fachada, janela, quintal de terceiro,
pessoa passando. A coordenada exata de um registro é, na prática, um endereço. Decisões do grupo
([`QUESTIONARIO.md`](QUESTIONARIO.md), seção 2):

- A camada pública mostra o registro agregado em célula de 250 m, não o ponto exato, e só com
  k ≥ 3 registros de autores diferentes e um atraso de publicação (`ATRASO_PUBLICACAO_H`, 24 h).
- Coordenada precisa fica restrita a quem tem papel de gestão ou pesquisa.
- A foto do usuário **nunca é pública**: só o autor e gestão/pesquisa a veem, por URL assinada de
  5 minutos. Fica num bucket S3 privado, comprimida e sem EXIF; a original é descartada.
- Antes da primeira captura, aviso com aceite: a foto vai ao Pl@ntNet, a localização não.
- Na fatia mínima, a sessão é anônima, emitida pelo servidor; login (Google) e consentimento do
  responsável para menores entram na Fase 4.

**Dados:** gerados pelos usuários, com enriquecimento opcional de base botânica pública.

## Dados de referência (Trabalho 2)

Cada módulo coletou uma fonte pública, enriqueceu com um modelo local e entrega um seed para o próprio banco.
Detalhes, medições e limites no relatório de cada módulo.

| Módulo | Fonte | O que entrega | Relatório |
|---|---|---|---|
| `catalogo` | Flora e Funga do Brasil (REFLORA), espécies com ocorrência na PB | `especie_catalogo` (nome aceito, nome popular, família, bioma, origem) e a tabela proposta `especie_nome_popular` (nome popular → espécie) | [`modulos/catalogo/enriquecimento/RELATORIO.md`](modulos/catalogo/enriquecimento/RELATORIO.md) |
| `mapa` | GBIF, ocorrências georreferenciadas de plantas em João Pessoa | `ocorrencia_referencia` (4.573 ocorrências em células de 250 m) e `especie_equivalencia` (nomes que são a mesma espécie) | [`modulos/mapa/enriquecimento/RELATORIO.md`](modulos/mapa/enriquecimento/RELATORIO.md) |

## Estrutura do repositório

```
flora-explorer-jp/
├── README.md              # este arquivo — brief do projeto
├── CONTRATOS.md           # FI-02: módulos, contratos HTTP e eventos entre eles, duplo de cada um
├── QUESTIONARIO.md        # decisões do grupo para as fases 2 a 5 (respondido)
├── especificacoes/        # Trabalho 1 de cada integrante: telas, ADRs, requisitos, FI-01
├── pyproject.toml         # workspace uv (membros = os quatro módulos), ruff, deps de dev
├── uv.lock                # lock único do workspace (o CI exige que esteja atualizado)
├── .paul/                 # PROJECT, ROADMAP, STATE e planos por fase (PAUL)
├── .github/workflows/     # ci.yml: lint, testes com PostGIS (e S3 na captura), imagens e GHCR
├── .github/CODEOWNERS     # responsável de cada módulo revisa o que mexe nele
├── docker-compose.yml     # Postgres 17 + PostGIS 3.5, S3 (SeaweedFS); APIs no profile apps
├── .dockerignore          # contexto da imagem: só pyproject, uv.lock e código dos módulos
├── .env.example           # variáveis de ambiente (copiar para .env)
├── infra/db/              # init de schemas/papéis, migrar.py, carregar_seeds.py, _conexao.py
├── infra/docker/          # Dockerfile único (ARG MODULO): uma imagem por módulo
├── infra/s3/              # subida do SeaweedFS: identidade da captura e bucket privado
├── infra/e2e/, infra/demo/  # fluxo ponta a ponta; carga sintética e túnel HTTPS da demo
├── infra/medicao/       # stack isolado e cenários da medição de desempenho
├── pwa/                   # app React e o nginx que serve app, APIs e fotos no mesmo endereço
├── modulos/
│   ├── captura/        pyproject.toml  src/flora_captura/  db/{migracoes,dados}/  tests/
│   ├── identificacao/  pyproject.toml  src/flora_identificacao/  db/migracoes/  gabarito/  tests/
│   ├── catalogo/       pyproject.toml  src/flora_catalogo/  db/migracoes/  tests/  FONTE.md  coleta/  enriquecimento/
│   └── mapa/           pyproject.toml  src/flora_mapa/  db/migracoes/  tests/  FONTE.md  coleta/  enriquecimento/
└── .gitignore             # .claude/ fora do versionamento
```

Cada módulo é um pacote Python próprio (`flora-<módulo>`) com app FastAPI. Nenhum módulo importa
código de outro: a comunicação entre eles passa pelos contratos.

Em `catalogo` e `mapa`: `coleta/` tem o coletor, o bruto datado, o corpus, os descartes e as regras de
normalização. `enriquecimento/` tem o enriquecedor com modelo local, as especificações, o gabarito, as
execuções medidas, o `dados.jsonl`, o `ESQUEMA.md`, o script de carga com os seeds e o relatório.

## Como rodar

Requer [uv](https://docs.astral.sh/uv/) e Python 3.12.

```bash
uv sync --all-packages                                    # instala o workspace e os quatro módulos
uv run --package flora-mapa pytest modulos/mapa/tests     # testes de um módulo
uv run pytest                                             # testes de todos os módulos
uv run ruff check . && uv run ruff format --check .       # lint e formatação
uv run --package flora-mapa fastapi dev modulos/mapa/src/flora_mapa/app.py   # sobe a API (GET /saude)
```

Troque `mapa` por `captura`, `identificacao` ou `catalogo`. Os testes de schema precisam do banco
(seção abaixo). O CI (`.github/workflows/ci.yml`) roda lint, formatação, migrações, seeds e testes
para cada módulo, mais o lint de `infra/`, os testes da PWA (job `pwa`), a construção das imagens com
teste de `/saude` e o fluxo ponta a ponta no Compose, com a PWA num navegador (job `e2e`); o job `ci-ok` só fica verde se tudo
passar.

### Fluxo ponta a ponta no Compose

Sobe tudo a partir do código local e faz o papel da PWA: sessão, envio de uma foto com GPS no
EXIF, compressão sem EXIF, identificação pelo `plantnet-falso` com a espécie resolvida no catálogo
real (C5), resultado de volta na captura, no catálogo e no mapa (E1) e remoção (E3).

```bash
cp .env.example .env    # e troque os valores troque-me (o CI gera aleatórios)
export ATRASO_PUBLICACAO_H=0    # só para o teste: publica no mapa na hora, em vez de em 24 h
infra/e2e/subir.sh      # banco, S3, migrações, seeds e os 12 serviços (--limpar apaga os volumes antes)
uv run --package flora-captura python infra/e2e/fluxo.py
```

Saída esperada: `identificado como 1613 (0.87)`, a foto sem EXIF, o E1 entregue aos três módulos, a
espécie no catálogo pessoal, a célula do mapa escondida com um autor e visível com três, e o E3
aplicado na identificação, no catálogo e no mapa.
O script imprime as latências do envio até o resultado e do DELETE até a remoção.

Os testes dos módulos usam o mesmo banco e esvaziam as filas. Antes de rodar `pytest` com o
Compose de pé, pare os workers, que senão pegam as tarefas dos testes:
`docker compose -f docker-compose.yml -f docker-compose.local.yml stop captura-trabalhadores identificacao-trabalhadores catalogo-trabalhadores mapa-trabalhadores`.

| Serviço | Porta no host | Papel |
|---|---|---|
| `pwa` | `PORTA_PWA`, 8080 | app, APIs e fotos num endereço só |
| `captura`, `identificacao`, `catalogo`, `mapa` | 8001–8004 | APIs |
| `captura-trabalhadores` | — | compressão e saída (C4, E3, remoção de fotos) |
| `identificacao-trabalhadores` | — | Pl@ntNet sob semáforo e orçamento, saída de E1 |
| `catalogo-trabalhadores` | — | aplicam E1 e E3 ao catálogo |
| `mapa-trabalhadores` | — | E1 e E3, recálculo do agregado por célula e cópia das espécies (C8) |
| `plantnet-falso` | — | duplo do Pl@ntNet (`PLANTNET_FALSO_CENARIO`, padrão `alta`) |
| `db`, `s3` | `DB_PORTA`, 8333 | Postgres/PostGIS e SeaweedFS (só o S3 aceita conexão de outros containers) |

Para usar o Pl@ntNet real, defina `PLANTNET_URL=https://my-api.plantnet.org` e `PLANTNET_CHAVE`
no `.env` (nunca em arquivo versionado). Cada foto gasta uma chamada da cota de 500 por dia.

**Dados de demonstração.** O mapa só mostra células com 3 ou mais autores. Para a demo, um script
manda registros sintéticos, marcados como tal, ao catálogo e ao mapa, e depois os apaga:

```bash
DEMO_CARGA_SINTETICA=1 uv run --package flora-captura python infra/demo/carga.py
DEMO_CARGA_SINTETICA=1 uv run --package flora-captura python infra/demo/carga.py --apagar
```

Uma rodada apagada não volta: para carregar de novo, use outro `--rodada`.

**Desempenho.** Medição oficial de 17/12, com 20 usuários (QUESTIONARIO 8.2). Cada relatório traz o
componente concorrente sob carga, as condições, os limites e como repetir:

| Módulo | Resultado (p95) | Alvo | Relatório |
|---|---|---|---|
| `captura` | envio em 19 ms; foto comprimida em 1 s | < 2 s no envio | [MEDICAO](modulos/captura/MEDICAO.md) |
| `identificacao` | 3,6 s da fila ao resultado, com o provedor simulado | sem alvo fixo | [MEDICAO](modulos/identificacao/MEDICAO.md) |
| `catalogo` | leituras em 5 ms | < 300 ms | [MEDICAO](modulos/catalogo/MEDICAO.md) |
| `mapa` | leituras em até 160 ms, com recálculo | < 300 ms | [MEDICAO](modulos/mapa/MEDICAO.md) |

A carga roda num stack à parte ([`infra/medicao/medir.py`](infra/medicao/medir.py)), que recusa começar
se a identificação não usar o `plantnet-falso`. Os dados brutos estão em `infra/medicao/resultados/`.

### PWA (Fase 3)

Com o Compose de pé, abra <http://127.0.0.1:8080> (não `localhost`: a assinatura da foto inclui o
endereço). São 7 telas: aviso, câmera, confirmação, resultado, Meu catálogo (minhas espécies e todas da
cidade), espécie e mapa. Visual e componentes: [`pwa/DESIGN.md`](pwa/DESIGN.md).

O mapa só mostra lugares com 3 ou mais autores. Num banco vazio, carregue os dados de demonstração antes
de abrir o mapa ou rodar o Playwright; as telas avisam que eles estão ali:

```bash
DEMO_CARGA_SINTETICA=1 uv run --package flora-captura python infra/demo/carga.py
```

Rode `infra/e2e/fluxo.py` antes do Playwright, que envia registros. O fundo do mapa vem do
OpenStreetMap e precisa de internet; sem ela, as marcas e a lista continuam funcionando.

```bash
cd pwa && npm ci
npm run dev                                  # recarrega ao editar; APIs e fotos vêm do Compose
npm run lint && npm run tipos && npm test    # o que o job pwa do CI roda, além do build
npx playwright install chromium && npm run e2e    # navegador com câmera falsa, contra o Compose
```

**Fila offline.** A foto e o local ficam no IndexedDB até o servidor confirmar o recebimento. No Chrome
Android, o envio sai com o app fechado (Background Sync); no Safari iOS, quando o app é aberto.

**No celular.** Câmera e GPS exigem HTTPS. `infra/demo/tunel.sh` abre um túnel temporário, mostra o
endereço com um QR code e fecha tudo com Ctrl+C. Enquanto está aberto, quem tiver o endereço acessa o
app nesta máquina.

### API da captura (Fase 2)

Primeira API com regra de negócio. Contratos C1, C2, C3 e E1 de [`CONTRATOS.md`](CONTRATOS.md):

| Rota | O que faz |
|---|---|
| `POST /sessao` | Sessão anônima: o servidor gera o `autor_id` e devolve um token JWT (HS256, 30 dias) |
| `POST /registros` | Foto + coordenada do navegador. Formato pelos bytes (JPEG, PNG, WebP, HEIC), até 12 MB, precisão ≤ 100 m, dentro do limite IBGE de João Pessoa, data não futura. Guarda a foto bruta no bucket privado, calcula a `celula_publica` no PostGIS e enfileira a compressão. `202`; reenvio com o mesmo `client_uuid` devolve `200` e o mesmo registro |
| `GET /registros/{id}` | Só o autor; sem latitude, longitude nem precisão na resposta. Traz `identificacao` (resultado, espécie, confiança), `motivo` quando rejeitado e `foto_url` assinada por 5 min da foto comprimida. Registro de outro autor dá `404` |
| `DELETE /registros/{id}` | Só o autor. Apaga registro, coordenada, resultado e fotos e avisa os outros módulos (E3 `registro.apagado`). `204` |
| `GET /interno/registros/{id}/foto` | C3, só com `INTERNO_TOKEN`: URL assinada de 5 min da foto final, para a identificação |
| `POST /eventos` | Só com `INTERNO_TOKEN`: consome E1 `identificacao.concluida` (idempotente por `evento_id`; vale o `ocorrido_em` mais novo) |

Erros em `application/problem+json`.

**Workers.** A compressão é o componente concorrente da captura: N workers pegam tarefas de
`captura.fila_compressao` com `FOR UPDATE SKIP LOCKED`, geram JPEG de lado maior 1600 px e
qualidade 80 **sem EXIF** (sem GPS), gravam em `registros/<aaaa>/<mm>/<id>.jpg` e descartam a
bruta. Tarefa presa por um worker que morreu volta à fila depois de 120 s; foto ilegível ou
grande demais vira `rejeitado` com motivo; falha temporária tenta 3 vezes. Tudo o que sai para
outro módulo (tarefa C4, evento E3) ou para o S3 (remoção de foto) é gravado na tabela
`captura.saida` na mesma transação da mudança e entregue pelos workers de saída, com nova
tentativa em espera crescente (pelo menos uma vez).

```bash
docker compose up -d db s3 --wait                 # Postgres + S3 (SeaweedFS, bucket criado na subida)
uv run python infra/db/migrar.py --modulo captura
set -a; . ./.env; set +a                          # SESSAO_SEGREDO, DB_SENHA_CAPTURA, S3_* etc.
uv run --package flora-captura fastapi dev modulos/captura/src/flora_captura/app.py --port 8001
curl -X POST localhost:8001/sessao                # copie o token para enviar registros
# em outro terminal, com o mesmo .env:
uv run --package flora-captura python -m flora_captura.trabalhadores --compressao 4 --saida 1
```

No `.env`: `INTERNO_TOKEN` (igual em todos os módulos), `IDENTIFICACAO_URL` (destino de C4),
`CATALOGO_URL` e `MAPA_URL` (destinos de E3; vazio = módulo não avisado) e, opcional,
`S3_ENDPOINT_PUBLICO` (host do S3 que o navegador alcança, usado na URL assinada).

O S3 é o SeaweedFS (`chrislusf/seaweedfs`), não o MinIO previsto no questionário: as imagens
oficiais do MinIO deixaram de ser públicas. A API fala S3, então trocar de servidor não muda o
código.

### API da identificação (Fase 2)

Recebe tarefas da captura, consulta o Pl@ntNet e publica o resultado. Contratos C4, E1 e E3 de
[`CONTRATOS.md`](CONTRATOS.md); consome C3 (captura), C5 (catálogo) e C6 (mapa). Todas as rotas
exigem `INTERNO_TOKEN`:

| Rota | O que faz |
|---|---|
| `POST /interno/tarefas` | C4: `202 {tarefa_id}`; o mesmo `registro_id` com tarefa (aberta ou concluída) devolve `200` e a mais recente; registro já apagado por E3 devolve `200 {tarefa_id: null}` sem criar tarefa |
| `POST /interno/tarefas/{registro_id}/reprocessar` | Reabre a tarefa `rejeitada` do registro (`409` se não estiver rejeitada, `404` se não existir) |
| `POST /eventos` | Consome E3 `registro.apagado`: apaga identificações, evidência, tarefa e E1 ainda não entregue do registro (idempotente) |

**Workers.** A identificação é o componente concorrente do módulo: N workers assíncronos pegam
tarefas com `FOR UPDATE SKIP LOCKED`, pedem a foto à captura (C3), chamam o Pl@ntNet e resolvem a
espécie (binômio exato por C5; senão os equivalentes de C6). Dois limites protegem a cota de uma
conta só (500/dia, 20 simultâneas): um semáforo de `SIMULTANEAS` chamadas (10) e um orçamento de
`ORCAMENTO_DIA` (450) por dia UTC, reservado no banco antes de cada chamada. `identificado` só com
espécie no catálogo e confiança ≥ `LIMIAR` (0,75, calibrado com o gabarito). 429 e orçamento esgotado esperam a 00:00 UTC
sem gastar tentativa; 404 vira `nao_identificado`; timeout (10 s) e 5xx tentam 3 vezes e depois
`rejeitado`. O palpite fica guardado na tarefa: se o catálogo ou o mapa falhar, a nova tentativa só
resolve de novo, sem outra chamada ao Pl@ntNet. O resultado (E1) vai para captura, catálogo e mapa pela tabela `identificacao.saida`.

```bash
uv run python infra/db/migrar.py --modulo identificacao
set -a; . ./.env; set +a                          # DB_SENHA_IDENTIFICACAO, INTERNO_TOKEN, *_URL
uv run --package flora-identificacao fastapi dev modulos/identificacao/src/flora_identificacao/app.py --port 8002
# em outro terminal, com o mesmo .env (precisa de PLANTNET_CHAVE):
uv run --package flora-identificacao python -m flora_identificacao.trabalhadores --identificacao 4 --saida 1
```

No `.env`: `PLANTNET_CHAVE` (**só no `.env` ou nos secrets do GitHub; o repositório é público**),
`CAPTURA_URL`, `CATALOGO_URL`, `MAPA_URL`, `LIMIAR`, `ORCAMENTO_DIA` e `SIMULTANEAS`. Para testes
de integração e carga sem gastar cota, `PLANTNET_URL` aponta para o duplo `plantnet-falso`
(`uvicorn flora_identificacao.plantnet_falso:app`), que responde no formato do Pl@ntNet com
latência configurável (`PLANTNET_FALSO_LATENCIA_MS=min,max`) e expõe o pico de chamadas
simultâneas em `/estatisticas`.

**Gabarito.** Quem tem a chave grava as respostas reais das 40 fotos e calibra o limiar:
`gabarito/gravar_respostas.py` e depois `gabarito/calibrar.py` (detalhes em
[`gabarito/respostas/README.md`](modulos/identificacao/gabarito/respostas/README.md)). Até lá, os
testes usam respostas sintéticas com a mesma estrutura.

### API do catálogo (Fase 3)

Catálogo pessoal e coletivo. Contratos C5, C8, C10, E1 e E3 de [`CONTRATOS.md`](CONTRATOS.md):

| Rota | O que faz |
|---|---|
| `GET /catalogo/meu` | Espécies do próprio explorador, com registros e primeira descoberta, e a contagem de plantas sem espécie. Filtro `?origem=` |
| `GET /catalogo/coletivo` | Espécies encontradas por todos, com registros, exploradores e a divisão por origem. Sem autor, data nem lugar |
| `GET /catalogo/especies/{id}` | Dados do REFLORA e quantas vezes a espécie foi registrada |
| `POST /eventos` | Só com `INTERNO_TOKEN`: põe E1 e E3 na fila (`202`; repetido, `200`) |
| `GET /interno/especies/resolver` | C5, para a identificação |
| `GET /interno/especies` | C8, para o mapa |

As três primeiras exigem o token de sessão (C1).

**Workers.** São o componente concorrente do catálogo: N threads pegam eventos da tabela
`catalogo.evento` com `FOR UPDATE SKIP LOCKED` e aplicam cada um numa transação, com travas
consultivas por registro e por par (explorador, espécie). A primeira descoberta é única no banco, e
os totais saem por consulta, sem contador. Falha passageira volta à fila sem limite de
tentativas, com espera de até 5 min; a espécie fora do catálogo vai direto para `falhou`. Um evento preso por um worker que morreu volta à
fila depois de 60 s. O E3 deixa uma lápide: um E1 atrasado não traz o registro de volta.

```bash
uv run python infra/db/migrar.py --modulo catalogo
set -a; . ./.env; set +a                          # DB_SENHA_CATALOGO, INTERNO_TOKEN, SESSAO_SEGREDO
uv run --package flora-catalogo fastapi dev modulos/catalogo/src/flora_catalogo/app.py --port 8003
uv run --package flora-catalogo python -m flora_catalogo.trabalhadores --eventos 2
```

### API do mapa (Fase 3)

Mapa público por célula de 250 m. Contratos C6, C8, C11, E1 e E3 de [`CONTRATOS.md`](CONTRATOS.md):

| Rota | O que faz |
|---|---|
| `GET /mapa/celulas` | Registros dos exploradores por célula, em GeoJSON. Só células com 3 ou mais autores e registros com mais de `ATRASO_PUBLICACAO_H` horas |
| `GET /mapa/referencia` | Ocorrências do GBIF por célula, no mesmo formato, com a atribuição |
| `POST /eventos` | Só com `INTERNO_TOKEN`: põe E1 e E3 na fila |
| `GET /interno/equivalencias` | C6, para a identificação |

As duas primeiras são públicas e aceitam `bbox`, `origem` e `especie_id`. Das 4.573 ocorrências do
GBIF, 2.989 são de espécies fora do catálogo da PB e aparecem sem origem (`sem_origem`).

**Workers.** O componente concorrente do mapa refaz a materialized view `agregado_celula` com
`REFRESH MATERIALIZED VIEW CONCURRENTLY`, a cada 60 s ou logo depois de um evento, sem bloquear as
leituras. O mínimo de 3 autores e o atraso são aplicados dentro da view: célula abaixo do mínimo não
chega à tabela que a rota lê, e nenhuma variável reduz o mínimo. Os mesmos workers aplicam E1 e E3 e
copiam as espécies do catálogo a cada hora.

```bash
uv run python infra/db/migrar.py --modulo mapa
set -a; . ./.env; set +a                          # DB_SENHA_MAPA, INTERNO_TOKEN, CATALOGO_URL
uv run --package flora-mapa fastapi dev modulos/mapa/src/flora_mapa/app.py --port 8004
uv run --package flora-mapa python -m flora_mapa.trabalhadores --eventos 2
```

### Banco de dados local

Postgres 17 + PostGIS 3.5 no Docker Compose, com um schema e um papel de login por módulo
(`captura_app`, `identificacao_app`, `catalogo_app`, `mapa_app`); cada papel só enxerga o
próprio schema.

```bash
cp .env.example .env                              # senhas de desenvolvimento; .env não vai para o git
docker compose up -d db --wait                    # se a porta 5432 estiver ocupada, troque DB_PORTA no .env
uv run python infra/db/migrar.py                  # aplica modulos/<m>/db/migracoes/*.sql (idempotente)
uv run python infra/db/carregar_seeds.py          # seeds do Trabalho 2 em catalogo e mapa (idempotente)
uv run pytest                                     # inclui os testes de restrição do schema
```

Scripts e testes usam `DATABASE_URL` se ela existir no ambiente ou no `.env`; sem ela, montam
`postgresql://postgres:$POSTGRES_PASSWORD@127.0.0.1:$DB_PORTA/flora`. Sem banco configurado os
testes de schema falham (não pulam). O CI sobe o mesmo PostGIS como serviço.

Migrações ficam em `modulos/<m>/db/migracoes/NNN_nome.sql` e rodam com o papel do módulo. O que o
banco recusa sozinho:

| Módulo | Regra no DDL |
|---|---|
| `captura` | `foto_chave` é chave de objeto (`[A-Za-z0-9/_.-]`, sem `//`, `..` nem barra inicial), nunca URL; coordenada válida; `celula_publica` no formato `31985:<E>:<N>`; captura não pode ser futura; precisão obrigatória e ≤ 100 m; `client_uuid` único por autor; `motivo` existe só com status `rejeitado`; uma tarefa de compressão por registro |
| `identificacao` | `resultado = 'identificado'` só com espécie e `confianca >= limiar`; confiança e limiar entre 0 e 1 |
| `catalogo` | `origem` e `status_ameaca` enumerados; nome científico único; contribuição tem espécie só se `identificado`; uma primeira descoberta por explorador e espécie |
| `mapa` | célula no formato `31985:<E>:<N>`; licença enumerada; equivalência com `binomio_a < binomio_b` (ordem binária, `COLLATE "C"`); contribuição sem coordenada, com espécie só se `identificado` |

Para recriar o banco do zero: `docker compose down -v` e repetir os passos acima.

## Deploy

Cada módulo vira uma imagem `ghcr.io/ddea-ufpb/flora-<módulo>`, com só o pacote dele, sem
dependências de desenvolvimento e rodando sem root. O caminho até o registro é um só:

1. PR para `main`: o CI constrói e testa as quatro imagens, mas não publica.
2. `main` é protegida: só aceita merge de PR com o check `ci-ok` verde e o branch atualizado (vale
   também para admins).
3. No push em `main`, o job `imagem` guarda a imagem que testou; o job `publicar` roda depois do
   `ci-ok` e envia exatamente essa imagem com a tag `<sha do commit>`, e `latest` se o commit ainda
   for o topo de `main`. Se o `ci-ok` ficar vermelho, `publicar` não roda.

```bash
docker run --rm -p 127.0.0.1:8004:8000 ghcr.io/ddea-ufpb/flora-mapa:latest   # GET /saude
docker compose --profile apps up -d --wait          # APIs em 127.0.0.1:8001..8004, workers e plantnet-falso
TAG=<sha> docker compose --profile apps up -d       # uma versão publicada específica
```

O `docker-compose.yml` sempre puxa a imagem publicada. Para o código local, some o
`docker-compose.local.yml`, que constrói `flora-<m>:local` (nome que nunca colide com o publicado):
`docker compose -f docker-compose.yml -f docker-compose.local.yml --profile apps up -d --build`.
No profile `apps`, os módulos recebem banco (`db`), S3 (`s3`) e uns aos outros pelo nome do
serviço; `db` e `s3` sobem sem profile.

## Artefatos de entrada do `/paul:init`

O init de cada módulo só roda depois que isto estiver no repositório:

- [x] **FI-01 de cada integrante**, com as seções 7 e 8 escritas no nível do módulo (`especificacoes/<aluno>/FI-01.md`)
- [x] **CONTRATOS.md** do grupo: os quatro módulos, os contratos entre pares que se tocam e o duplo de cada contrato
- [x] **Teste de independência** respondido por cada integrante (`especificacoes/<aluno>/teste-independencia.md`)
- [x] **Telas do sistema** (Trabalho 1): no mínimo dez, como mock, descrição detalhada ou desenho (`especificacoes/<aluno>/telas/`)
- [x] **Artefatos de arquitetura** (Trabalho 1): padrão de especificação escolhido, justificativa e os artefatos produzidos (`especificacoes/<aluno>/arquitetura/`)

## Como o trabalho é conduzido

Cada módulo roda o ciclo **Plan → Audit → Apply → Unify**: o plano declara critérios de aceitação
verificáveis, a auditoria revisa antes de qualquer código, a execução segue o plano aprovado e o
fechamento compara planejado com entregue.

A **Fase 1 (Fundação)** é a mesma para todos os projetos da turma: scaffold com CI que falha quando
deve, banco com as restrições de dados no schema, e deploy que só publica com o CI verde. A
diferença entre os projetos começa na Fase 2.

## Licença

MIT.
