# Modelo de dados

PostgreSQL 16 + PostGIS 3. Nomes em `snake_case`, iguais aos campos dos contratos e das fichas de tela.
Evolui o modelo do FI-01 §9 (Usuario, EspecieCatalogo, Registro, DesafioSemanal) — nomes mantidos, campos acrescentados.

```mermaid
erDiagram
  usuario ||--o{ registro : "faz"
  especie_catalogo ||--o{ registro : "identifica"
  usuario ||--o{ descoberta : "tem"
  especie_catalogo ||--o{ descoberta : "é descoberta em"
  usuario ||--o{ conquista_usuario : "desbloqueia"
  conquista ||--o{ conquista_usuario : ""
  usuario ||--o{ turma : "professor de"
  turma ||--o{ matricula : ""
  usuario ||--o{ matricula : "aluno em"
  turma ||--o{ desafio_semanal : "lança"
  especie_catalogo ||--o{ desafio_semanal : "é alvo de"
  desafio_semanal ||--o{ desafio_cumprido : ""
  usuario ||--o{ desafio_cumprido : ""
  registro ||--o| outbox_evento : "gera"
```

## Tabelas

### `usuario`
| Campo | Tipo | Regra |
|---|---|---|
| `id` | uuid PK | |
| `oauth_sub` | text | UNIQUE, NOT NULL — identificador do Google |
| `email` | text | NOT NULL; nunca exposto a outros usuários |
| `papel` | enum `adolescente \| professor \| pesquisador` | NOT NULL (REQ-02, REQ-03) |
| `apelido` | text | UNIQUE; gerado; único nome mostrado a terceiros |
| `nivel` | int | ≥ 1 (REQ-23) |
| `pontuacao_total` | int | ≥ 0; só muda por incremento atômico (ADR-0007) |
| `aceite_termos_em` | timestamptz | nulo = termos pendentes (REQ-05) |
| `criado_em` | timestamptz | |

### `especie_catalogo` (somente leitura em tempo de execução — ADR-0006)
| Campo | Tipo | Regra |
|---|---|---|
| `id` | int PK | |
| `nome_cientifico` | text | UNIQUE |
| `nome_popular` | text | |
| `familia` | text | |
| `bioma` | text | ex.: Mata Atlântica |
| `origem` | enum `nativa \| exotica \| exotica_invasora` | (REQ-27) |
| `status_ameaca` | text | categoria CNCFlora/IUCN ou `nao_avaliada` |
| `descricao`, `curiosidade` | text | revisados na importação |
| `foto_referencia_url` | text | imagem de referência licenciada |
| `fonte_reflora_id` | text | rastreio da origem do dado |

### `registro`
| Campo | Tipo | Regra |
|---|---|---|
| `id` | uuid PK | |
| `client_uuid` | uuid | gerado no aparelho; UNIQUE (`usuario_id`, `client_uuid`) (ADR-0003) |
| `usuario_id` | uuid FK → usuario | |
| `especie_id` | int FK → especie_catalogo | nulo até identificar |
| `foto_chave` | text | chave no MinIO; a API expõe `foto_url` assinada (REQ-29) |
| `latitude`, `longitude` | double precision | exatos; só o autor vê (REQ-28) |
| `geom` | geography(Point, 4326) | índice GiST; validação de área (REQ-11) |
| `precisao_m` | real | ≤ 100 (REQ-13) |
| `capturado_em` | timestamptz | (REQ-14) |
| `recebido_em` | timestamptz | início da medida de QA-04 |
| `status` | enum `pendente \| processando \| identificado \| nao_identificado \| falha` | |
| `confianca` | real | 0–1, nulo até o resultado |
| `modelo_versao` | text | `mock-0` no MVP |
| `celula_id` | text | grade de 0,005°; formato `lat_lon` do canto SW (ADR-0004) |
| `tentativas` | smallint | (REQ-19, REQ-20) |
| `pontos_concedidos` | int | 0 até aplicar resultado |
| `atualizado_em` | timestamptz | base do `ETag` (ADR-0005) |

### `descoberta` (catálogo pessoal)
PK (`usuario_id`, `especie_id`) · `registro_id` FK (primeiro registro) · `primeira_descoberta_em` · `total_registros` int.

### `conquista` / `conquista_usuario`
`conquista`: `id`, `codigo` UNIQUE (ex.: `PRIMEIRA_INVASORA`, `DEZ_ESPECIES`), `nome`, `descricao`, `criterio` jsonb, `pontos`, `icone`.
`conquista_usuario`: PK (`usuario_id`, `conquista_id`) · `desbloqueada_em`.

### `nivel_limiar`
`nivel` PK · `pontos_minimos` (ex.: 1 → 0, 2 → 100, 3 → 250, 4 → 500 …).

### `turma` / `matricula`
`turma`: `id`, `professor_id` FK → usuario, `nome`, `escola`, `ano_letivo`, `codigo_convite` UNIQUE (REQ-32), `criado_em`.
`matricula`: PK (`turma_id`, `usuario_id`) · `entrou_em`.

### `desafio_semanal` / `desafio_cumprido`
`desafio_semanal`: `id`, `turma_id` FK, `especie_alvo_id` FK, `descricao`, `pontos_premio`, `inicio`, `fim` (CHECK `fim > inicio`, REQ-35), `criado_em`.
`desafio_cumprido`: PK (`desafio_id`, `usuario_id`) · `registro_id` · `cumprido_em` (REQ-39).

### `outbox_evento` (ADR-0002)
`id` bigserial · `agregado_id` uuid (registro) · `tipo` (`registro.recebido`) · `payload` jsonb · `criado_em` · `publicado_em` (nulo = pendente) · `tentativas`.
Índice parcial `WHERE publicado_em IS NULL`.

### `area_atendida`
`id` · `nome` (ex.: João Pessoa) · `geom` geography(MultiPolygon, 4326) — importado da malha do IBGE.

## Estado do registro

```mermaid
stateDiagram-v2
  [*] --> local: captura (app, REQ-06)
  local --> pendente: POST /registros 202 (REQ-09)
  local --> recusado: 4xx (REQ-11..14)
  pendente --> processando: worker consome
  processando --> identificado: confiança ≥ limiar (REQ-17)
  processando --> nao_identificado: confiança < limiar (REQ-18)
  processando --> pendente: reentrega (REQ-19/20)
  processando --> falha: tentativas esgotadas
  identificado --> [*]
  nao_identificado --> [*]
  falha --> [*]
```
`local` e `recusado` existem só no aparelho (SQLite do app).
