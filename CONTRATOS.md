# CONTRATOS.md: módulos, contratos entre pares e duplos

Entrada do `/paul:plan` da Fase 2. Consolidado por Lucas Gabriel em 06/12/2026, a partir das
respostas do [`QUESTIONARIO.md`](QUESTIONARIO.md) e das especificações do Trabalho 1
([`especificacoes/`](especificacoes/)). Os contratos que `captura` e `mapa` publicam foram
rascunhados por Lucas e conferidos por Deivily Breno em 06/12/2026 (C1, C2, C3, C6, C7, C9 e E3): quem
publica o contrato tem a palavra final sobre ele.

## 1. Regras que valem para todos os contratos

1. **Nenhum módulo lê o banco de outro.** Cada papel Postgres só enxerga o próprio schema (Fase
   1). Entre módulos, só passa o que está neste arquivo: chamadas HTTP e eventos.
2. **Ids entre módulos são ligações lógicas**, sem `REFERENCES`: `registro_id` (uuid, da
   `captura`), `especie_id` (int, do `catalogo`), `autor_id` (uuid, da sessão).
3. **Coordenada precisa só sai da `captura`**, e só para os papéis `gestor` e `pesquisador` (2.2).
   Nenhum evento carrega latitude/longitude; eles carregam `celula_publica` (`31985:<E>:<N>`).
4. **Eventos são entregues pelo menos uma vez.** O publicador grava o evento numa tabela de saída
   (*outbox*) na mesma transação da mudança e um worker o envia por `POST`. Cada consumidor é
   idempotente por `evento_id` (`UNIQUE` + `ON CONFLICT DO NOTHING`). Um `2xx` confirma, e
   qualquer outra resposta reagenda com espera crescente.
5. **Autenticação entre módulos:** as rotas `/interno/*` e `/eventos/*` exigem o cabeçalho
   `Authorization: Bearer <INTERNO_TOKEN>`, um segredo do `.env` que a PWA nunca recebe. As rotas
   públicas aceitam o token de sessão do usuário (C1).
6. **Erros** seguem `application/problem+json` (RFC 9457), com `type`, `title`, `status` e
   `detail`.
7. **Mudança de contrato** exige PR com aprovação do dono do módulo **consumidor** (CODEOWNERS,
   1.2). Um campo novo opcional não quebra nada; renomear ou remover exige nova versão do evento
   (`tipo` com sufixo `.v2`).

## 2. Módulos e o que cada um publica

| Módulo | Responsável | É dono de | Publica | Consome |
|---|---|---|---|---|
| `captura` | Deivily Breno | `registro`, fotos no MinIO, sessão anônima | C1, C2, C3, C7, E3 | C4 (a API da identificação), E1 |
| `identificacao` | Lucas Gabriel | `identificacao`, fila de tarefas, cota do provedor | C4, E1 | C3, C5, C6, Pl@ntNet |
| `catalogo` | Lucas Gabriel | `especie_catalogo`, `especie_nome_popular`, catálogo pessoal, pontuação | C5, C8, C10 | E1, E3 |
| `mapa` | Deivily Breno | `ocorrencia_referencia`, `especie_equivalencia`, agregados por célula | C6, C9, C11 | E1, E3, C7, C8 |

Fluxo da fatia mínima: a PWA envia a foto (C2) → a `captura` comprime e cria a tarefa (C4) → a
`identificacao` pede a foto (C3), consulta o Pl@ntNet, resolve a espécie (C5, C6) e publica E1 →
`captura`, `catalogo` e `mapa` consomem E1 → a PWA lê o resultado, o catálogo e o mapa.

## 3. Contratos HTTP

### C1 · Sessão anônima (dono: `captura`)

`POST /sessao` → `201 {autor_id: uuid, token: string, expira_em: datetime}`

O token é um JWT HS256 assinado com `SESSAO_SEGREDO`, compartilhado pelos quatro módulos no
`.env`, com `sub = autor_id`, `papel = explorador` e validade de 30 dias. Todos os módulos validam
o token localmente, sem chamar a `captura`. Na Fase 4 o login Google emite o mesmo formato de
token, com `papel` de acordo com a lista da 2.2 (2.1, 2.2).

**Duplo:** um gerador de token de teste (`emitir_token_teste(autor_id, papel)`), com segredo fixo de
teste, em cada suíte.

### C2 · Envio de registro (dono: `captura`; consumidor: PWA)

`POST /registros` (multipart), com token de sessão:

| Campo | Tipo | Regra |
|---|---|---|
| `client_uuid` | uuid | gerado no aparelho; reenvio com o mesmo valor devolve o mesmo registro (fila offline, 7.2) |
| `foto` | arquivo | JPEG, PNG, HEIC ou WebP, até 12 MB (3.1) |
| `latitude`, `longitude` | número | do navegador (3.2) |
| `precisao_m` | número | obrigatório; acima de 100 recusa (3.3) |
| `capturado_em` | datetime | não pode ser futuro (CHECK do schema) |
| `exif_lat`, `exif_lon` | número, opcional | só para a conferência da 3.2 |

Respostas: `202 {registro_id, status: "recebido"}`, `413` (tamanho), `415` (formato) e `422`
(precisão, fora de JP, data). Se o `client_uuid` já existe para o autor, a resposta é `200` com o
mesmo registro.

`GET /registros/{id}` (só o autor) → `{registro_id, status, celula_publica, capturado_em,
identificacao: {resultado, especie_id, nome_sugerido, confianca} | null, foto_url}`, com `foto_url`
assinada por 5 min (3.4). A PWA consulta essa rota até o status ficar final.

`DELETE /registros/{id}` (só o autor) → `204` e publica E3 (2.6).

**Duplo para a PWA:** um servidor falso (MSW, nos testes) com as respostas acima.

### Caminhos da PWA

A PWA fala com as APIs e com as fotos pelo próprio endereço. O nginx dela repassa só isto, e qualquer
outra rota de `/api/` dá `404`:

| Caminho público | Destino |
|---|---|
| `POST /api/captura/sessao` | C1 |
| `/api/captura/registros`, `/api/captura/registros/{id}` | C2 |
| `/api/catalogo/{meu,coletivo,especies/{id}}` | C10 |
| `/api/mapa/{celulas,referencia}` | C11 |
| `GET /<FOTOS_BUCKET>/registros/*` | S3, com o `Host` original, que entra na assinatura |

Uma rota nova para a PWA precisa entrar em `pwa/nginx/default.conf.template`. O token de sessão fica no
IndexedDB do aparelho: o service worker também envia registros e não lê o `localStorage`.

O mapa usa as imagens de `https://tile.openstreetmap.org`, único endereço de fora no CSP, e só para
imagem. O OpenStreetMap exige o `Referer`, e a página não manda nenhum; por isso só os tiles levam a
origem do app. A política deles proíbe guardar mapa para uso offline: o service worker não guarda tiles.

### C3 · Foto para identificação (dono: `captura`; consumidor: `identificacao`)

`GET /interno/registros/{id}/foto` → `200 {url: string, expira_em: datetime}`, uma URL assinada de
5 min para a foto **comprimida e sem EXIF**.

A tarefa não leva a URL porque pode esperar na fila até o dia seguinte (429, 4.5), e a URL
venceria. A `identificacao` pede uma URL nova no momento de chamar o provedor.

**Duplo na `identificacao`:** `httpx.MockTransport` que devolve uma URL do servidor falso de
arquivos com as fotos do gabarito (4.2).

### C4 · Criar tarefa de identificação (dono: `identificacao`; consumidor: `captura`)

`POST /interno/tarefas`:

```json
{
  "registro_id": "uuid",
  "autor_id": "uuid",
  "celula_publica": "31985:1172:36557",
  "capturado_em": "2026-12-08T14:03:00-03:00"
}
```

Respostas: `202 {tarefa_id}`; `200` com a tarefa mais recente se o `registro_id` já tem tarefa, em
qualquer estado (idempotente); e `200 {tarefa_id: null}` se o registro já foi apagado (E3). Também existe
`POST /interno/tarefas/{registro_id}/reprocessar`, que reabre um registro `rejeitado` (4.5).

`autor_id`, `celula_publica` e `capturado_em` vão na tarefa só para que E1 os repasse ao `catalogo`
e ao `mapa` sem que eles chamem a `captura`.

**Duplo na `captura`:** um servidor HTTP falso que grava as tarefas recebidas e responde `202`. O
teste confere o corpo enviado contra este contrato.

### C5 · Resolver nome científico (dono: `catalogo`; consumidor: `identificacao`)

`GET /interno/especies/resolver?nome_cientifico=<binômio>` →

- `200 {especie_id, nome_cientifico, origem, via: "exato" | "sinonimo_reflora"}`;
- `404` quando não há espécie no catálogo da PB (4.3).

O nome é comparado sem o autor e sem diferença de maiúsculas. `via = sinonimo_reflora` só depois da
carga dos sinônimos do REFLORA (4.3, passo 3).

**Duplo na `identificacao`:** um resolvedor falso com um dicionário fixo, contendo as espécies do
gabarito, um sinônimo e um nome ausente.

### C6 · Equivalência de binômios (dono: `mapa`; consumidor: `identificacao`)

`GET /interno/equivalencias?binomio=<binômio>` → `200 [{binomio, mesma_especie: true, confianca}]`,
só com os pares `mesma_especie` e confiança `alta` (4.3, passo 2). A lista vazia também vem com
`200`.

**Duplo na `identificacao`:** uma lista fixa com dois pares reais do seed (por exemplo,
`Caesalpinia echinata` ↔ `Paubrasilia echinata` e `Bryophyllum calycinum` ↔ `Kalanchoe pinnata`).
Atenção: só os 31 pares decididos por regra estão em `especie_equivalencia`; os decididos pelo modelo
(como `Abarema filamentosa` ↔ `Jupunba filamentosa`) estão em `revisao_pendente.jsonl` e não entram.

### C7 · Pontos precisos para o painel (dono: `captura`; consumidor: `mapa`)

`GET /interno/registros?bbox=<lon1,lat1,lon2,lat2>&desde=<data>`, com token de usuário de papel
`gestor` ou `pesquisador` repassado pelo `mapa` → `200 [{registro_id, latitude, longitude,
capturado_em, celula_publica}]`. Para qualquer outro papel, `403`. É a única rota que devolve
coordenada precisa a outro módulo (2.2).

**Duplo no `mapa`:** um servidor falso com 20 pontos sintéticos dentro de JP.

### C8 · Espécies para outros módulos (dono: `catalogo`; consumidor: `mapa`)

`GET /interno/especies?campos=id,nome_cientifico,origem` → `200 [{id, nome_cientifico, origem}]`,
a lista completa das 872 espécies. O `mapa` guarda uma cópia, renovada a cada hora, para separar
nativa e exótica nos agregados (6.3).

**Duplo no `mapa`:** um arquivo JSON fixo com 10 espécies (5 nativas e 5 exóticas).

### C9 · Referência do GBIF por espécie (dono: `mapa`; consumidor: `catalogo`, Fase 4)

`GET /interno/referencia/especies` → `200 [{especie_catalogo_id, ocorrencias}]`. O `catalogo` usa
essa lista para "ainda não encontradas" (5.2).

**Duplo no `catalogo`:** um arquivo JSON fixo.

### C10 · Catálogo para a PWA (dono: `catalogo`; consumidor: PWA)

As três rotas exigem o token de sessão (C1) e respondem com `Cache-Control: private, no-store`.
`origem` é opcional (`nativa`, `exotica` ou `exotica_invasora`) e filtra só a lista: os totais não
mudam.

- `GET /catalogo/meu?origem=` → `200 {total_especies, sem_especie, inclui_sinteticos, especies:
  [{especie_id, nome_cientifico, nome_popular, familia, origem, registros, primeira_descoberta_em,
  primeiro_registro_id}]}`, da descoberta mais recente para a mais antiga. A foto vem de C2, pelo
  `primeiro_registro_id`.
- `GET /catalogo/coletivo?origem=` → `200 {total_especies, por_origem: {nativa, exotica,
  exotica_invasora}, inclui_sinteticos, especies: [{especie_id, nome_cientifico, nome_popular,
  familia, origem, registros, exploradores}]}`. `por_origem` conta espécies. Nenhum autor, data,
  registro ou lugar aparece.
- `GET /catalogo/especies/{id}` → `200 {especie_id, nome_cientifico, nome_popular, familia, origem,
  bioma, registros_meus, registros_todos, fonte}`, ou `404`.

`nome_popular`, `familia` e `bioma` podem ser `null`.

**Duplo para a PWA:** MSW, com as respostas acima.

### C11 · Mapa público (dono: `mapa`; consumidor: PWA)

Rotas **sem token**: são o mapa público, iguais para todos. Filtros opcionais nas duas:
`bbox=lon1,lat1,lon2,lat2` (sem ele, o município inteiro), `origem` e `especie_id`.

- `GET /mapa/celulas` → `200` com um `FeatureCollection` em 4326, mais `k_minimo` e
  `inclui_sinteticos`. Cada `Feature` é o polígono de uma célula de 250 m, com `properties`:
  `{celula, registros, especies, nativas, exoticas, invasoras, sem_origem, sem_especie, lista:
  [{especie_id, nome_cientifico, origem, registros}]}`.
- `GET /mapa/referencia` → o mesmo formato com as ocorrências do GBIF, sem k, mais `atribuicao:
  {texto, url, consulta_em}`, que a tela mostra com a camada ligada.

`nativas`, `exoticas`, `invasoras`, `sem_origem` e `sem_especie` contam registros e somam o total.
`sem_especie` é a planta `nao_identificado`. `sem_origem` é a espécie fora do catálogo da PB: na
referência ela vem com `especie_id` e `origem` nulos e o binômio do GBIF.

Só aparece célula com 3 ou mais autores, contados na célula inteira, antes dos filtros, e só entram
registros com mais de `ATRASO_PUBLICACAO_H` horas desde a captura (2.5).

**Duplo para a PWA:** MSW, com as respostas acima.

## 4. Eventos

Os eventos vão por `POST /eventos` no consumidor, com o envelope abaixo:

```json
{"evento_id": "uuid", "tipo": "identificacao.concluida", "ocorrido_em": "datetime", "dados": {}}
```

### E1 · `identificacao.concluida` (dono: `identificacao`; consumidores: `captura`, `catalogo`, `mapa`)

| Campo de `dados` | Tipo | Observação |
|---|---|---|
| `registro_id` | uuid | |
| `autor_id` | uuid | veio na tarefa (C4) |
| `celula_publica` | text | veio na tarefa (C4) |
| `capturado_em` | datetime | veio na tarefa (C4) |
| `resultado` | `identificado` \| `nao_identificado` \| `rejeitado` | `rejeitado` = falha do provedor esgotou as tentativas (4.5) |
| `especie_id` | int \| null | só com `identificado` |
| `nome_sugerido` | text \| null | nome do provedor, mesmo sem correspondência no catálogo (4.3) |
| `confianca` | número 0–1 \| null | null em `rejeitado` |
| `limiar` | número 0–1 | o limiar em vigor (4.2) |
| `motivo` | text \| null | só com `rejeitado` |
| `sintetico` | bool, opcional | `true` só na carga de demonstração; ausente = `false` |

O mesmo registro pode gerar mais de um E1 quando é reprocessado (1 registro → N identificações).
Vale o de `ocorrido_em` mais recente. O que cada consumidor faz com E1:

- `captura`: atualiza `registro.status` para `processado` ou `rejeitado`, com o motivo.
- `catalogo`: com `identificado`, catálogo pessoal, pontuação e primeira descoberta (5.1, 5.5).
  Com `nao_identificado`, conta como "ocorrência sem espécie". Com `rejeitado`, ignora.
- `mapa`: soma o registro ao agregado da célula, respeitando k ≥ 3 e o atraso de publicação de
  24 h (2.5, 6.4).

**Duplo nos consumidores:** um arquivo de eventos fixo (`eventos_e1.jsonl`), com um caso de cada
`resultado` e um evento repetido, enviado ao `POST /eventos` pelo próprio teste.

### E3 · `registro.apagado` (dono: `captura`; consumidores: `identificacao`, `catalogo`, `mapa`)

`dados: {registro_id, autor_id}`. Cada consumidor apaga o que tem desse registro: as identificações
e a evidência; a contribuição no catálogo e a pontuação, recalculadas; a contribuição na célula,
recalculada no próximo ciclo (2.6).

**E1 depois do E3.** A entrega não garante ordem. O consumidor de E1 guarda o `registro_id` de cada E3
recebido, sem prazo, e ignora E1 de registro já apagado. Na `captura`, dona do registro, basta ele não
existir mais. O E1 ignorado responde `2xx`: com erro, a saída da identificação tentaria para sempre.

**Duplo:** o mesmo arquivo de eventos fixo, com um E3.

(O nome E2 fica reservado para `registro.comprimido`, caso a captura precise avisar alguém além da
identificação. Hoje não precisa: C4 cobre.)

## 5. Contratos externos

| Externo | Quem usa | Contrato | Duplo |
|---|---|---|---|
| Pl@ntNet `POST /v2/identify/all` | `identificacao` | 500 identificações/dia, 20 simultâneas, 429 ao estourar (4.1, 4.4) | `plantnet-falso` no Compose, com as respostas gravadas do gabarito, mais `httpx.MockTransport` nos testes unitários (4.6) |
| MinIO (API S3) | `captura` | bucket privado, URL assinada (3.4) | MinIO real no Compose do CI; não precisa de duplo |
| Tiles OSM | PWA | política de uso do OSM, atribuição na tela (6.1) | nenhum: os testes de carga não pedem tiles |

## 6. Matriz de duplos

Todo módulo sobe e passa nos próprios testes com os outros três desligados. É isso que o teste de
independência de cada integrante confere.

| Módulo testado | Depende de | Duplo usado |
|---|---|---|
| `captura` | C4, E1 | servidor falso da `identificacao` e arquivo `eventos_e1.jsonl` |
| `identificacao` | C3, C5, C6, Pl@ntNet | `MockTransport` para C3, C5 e C6, mais `plantnet-falso` |
| `catalogo` | E1, E3 | arquivo de eventos fixo |
| `mapa` | E1, E3, C7, C8 | arquivo de eventos fixo, servidor falso de C7 e JSON fixo de C8 |
