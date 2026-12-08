# Modelo de dados — Flora Explorer JP

> Banco: PostgreSQL 16+ com PostGIS. Esquema `flora`. Migrações versionadas (Flyway) no serviço `api`.
> Os nomes abaixo são os nomes **reais** de tabela e coluna. As fichas de tela citam exatamente estes nomes.
> Coordenadas armazenadas em SRID 4326 (WGS 84); cálculos de grade em SRID 31985 (SIRGAS 2000 / UTM 25S, que cobre João Pessoa).

## 1. Diagrama entidade-relacionamento

```mermaid
erDiagram
    usuario ||--o{ registro : "faz"
    usuario ||--o| consentimento : "tem (adolescente)"
    usuario ||--o{ descoberta : "acumula"
    usuario ||--o{ lancamento_xp : "recebe"
    usuario ||--o{ usuario_conquista : "obtém"
    usuario ||--o{ matricula : "participa"
    usuario ||--o{ turma : "conduz (professor)"
    especie_catalogo ||--o{ registro : "identifica"
    especie_catalogo ||--o{ descoberta : "é descoberta em"
    especie_catalogo ||--o{ desafio : "é alvo de"
    registro ||--o| descoberta : "origina (primeiro)"
    registro ||--o{ outbox_evento : "gera"
    turma ||--o{ matricula : "tem"
    turma ||--o{ desafio : "lança"
    desafio ||--o{ participacao_desafio : "recebe"
    area_publica ||--o{ desafio : "delimita (opcional)"
    conquista ||--o{ usuario_conquista : "concedida em"
```

## 2. Tabelas

Convenções: `id uuid` com `gen_random_uuid()`; `timestamptz` em UTC; enums como tipos PostgreSQL.

### 2.1 `usuario`
Origem no FI-01: entidade *Usuario* (`id, nivel, pontuacao_total`).

| Coluna | Tipo | Restrição | Observação |
|---|---|---|---|
| id | uuid | PK | |
| papel | `papel_usuario` (`visitante`, `adolescente`, `professor`, `pesquisador`, `admin`) | NOT NULL DEFAULT `visitante` | `visitante` = autenticado sem perfil, sem acesso a dados (REQ-07a) |
| oidc_provedor | text | NOT NULL | ex.: `google` |
| oidc_sub | text | NOT NULL; UNIQUE (`oidc_provedor`, `oidc_sub`) | identificador opaco do provedor; **não** se guarda e-mail, nome civil nem foto de perfil (REQ-04) |
| apelido | varchar(24) | NOT NULL; CHECK `apelido ~ '^[A-Za-zÀ-ÿ0-9_ ]{3,24}$'` | nome exibido; escolhido pelo usuário |
| ano_nascimento | smallint | NULL; obrigatório quando `papel = 'adolescente'` (CHECK) | minimização: só o ano |
| nivel | smallint | NOT NULL DEFAULT 1, CHECK ≥ 1 | derivado de `pontuacao_total` (REQ-42); cache atualizado na mesma transação |
| pontuacao_total | integer | NOT NULL DEFAULT 0, CHECK ≥ 0 | = soma de `lancamento_xp.pontos` do usuário (invariante testada) |
| status_consentimento | `status_consentimento` (`nao_aplicavel`, `pendente`, `concedido`, `negado`, `revogado`) | NOT NULL | `nao_aplicavel` para professor/pesquisador |
| criado_em | timestamptz | NOT NULL DEFAULT now() | |

### 2.2 `consentimento`
Não existe no FI-01 — introduzido por ADR-0007 (público de 13–15 anos).

| Coluna | Tipo | Restrição | Observação |
|---|---|---|---|
| id | uuid | PK | |
| usuario_id | uuid | FK → usuario, UNIQUE | |
| email_responsavel | text | NULL | apagado (NULL) quando `decisao` sai de `pendente` (REQ-05) |
| email_responsavel_hash | bytea | NOT NULL | SHA-256 com sal do sistema; permite reenvio sem guardar o e-mail |
| token_hash | bytea | NOT NULL, UNIQUE | o token em claro só existe no link enviado; o mesmo link serve para revogar depois (REQ-07) |
| expira_em | timestamptz | NOT NULL | `criado_em + 7 dias` (REQ-02) |
| decisao | `decisao_consentimento` (`pendente`, `concedido`, `negado`, `revogado`) | NOT NULL DEFAULT `pendente` | |
| versao_termo | varchar(16) | NOT NULL | versão do texto apresentado em X02 |
| decidido_em | timestamptz | NULL | |
| criado_em | timestamptz | NOT NULL DEFAULT now() | |

### 2.3 `especie_catalogo`
Origem no FI-01: *EspecieCatalogo* (`id, nome_cientifico, nome_popular, bioma, status_ameaca`). Somente leitura para todos os papéis, exceto o job de importação (REQ-86).

| Coluna | Tipo | Restrição | Observação |
|---|---|---|---|
| id | uuid | PK | |
| nome_cientifico | text | NOT NULL, UNIQUE | chave natural da importação (REQ-85) |
| nome_popular | text | NOT NULL | nome mais usado em JP |
| familia | text | NOT NULL | |
| bioma | text | NOT NULL | ex.: `Mata Atlântica` |
| origem | `origem_especie` (`nativa`, `exotica`, `exotica_invasora`) | NOT NULL | base dos filtros de R01/R02 |
| status_ameaca | text | NULL | categoria da fonte, sem reinterpretação |
| descricao | text | NOT NULL | texto educativo exibido em A07 |
| cuidado | text | NULL | alerta de manuseio (espinhos, látex tóxico) exibido em A05/A07 |
| imagem_referencia_chave | text | NULL | ilustração/foto licenciada do catálogo (não é foto de usuário) |
| fonte_ref | text | NOT NULL | URL/identificador no Flora e Funga do Brasil |
| importado_em | timestamptz | NOT NULL | |

### 2.4 `registro`
Origem no FI-01: *Registro* (`id, foto_url, latitude, longitude, timestamp`). Mudanças: ver §4.

| Coluna | Tipo | Restrição | Observação |
|---|---|---|---|
| id | uuid | PK | |
| usuario_id | uuid | FK → usuario, NOT NULL | |
| especie_id | uuid | FK → especie_catalogo, NULL | CHECK: `status = 'identificado'` ⇔ `especie_id IS NOT NULL` |
| idempotency_key | uuid | NOT NULL; UNIQUE (`usuario_id`, `idempotency_key`) | gerado no dispositivo (ADR-0002) |
| hash_foto | char(64) | NOT NULL | SHA-256 hexadecimal, calculado no dispositivo e reconferido na API |
| foto_chave | text | NOT NULL | chave no bucket privado; **nunca** uma URL (ADR-0006) |
| geom | geometry(Point, 4326) | NOT NULL | ponto exato; **privado** — nenhuma operação devolve este campo a outro usuário (REQ-70) |
| precisao_m | numeric(6,1) | NOT NULL, CHECK `precisao_m BETWEEN 0 AND 100` | REQ-19 |
| celula_publica | varchar(32) | NOT NULL | preenchida por trigger: grade de 250 m em SRID 31985 (ADR-0003) |
| capturado_em | timestamptz | NOT NULL | relógio do dispositivo |
| recebido_em | timestamptz | NOT NULL DEFAULT now() | relógio do servidor; CHECK de janela (REQ-20) feito na API |
| status | `status_registro` (`pendente`, `identificado`, `nao_identificado`, `falhou`) | NOT NULL DEFAULT `pendente` | máquina de estados em §3 |
| confianca | numeric(4,3) | NULL, CHECK 0–1 | |
| candidatos | jsonb | NULL | até 3 `{especie_id, confianca}` quando `nao_identificado` |
| modelo_versao | varchar(32) | NULL | `mock` no MVP (REQ-35) |
| tentativas | smallint | NOT NULL DEFAULT 0 | |
| finalizado_em | timestamptz | NULL | preenchido ao entrar em estado terminal |

Índices: GIST (`geom`); B-tree (`celula_publica`, `especie_id`, `finalizado_em`); B-tree (`usuario_id`, `recebido_em DESC`).
Trigger *fail-closed* `registro_dentro_municipio`: rejeita INSERT cujo `geom` não esteja contido em `limite_municipal` de João Pessoa (REQ-18), mesmo que a API falhe em verificar.

### 2.5 `outbox_evento`
Não existe no FI-01 — introduzido por ADR-0010.

| Coluna | Tipo | Restrição |
|---|---|---|
| id | bigserial | PK |
| agregado_id | uuid | NOT NULL (id do registro) |
| tipo | varchar(48) | NOT NULL (ex.: `registro.identificar`) |
| payload | jsonb | NOT NULL |
| criado_em | timestamptz | NOT NULL DEFAULT now() |
| publicado_em | timestamptz | NULL |

Índice parcial: (`id`) WHERE `publicado_em IS NULL`.

### 2.6 `descoberta` (catálogo pessoal — "herbário")

| Coluna | Tipo | Restrição |
|---|---|---|
| usuario_id | uuid | PK (1/2), FK → usuario |
| especie_id | uuid | PK (2/2), FK → especie_catalogo |
| primeiro_registro_id | uuid | FK → registro, NOT NULL, UNIQUE |
| descoberta_em | timestamptz | NOT NULL |

A PK composta é a trava de concorrência que garante "primeira descoberta" única (REQ-41).

### 2.7 `lancamento_xp` (livro-razão de pontos)
Não existe no FI-01 — introduzido por ADR-0005.

| Coluna | Tipo | Restrição |
|---|---|---|
| id | uuid | PK |
| usuario_id | uuid | FK → usuario, NOT NULL |
| origem | `origem_xp` (`registro`, `descoberta`, `desafio`, `conquista`) | NOT NULL |
| origem_id | uuid | NOT NULL |
| pontos | integer | NOT NULL, CHECK > 0 |
| criado_em | timestamptz | NOT NULL DEFAULT now() |

UNIQUE (`usuario_id`, `origem`, `origem_id`) — impede crédito duplo (REQ-40).

### 2.8 `conquista` e `usuario_conquista`

| `conquista` | Tipo | Restrição |
|---|---|---|
| id | uuid | PK |
| codigo | varchar(32) | UNIQUE (ex.: `primeira_nativa`, `dez_especies`) |
| nome | text | NOT NULL |
| descricao | text | NOT NULL |
| criterio | jsonb | NOT NULL — regra declarativa e **determinística** (sem sorteio; ADR-0011) |
| pontos | integer | NOT NULL, CHECK ≥ 0 |

| `usuario_conquista` | Tipo | Restrição |
|---|---|---|
| usuario_id | uuid | PK (1/2) |
| conquista_id | uuid | PK (2/2) |
| obtida_em | timestamptz | NOT NULL |

### 2.9 `turma` e `matricula`
Não existem no FI-01 como entidade; derivam da feature 4 (painel pedagógico).

| `turma` | Tipo | Restrição |
|---|---|---|
| id | uuid | PK |
| professor_id | uuid | FK → usuario (papel `professor`), NOT NULL |
| nome | varchar(60) | NOT NULL |
| escola | varchar(120) | NOT NULL |
| codigo_convite | char(8) | UNIQUE, alfabeto sem caracteres ambíguos (sem 0/O, 1/I/L) |
| ativa | boolean | NOT NULL DEFAULT true |
| criada_em | timestamptz | NOT NULL |

| `matricula` | Tipo | Restrição |
|---|---|---|
| turma_id | uuid | PK (1/2) |
| usuario_id | uuid | PK (2/2), papel `adolescente` |
| entrou_em | timestamptz | NOT NULL |

### 2.10 `desafio` e `participacao_desafio`
Origem no FI-01: *DesafioSemanal* (`id, especie_alvo_id, descricao, pontos_premio`). Renomeado — ver §4.

| `desafio` | Tipo | Restrição |
|---|---|---|
| id | uuid | PK |
| turma_id | uuid | FK → turma, NOT NULL |
| especie_alvo_id | uuid | FK → especie_catalogo, NOT NULL |
| area_publica_id | uuid | FK → area_publica, NULL |
| descricao | varchar(280) | NOT NULL |
| pontos_premio | integer | NOT NULL, CHECK 1–500 |
| meta_coletiva | integer | NOT NULL, CHECK ≥ 1 — nº de registros da turma para o desafio "fechar" (ADR-0012) |
| inicio | timestamptz | NOT NULL |
| fim | timestamptz | NOT NULL, CHECK `fim > inicio` |
| criado_por | uuid | FK → usuario, NOT NULL |

| `participacao_desafio` | Tipo | Restrição |
|---|---|---|
| desafio_id | uuid | PK (1/2) |
| usuario_id | uuid | PK (2/2) |
| registro_id | uuid | FK → registro, NOT NULL |
| concluida_em | timestamptz | NOT NULL |

### 2.11 `area_publica` e `limite_municipal`

| `area_publica` | Tipo | Restrição |
|---|---|---|
| id | uuid | PK |
| nome | text | NOT NULL |
| tipo | `tipo_area` (`parque`, `praca`, `jardim`, `orla`, `outro`) | NOT NULL |
| geom | geometry(MultiPolygon, 4326) | NOT NULL, GIST |
| fonte | text | NOT NULL (ex.: OpenStreetMap, Prefeitura) |

| `limite_municipal` | Tipo | Restrição |
|---|---|---|
| codigo_ibge | char(7) | PK (`2507507` = João Pessoa) |
| nome | text | NOT NULL |
| geom | geometry(MultiPolygon, 4326) | NOT NULL, GIST |

### 2.12 `parametro_jogo`

| Coluna | Tipo | Observação |
|---|---|---|
| chave | varchar(48) PK | |
| valor | numeric | |
| descricao | text | origem do valor |

Valores iniciais (provisórios — calibrar com uso real; são parâmetros, não decisões):

| chave | valor | origem |
|---|---|---|
| xp_registro_identificado | 10 | unidade base |
| xp_primeira_descoberta | 50 | 5× a base: a descoberta nova é o comportamento que se quer estimular (ampliar repertório, não repetir a mesma planta) |
| xp_por_nivel_base | 100 | nível *n* exige `100·(n−1)²` XP — progressão que desacelera; ver glossário |
| limiar_confianca | 0.70 | hipótese; substituir após avaliação do modelo real (lacuna FI-01 §12, Semana 4) |
| k_anonimato_celula | 3 | ver ADR-0003 |
| atraso_publicacao_h | 24 | ver ADR-0003 |
| limite_registros_hora | 60 | ver REQ-21 |

## 3. Máquina de estados de `registro`

```mermaid
stateDiagram-v2
    [*] --> pendente: POST /registros aceito (202)
    pendente --> identificado: resultado com confianca ≥ limiar
    pendente --> nao_identificado: resultado com confianca < limiar
    pendente --> falhou: 3 tentativas esgotadas (DLQ)
    identificado --> [*]
    nao_identificado --> [*]
    falhou --> [*]
```

Só existe transição **a partir de `pendente`**. A atualização é condicional (`UPDATE … WHERE id = $1 AND status = 'pendente'`); resultado que chega para registro já terminal não tem efeito (REQ-33).

## 4. Divergências em relação ao FI-01 (para auditoria)

| FI-01 | Aqui | Motivo |
|---|---|---|
| `Registro.foto_url` | `registro.foto_chave` | URL de bucket privado expira; guardar a chave e assinar sob demanda (ADR-0006) |
| `Registro.latitude, longitude` | `registro.geom` (Point 4326) + `celula_publica` | consultas de proximidade (PostGIS) e separação ponto privado × célula pública (ADR-0003) |
| `Registro.timestamp` | `capturado_em` + `recebido_em` | offline-first: os dois instantes diferem e ambos importam (REQ-20) |
| — | `registro.status`, `idempotency_key`, `hash_foto` | fila assíncrona e reenvio offline (ADR-0001, ADR-0002) |
| `DesafioSemanal` | `desafio` com `inicio`/`fim`, `turma_id`, `meta_coletiva` | professor define o período; desafio pertence a uma turma; meta coletiva (ADR-0012) |
| — | `consentimento`, `lancamento_xp`, `outbox_evento`, `turma`, `matricula`, `area_publica`, `limite_municipal`, `parametro_jogo`, `conquista` | ver ADRs citados em cada tabela |
