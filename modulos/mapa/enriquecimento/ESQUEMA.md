# ESQUEMA — dados entregues pelo Trabalho 2 ao módulo `mapa`

**Vocabulário.** O repositório ainda não tem `CONTRATOS.md`. Os nomes abaixo seguem o modelo de dados da
especificação do Trabalho 1 (`especie_catalogo`, `registro.celula_publica`, ADR-0003, REQ-70 a REQ-73,
telas R01/R02) e o `especie_catalogo` já carregado pelo módulo `catalogo` (id = `fonte_reflora_id`).
Quando o `CONTRATOS.md` existir, os nomes daqui devem ser conferidos contra ele.

**Como carregar:** `python3 carregar.py` gera `seed/`. Depois:
`psql "$DATABASE_URL" -f seed/schema.sql -f seed/ocorrencia_referencia.sql -f seed/especie_equivalencia.sql`.
Tudo é idempotente: rodar duas vezes não duplica.

## `dados.jsonl` — um par de nomes por linha (saída da Etapa 2)

| Campo | Tipo | Obrigatório | Significado |
|---|---|---|---|
| `id` | string | sim | `par-NNNN`, estável (ordem alfabética do par em `itens.jsonl`) |
| `binomio_a`, `binomio_b` | string | sim | nomes científicos sem autoria (var./subsp./f. mantidos) |
| `familia_a`, `familia_b` | string | sim | família segundo o GBIF |
| `ocorrencias_a`, `ocorrencias_b` | int | sim | quantas ocorrências de JP usam cada nome |
| `criterios_par` | lista | sim | por que o par foi gerado: `aceito_gbif`, `epiteto`, `grafia` |
| `metodo` | `regra` \| `modelo` | sim | `regra` = catálogo REFLORA decidiu; `modelo` = LLM local decidiu |
| `mesma_especie` | `sim` \| `nao` \| `indeterminado` \| null | não | **campo novo.** null = não resolvido (ver motivo) |
| `confianca` | `alta` \| `media` \| `baixa` \| null | não | **campo novo.** regra = sempre `alta` |
| `justificativa` | string \| null | não | frase do modelo (ou da regra) |
| `motivo_nao_resolvido` | string \| null | não | preenchido quando `mesma_especie` é null |
| `modelo` | string \| null | não | tag do modelo que decidiu (null quando foi regra) |

## Tabela `ocorrencia_referencia` (seed/ocorrencia_referencia.sql)

Camada de referência do mapa (base botânica pública, não registros de usuários). Uma linha por ocorrência do corpus.

| Coluna | Tipo | Restrição | Significado |
|---|---|---|---|
| `gbif_id` | bigint | PK | id da ocorrência no GBIF |
| `binomio` | text | NOT NULL | nome sem autoria |
| `nome_publicado` | text | NOT NULL | nome com autoria, como veio do GBIF |
| `familia` | text | | família |
| `especie_catalogo_id` | int | NULL se fora do catálogo | id em `especie_catalogo` (= `fonte_reflora_id`), quando o binômio é aceito ou sinônimo no REFLORA da PB |
| `latitude`, `longitude` | double | NOT NULL | coordenada da ocorrência. Não é dado de usuário do app, mas segue a ADR-0003: **o mapa público agrega por `celula_publica`** e não expõe o ponto |
| `celula_publica` | varchar(32) | NOT NULL | célula de 250 m em SIRGAS 2000 / UTM 25S (SRID 31985), no formato `31985:<E div 250>:<N div 250>`. Mesma grade de `registro.celula_publica` |
| `data_evento` | date | | data da observação ou coleta |
| `licenca` | text | CC0_1_0 \| CC_BY_4_0 | licença do registro (CC-BY-NC excluída na coleta) |
| `fonte` | text | NOT NULL | arquivo bruto e linha (proveniência) |

## Tabela `especie_equivalencia` (seed/especie_equivalencia.sql)

Quais binômios contam como a mesma espécie na incidência por célula (R01/R02, `GET /ocorrencias/celulas`).
**Só entram** as decisões por regra (os dois nomes no catálogo REFLORA da PB). Toda decisão do modelo vai para
`seed/revisao_pendente.jsonl`, com `mesma_especie`, `confianca` e `justificativa` para quem revisar
(motivo medido: RELATORIO.md §11).

| Coluna | Tipo | Restrição | Significado |
|---|---|---|---|
| `binomio_a`, `binomio_b` | text | PK, `binomio_a < binomio_b` | o par, em ordem |
| `mesma_especie` | boolean | NOT NULL | true = agregar as ocorrências dos dois nomes |
| `metodo` | text | regra \| modelo | quem decidiu |
| `confianca` | text | alta \| media \| baixa | confiança declarada |
