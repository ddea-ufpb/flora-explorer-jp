# Relatório · Trabalho 2 · Deivily Breno · Flora Explorer JP (módulo `mapa`)

## 1. Resumo

O módulo `mapa` mostra onde a cidade registra cada espécie, agregado em células de 250 m (ADR-0003). Para contar
incidência **por espécie**, o mapa precisa saber quando dois nomes científicos diferentes designam a mesma planta:
*Caesalpinia echinata* e *Paubrasilia echinata* são o pau-brasil; *Olyra latifolia* e *Oryza latifolia* não são a
mesma coisa. Este trabalho coleta as ocorrências de plantas de João Pessoa no GBIF (Etapa 1) e usa um modelo local
para decidir, nos pares que nenhuma regra resolve, se os dois nomes são a mesma espécie (Etapa 2).

| | |
|---|---|
| **Etapa 1** | 7.746 registros brutos do GBIF → **4.573 ocorrências** (1.350 binômios) em `corpus.jsonl`, 3.173 descartes com motivo, 9 regras. Reproduzível byte a byte; nenhum dado pessoal, nem no bruto |
| **Itens da Etapa 2** | 165 pares de nomes candidatos: **31 decididos por regra** (catálogo REFLORA), **134 pelo modelo** |
| **Gabarito** | 40 pares, rotulados à mão, em commit anterior à primeira execução. Baseline "sempre sim": 72,5% |
| **Medições** | `qwen3:1.7b` pobre **42,5%** · `qwen3:1.7b` boa **57,5%** · `gemma4:e2b` boa **75,0%** (mas 0 de 10 `nao`) · as mesmas regras aplicadas por código, sem modelo: **87,5%** |
| **Entrega** | `dados.jsonl` (165 pares, nenhum perdido), seed idempotente com `CREATE TABLE` testado duas vezes em PostgreSQL 18; só as decisões por regra entram sem revisão |
| **Conclusão** | A informação para acertar estava nas ferramentas. Os modelos falham em segui-la: um não consulta o GBIF, o outro consulta e funde tudo. Nesta tarefa, a regra escrita supera o modelo local |

## 2. Fonte e Etapa 1

- **Fonte:** GBIF Occurrence API (`https://api.gbif.org/v1/occurrence/search`), pública e sem credencial. Plantae
  (`taxonKey=6`), bbox de João Pessoa, `hasCoordinate=true`, `hasGeospatialIssue=false`. Licença por registro.
  Parâmetros, contagem e campos removidos em `coleta/bruto/gbif-ocorrencias-jp_2026-12-01.proveniencia.json`.
- **Bruto:** 7.746 registros em `coleta/bruto/gbif-ocorrencias-jp_2026-12-01.jsonl.gz`, paginados de 300 em 300
  com 1 s entre chamadas (o endpoint não documenta limite). Os campos que identificam pessoas (`recordedBy`,
  `identifiedBy`, `rightsHolder`, `recordEnteredBy`, os IDs correspondentes, `media` e `extensions`) são removidos
  **antes** de gravar o bruto: nem o arquivo original guarda nome de coletor ou autor de foto.
- **Corpus:** 4.573 ocorrências em `coleta/corpus.jsonl` (4.179 exsicatas de herbário, 381 observações, 13 outras),
  1.350 binômios distintos. 3.173 descartes, todos com motivo em `coleta/descartes.jsonl`.
- **Regras:** nove, em `coleta/REGRAS.md`, cada uma com o gbifID e a linha do bruto que a motivou e quantos registros
  afetou. As que mais pesaram: identificação só até gênero ou família (R02, 1.205), mesma ocorrência física publicada
  por dois datasets (R09, 784), licença CC-BY-NC (R01, 627) e município declarado diferente de João Pessoa (R04, 557).
- **O que a exploração à mão mudou na regra R04:** o campo `municipality` mistura bairros de João Pessoa
  (`Cabo Branco`, `Manaíra`, `Campus I da UFPB`), grafias quebradas (`Jo  o Pessoa`, `Municipio Joäo Pessoa`) e
  cidades de fora. A primeira versão descartava tudo o que não fosse `João Pessoa` exato. A versão final descarta
  só quem declara outro município, inclusive cidades distantes (`Taperoá`, `Campina Grande`) cuja coordenada cai
  em JP, o que indica coordenada incoerente. A `FONTE.md` previa refinar o bbox pelo limite do município; o refinamento
  feito foi esse, pelo município declarado. Os 571 registros sem município declarado dentro do bbox continuam no corpus, e
  o recorte por polígono do IBGE fica como melhoria.
- **Reprodutibilidade:** apagar `corpus.jsonl` e rodar `python3 coletor.py` duas vezes gera arquivos idênticos
  (`corpus.jsonl` e `descartes.jsonl` byte a byte). O `id` (`mapa-2026-NNNNNN`) é atribuído pela ordem do `gbifID`,
  não pela posição no arquivo, e a `chave` é o hash do `gbifID`.

## 3. Onde o modelo entra e onde não entra (B1)

| Tarefa | Quem faz | Por quê |
|---|---|---|
| Baixar, paginar, filtrar licença, município, rank | parser (`coletor.py`) | regra exata |
| Data → AAAA-MM-DD, coordenada → 5 casas | parser | regra exata |
| Nome com autoria → binômio | parser, pelos campos atômicos do GBIF (`genericName`, `specificEpithet`, `infraspecificEpithet`) | o GBIF já separa as partes; não precisa de regex nem de modelo |
| Gerar pares candidatos | parser (`pares.py`): mesmo nome aceito no GBIF, mesmo epíteto em gêneros da mesma família, ou epíteto parecido no mesmo gênero | critério determinístico |
| Decidir pares com **os dois nomes** no catálogo REFLORA da PB | **regra** (`pares.py`): mesmo `fonte_reflora_id` → sim, diferente → nao | 31 pares (27 sim, 4 nao), acerto por construção |
| Decidir pares com **algum nome fora** do catálogo da PB | **modelo** | 134 pares; não existe regra que acerte sempre |
| Célula de 250 m (UTM 25S) | parser (`carregar.py`) | conta exata |

Por que os 134 pares não têm regra: o catálogo da PB cobre só 411 dos 1.350 binômios coletados, e a outra fonte
disponível, a taxonomia do GBIF, **diverge da do REFLORA**. O GBIF junta nomes que o REFLORA mantém separados e
vice-versa. Usar "mesmo nome aceito no GBIF" como regra seria trocar a referência do projeto (`especie_catalogo`,
importado do REFLORA) por outra. O modelo recebe as duas opiniões por ferramenta e decide com as regras de desempate.

## 4. Contrato de ferramentas (B2)

Três ferramentas de domínio e `registrar`, montadas por `montar_tools()` em `enriquecedor.py`, com as descrições
lidas da especificação (`especificacoes/pobre.json` ou `especificacoes/boa.json`):

| Ferramenta | Parâmetros (required) | O que devolve |
|---|---|---|
| `consultar_catalogo` | `nome` | catálogo REFLORA da PB (arquivo do módulo `catalogo`): no catálogo ou não, aceito ou sinônimo, nome aceito, família, sinônimos; na spec boa, também as regras de desempate |
| `consultar_gbif` | `nome` | opinião do GBIF (lida do corpus): nome e espécie aceitos, status, ocorrências em JP |
| `buscar_semelhante` | `nome` (`limite` opcional) | nomes do catálogo com grafia parecida |
| `registrar` | `mesma_especie` (`sim`/`nao`/`indeterminado`), `confianca` (`alta`/`media`/`baixa`); `justificativa` opcional | encerra o item |

A referência entra por ferramenta e é lida de arquivo: nada de catálogo colado no prompt.

**O que muda entre as especificações:**

- `pobre`: o prompt de sistema só diz o que fazer e cada descrição só diz o que a ferramenta faz ("Consulta um nome
  no GBIF."). Sem regras de desempate.
- `boa`: o prompt dá o procedimento (catálogo para os dois nomes; GBIF obrigatório quando algum nome está fora do
  catálogo; `registrar` uma vez). Cada descrição diz **quando** usar a ferramenta e como ler a resposta (por exemplo,
  "fora do catálogo da PB não é evidência de espécies diferentes"). A ferramenta de catálogo devolve
  `especificacoes/regras_desempate.md`: oito regras em ordem de prioridade (variedade conta como a espécie; REFLORA
  liga → sim; REFLORA separa → nao; só o GBIF liga → sim com confiança média; nenhuma fonte decide → indeterminado).

**Teste de fumaça** (`execucoes/teste-fumaca/`, opção `--itens fumaca`): antes das execuções medidas, o laço foi
testado só com pares **fora** do gabarito. No primeiro teste, o modelo citou o GBIF na justificativa sem ter chamado
`consultar_gbif`. Isso motivou a única mudança na spec boa antes das medições: o passo "OBRIGATÓRIO chamar
`consultar_gbif` para os dois nomes" e a instrução de não citar o GBIF sem consultá-lo. A pasta guarda o segundo teste
(2 pares, já com a spec final); o primeiro foi sobrescrito. Nenhum item do gabarito foi usado para escrever ou ajustar
as especificações.

## 5. Laço, parada e robustez (B3)

`processar()` em `enriquecedor.py`, escrito à mão, sem framework de agente:

- Teto configurável (`--max-passos`, padrão 8). Estourou o teto → o item entra na saída como **não resolvido**, com
  `mesma_especie` vazio e `motivo_nao_resolvido` preenchido. Nenhum item some.
- **Lista branca:** só `consultar_catalogo`, `consultar_gbif` e `buscar_semelhante` executam; `registrar` é tratado à
  parte e validado (valor fora do enum volta como erro para o modelo corrigir).
- **Argumentos normalizados** (`normalizar_args()`): aceitam dict ou string JSON (parser `json`, nunca `eval` nem
  shell), espaços colapsados, sem acento e minúsculas nos enums, `true`/`yes` → `sim`, `indetermin…` → `indeterminado`.
- Parâmetro obrigatório ausente ou ferramenta inexistente voltam como mensagem de erro no histórico, e contam como
  chamada inválida.
- Resposta sem `tool_calls` recebe um lembrete ("chame registrar para encerrar") e conta um passo.
- Cada execução grava `saida.jsonl` (uma linha por item), `transcricoes.jsonl` (o histórico completo) e `meta.json`
  (modelo, digest, seed, hashes das especificações, commit, máquina, tempo total).

## 6. Modelo e máquina

- **Modelos:** `qwen3:1.7b` (Exec1, Exec2 e produção) e `gemma4:e2b` (Exec3, opcional), no Ollama 0.40.19, com
  tag fixa (o script recusa `:latest` ou modelo sem tag) e digest em cada `meta.json`. `temperature: 0`, `seed: 42`,
  modo thinking desligado. Mesmo assim a saída pode variar entre rodadas (ordem de threads na CPU).
- **Máquina:** máquina virtual com 6 vCPUs de um AMD Ryzen 5 3600, 15 GB de RAM, **sem GPU** (adaptador de vídeo
  VMware SVGA II): toda a inferência roda em CPU.

## 7. Gabarito e ordem dos commits

- 40 pares sorteados com seed fixa (`sortear_gabarito.py`, seed 20261201) entre os 134 que vão para o modelo.
- Rotulados à mão por Deivily Breno com `rotular.py`, seguindo `CRITERIOS_ROTULAGEM.md`. A referência é a Flora e
  Funga do Brasil; a justificativa e a ficha de cada rótulo estão em `evidencias_taxonomicas.md`.
- Distribuição: 29 `sim`, 10 `nao`, 1 `indeterminado`. **Baseline sem modelo:** responder sempre `sim` acerta 29/40 =
  72,5%. É contra esse número, e não contra zero, que a acurácia do modelo deve ser lida.
- Ordem no histórico do repositório:

| Commit | Conteúdo |
|---|---|
| `50f68b8` | Etapa 1: coletor, bruto, corpus, descartes, REGRAS.md |
| `8394f5b` | pares, sorteio, critérios de rotulagem, ferramenta de rotulagem |
| `e73b4f2` | **`gabarito.jsonl`, sozinho** |
| `8d65453` | evidências taxonômicas de cada rótulo |
| `7fb0d3e` | enriquecedor, especificações, medição, carga, esquema |
| commit seguinte | execuções, medições, `dados.jsonl`, seed, `regras_sem_modelo.py` e este relatório |

Nenhum arquivo de `execucoes/` existe em commit anterior a `e73b4f2`.

## 8. Medições (B4)

Números completos em `execucoes/MEDICOES.md` e em `execucoes/<rodada>/metricas.json`, todos regenerados por
`python3 medir.py exec1-pobre exec2-boa exec3-boa-gemma` a partir de `saida.jsonl`.

| Medida | Exec1 · `qwen3:1.7b` · spec pobre | Exec2 · `qwen3:1.7b` · spec boa | Exec3 · `gemma4:e2b` · spec boa |
|---|---|---|---|
| Formato válido | 39/40 | 40/40 | 40/40 |
| **Acurácia** | **17/40 = 42,5%** | **23/40 = 57,5%** | **30/40 = 75,0%** |
| Tempo total | 16,3 min | 18,2 min | 20,2 min |
| Passos por item | 3,17 | 2,08 | 4,95 |
| Não resolvidos | 1 | 0 | 0 |
| Chamadas inválidas | 0 | 0 | 0 |
| Itens que chamaram `consultar_gbif` | 1 | 3 | 40 |
| Itens que chamaram `buscar_semelhante` | 40 | 0 | 0 |

**Matriz de confusão** (linhas = gabarito, colunas = modelo):

| Exec1 · pobre | sim | nao | indet. | não resolvido |
|---|---|---|---|---|
| **sim** (29) | 11 | 17 | 0 | 1 |
| **nao** (10) | 4 | 6 | 0 | 0 |
| **indeterminado** (1) | 0 | 1 | 0 | 0 |

| Exec2 · boa | sim | nao | indet. | não resolvido |
|---|---|---|---|---|
| **sim** (29) | 20 | 5 | 4 | 0 |
| **nao** (10) | 6 | 3 | 1 | 0 |
| **indeterminado** (1) | 0 | 1 | 0 | 0 |

| Exec3 · gemma, boa | sim | nao | indet. | não resolvido |
|---|---|---|---|---|
| **sim** (29) | 29 | 0 | 0 | 0 |
| **nao** (10) | 10 | 0 | 0 | 0 |
| **indeterminado** (1) | 0 | 0 | 1 | 0 |

**Acurácia por confiança declarada:**

| Confiança | Exec1 · pobre | Exec2 · boa | Exec3 · gemma |
|---|---|---|---|
| alta | 13/23 | **20/26 (77%)** | 27/34 (79%) |
| media | 1/2 | 3/12 (25%) | 3/6 |
| baixa | 3/14 | 0/2 | — |

**Leitura:**

- A especificação boa ganha 6 itens (15 pontos percentuais) e elimina o não resolvido, mas **as duas execuções
  ficam abaixo do baseline "sempre sim" (72,5%)**. Em acurácia bruta, o modelo não paga o seu custo nesta tarefa.
- Na pobre, o modelo resolve a falta de procedimento chamando `buscar_semelhante` para os dois nomes em todos os 40
  itens e decide pela lista de nomes parecidos: 17 dos 29 `sim` viram `nao`.
- Na boa, o ganho vem quase todo da linha `sim`: 20 de 29 acertos. A linha `nao` piora: 6 de 10 viram `sim`.
- **A confiança declarada não é independente da decisão.** Na spec boa, `alta` aparece só junto com `sim` (20 de 26
  corretos, 77%), e `nao` vem sempre com `media` (3 de 9 corretos). A confiança repete a decisão em vez de avaliá-la.
  Os 77% do `sim`/`alta` ficam perto da taxa de `sim` do próprio gabarito (72,5%). Isso decide a regra de entrada da
  carga (§11).
- O procedimento da spec boa manda chamar `consultar_gbif` sempre que um nome está fora do catálogo. Isso vale para
  todos os 40 itens, mas o `qwen3:1.7b` o fez em **3**. Esse é o padrão de erro mais caro (§9).

**Exec3 (opcional): mesma spec, outro modelo.** Serve para separar o ganho da especificação do ganho do modelo.

- O `gemma4:e2b` **segue o procedimento**: consulta o catálogo e o GBIF para os dois nomes em todos os 40 pares
  (4,95 passos por item). Com isso acerta os 29 `sim`, inclusive os sete do erro persistente do qwen (§9).
- Mas **nunca responde `nao`**: os 10 pares `nao` do gabarito viram `sim`. As justificativas inventam a ligação, como
  "o GBIF liga os dois nomes, pois ambos são aceitos e pertencem à mesma família" (`par-0081`), ou "REFLORA liga os
  dois nomes" para *Olyra latifolia* × *Oryza latifolia* (`par-0122`), que o catálogo não liga.
- Os 75% ficam, portanto, a um item do baseline "sempre sim". O único ponto além dele é o par `indeterminado`.
  Precisão do `sim`: 29/39 (74%), igual à taxa de `sim` do gabarito. **O modelo novo resolve a aderência ao
  procedimento, mas não a discriminação.**
- Leitura do par Exec2 → Exec3: a especificação boa já pedia o que o gemma fez. O que mudou foi o modelo obedecer.
  O ganho medido (+7 itens) é do modelo, e vem todo da linha `sim`.

### Análise posterior: as mesmas regras, aplicadas por código

`regras_sem_modelo.py` aplica `regras_desempate.md` à risca, com as mesmas ferramentas que o modelo recebeu e sem
modelo nenhum. Foi escrito depois das execuções, só para medir, e nada nele foi ajustado ao gabarito. Resultado em
`execucoes/REGRAS_SEM_MODELO.md`:

| Quem aplica as regras | Acurácia |
|---|---|
| sempre `sim` (baseline) | 29/40 = 72,5% |
| `qwen3:1.7b`, spec pobre | 17/40 = 42,5% |
| `qwen3:1.7b`, spec boa | 23/40 = 57,5% |
| `gemma4:e2b`, spec boa | 30/40 = 75,0% (0 de 10 `nao`) |
| **código, mesmas regras e ferramentas** | **35/40 = 87,5%** (6 de 10 `nao`) |

A distância entre os modelos e 87,5% é **aderência ao procedimento**: a informação para acertar estava nas
ferramentas. O qwen não consulta o GBIF; o gemma consulta, mas não aplica a regra 7 ("só o GBIF separa → nao").
Os 5 erros que sobram para o código são **limite da informação**: em 4 deles o GBIF junta duas espécies
que a Flora e Funga do Brasil separa (*Dorstenia*, *Euphorbia*, *Trema*, *Trigonia*), e o catálogo da PB não tem o
nome que permitiria saber disso; o quinto é o único `indeterminado` do gabarito.

Nos 40 pares, as regras que usam o catálogo (2 a 4) nunca chegam a decidir, porque todo par do modelo tem pelo menos
um nome fora do catálogo. O que decide é "variedade da mesma espécie" (6 pares, sem erro) e a opinião do GBIF
(34 pares, 5 erros).

## 9. Análise de erros

Transcrições completas em `execucoes/exec2-boa/transcricoes.jsonl`.

### Erro 1 · `par-0094` *Eriotheca macrophylla* × *Luehea ochrophylla* (gabarito `nao`; Exec2 `sim`, confiança alta)

O modelo fez tudo o que a spec pede: consultou o catálogo e o GBIF para os dois nomes. As ferramentas devolveram
duas espécies aceitas distintas (*Eriotheca macrophylla* está no catálogo como nome aceito; o GBIF dá
*Luehea ochrophylla* como espécie aceita própria). Mesmo assim, ele registrou `sim` com a justificativa "REFLORA liga
os dois nomes, pois o catálogo REFLORA da PB dá o mesmo nome aceito para ambas". **A evidência citada não existe na
resposta da ferramenta.** O modelo recita a regra 2 das regras de desempate em vez de aplicá-la. A pobre acertou
(`nao`).

### Erro 2 · `par-0096` *Euphorbia cyathophora* × *Euphorbia heterophylla* (gabarito `nao`; as duas `sim`)

O catálogo diz que *E. heterophylla* é aceita na PB e que *E. cyathophora* não está no catálogo. O modelo não
consultou o GBIF e registrou `sim`, confiança alta: "a ligação é confirmada pela presença do mesmo nome aceito para
ambos na lista de sinônimos". Nenhuma lista de sinônimos devolvida contém *E. cyathophora*. É o mesmo padrão do Erro 1
(evidência afirmada que a ferramenta não deu), agora com uma fonte a menos consultada.

### Erro 3 · `par-0098` *Gymnanthemum amygdalinum* × *Vernonia condensata* (gabarito `sim`; Exec1 `sim`, Exec2 `nao`)

Um caso em que a spec boa **piorou** o resultado. Os dois nomes estão fora do catálogo da PB. O procedimento manda
chamar o GBIF nesse caso, e a regra 5 decidiria (o GBIF dá a mesma espécie aceita para os dois). O modelo chamou só o
catálogo e registrou `nao` com confiança média, sem justificativa. A pobre, que decidiu pelos nomes semelhantes,
acertou por um caminho que não generaliza.

### Erro persistente · `par-0006` *Aeschynomene viscidula* × *Ctenodon viscidulus* (gabarito `sim`; Exec1 e Exec2 `nao`)

Transferência de gênero: *Aeschynomene viscidula* é o basiônimo de *Ctenodon viscidulus*. Os dois nomes estão fora do
catálogo da PB, e só o GBIF liga os dois. Nas duas execuções do qwen o modelo nunca chama `consultar_gbif`: consulta o
catálogo, recebe "fora do catálogo" duas vezes e registra `nao`. O aviso "isso não prova que seja outra espécie", que
a ferramenta devolve em toda resposta negativa, não muda a decisão. **Dez dos 40 itens erram na Exec1 e na Exec2**, e
sete deles seguem esse padrão: os dois nomes fora do catálogo, o GBIF dá a mesma espécie aceita para os dois, e o
GBIF nunca é consultado (`par-0006`, `par-0015`, `par-0026`, `par-0058`, `par-0127`, `par-0139`, `par-0158`). A falha não é de
especificação (a boa manda consultar, com "OBRIGATÓRIO"), é de aderência do modelo ao procedimento. A Exec3
confirma: com a mesma spec, o `gemma4:e2b` consulta o GBIF e acerta os sete.

## 10. Uma decisão que muda (C4)

**ADR-0009 ("importar e congelar o catálogo de espécies") e a coluna `registro.especie_id`.** O catálogo importado
(`especie_catalogo`, 872 espécies da PB com nome popular) cobre **411 dos 1.350 binômios** que o GBIF registra em
João Pessoa. Hoje a incidência por espécie de R01/R02 agrega por `especie_id`, e o modelo de dados exige
`especie_id` para todo registro `identificado`. Com o catálogo atual, 70% dos nomes que a cidade já registrou não
têm `especie_id`. Nas telas, isso aparece como "não identificado" ou como espécies que não se somam.

A linha que eu mudaria: a importação do catálogo deixa de se limitar às espécies com nome popular. Passa a incluir
todo nome aceito ou sinônimo do REFLORA que apareça nas ocorrências de JP, e a tabela `especie_equivalencia` entra
no contrato do `mapa` como a forma de agregar nomes diferentes da mesma espécie antes de contar.

O repositório ainda não tem `PROJECT.md`, `PLAN` nem `CONTRATOS.md` do Flora. No documento de projeto que existe, a
linha que muda é a do `README.md`:

> **Dados:** gerados pelos usuários, com enriquecimento opcional de base botânica pública.

O que medi mostra que, para o `mapa`, a base botânica pública não é opcional. São 4.573 ocorrências georreferenciadas
em 341 células antes de qualquer usuário fotografar uma planta, e é por elas que se descobre que o catálogo não cobre
70% dos nomes da cidade. A linha passaria a ser: *"Dados: gerados pelos usuários sobre uma camada de referência
pública (ocorrências do GBIF, `ocorrencia_referencia`), com nomes agregados por espécie segundo o REFLORA
(`especie_equivalencia`)."*

## 11. Entrega ao projeto (B5)

**Produção:** spec boa, `qwen3:1.7b`, nos 134 pares do modelo (`execucoes/producao-boa/`): 61,8 min, 2,04 passos
por item, nenhuma chamada inválida, nenhum não resolvido. O GBIF foi consultado em 5 dos 134 pares, o mesmo padrão
das medições. Nos 40 pares do gabarito, a produção e a Exec2 (mesmo modelo e mesma spec, rodadas separadas)
concordam em 39.

**`dados.jsonl`** (`gerar_dados.py`): os 165 pares, nenhum perdido.

| Origem | sim | nao | indeterminado | Total |
|---|---|---|---|---|
| regra (catálogo REFLORA) | 27 | 4 | 0 | 31 |
| modelo (produção) | 77 (todos com confiança `alta`) | 35 (todos `media`) | 22 (12 `baixa`, 10 `media`) | 134 |

**Carga** (`carregar.py`): gera `seed/schema.sql` (os `CREATE TABLE`), `seed/ocorrencia_referencia.sql` (4.573
ocorrências em 341 células de 250 m) e `seed/especie_equivalencia.sql`, todos idempotentes (`ON CONFLICT … DO
UPDATE`). Esquema dos campos em `ESQUEMA.md`. `python3 carregar.py --testar-sqlite` carrega duas vezes seguidas sem
duplicar: 4.573 ocorrências e 31 equivalências.

**Carga em PostgreSQL 18.7** (container Docker descartável): `psql -v ON_ERROR_STOP=1 -f seed/schema.sql -f
seed/ocorrencia_referencia.sql -f seed/especie_equivalencia.sql`, duas vezes seguidas, sem erro. Resultado: 4.573
ocorrências (nenhum `gbif_id` duplicado) em 341 valores distintos de `celula_publica`, 1.584 delas com
`especie_catalogo_id`, e 31 equivalências (27 `true`, 4 `false`).

**Regra de entrada, decidida pela medição:** só entram em `especie_equivalencia` as 31 decisões por regra. As 134
decisões do modelo vão para `seed/revisao_pendente.jsonl`, com decisão, confiança e justificativa para quem revisar.
A confiança do modelo não serve de filtro: no gabarito, `alta` aparece só com `sim` e acerta 77%, perto da taxa de
`sim` do próprio gabarito. Aceitar esses pares sem revisão faria o mapa somar, em cerca de um par a cada quatro, as
ocorrências de duas espécies diferentes como se fossem uma.

**Confirmação do colega:** solicitada a Lucas Gabriel (módulo `catalogo`), que vai rodar o `carregar.py` e os seeds
por conta própria. A confirmação escrita será registrada aqui quando chegar.

## 12. Limites e próximo experimento

- **A conclusão medida é que, nesta tarefa, nenhum dos dois modelos locais se paga.** A regra escrita (variedade
  da mesma espécie, depois a espécie aceita pelo GBIF) acerta 87,5% e separa 6 dos 10 pares `nao`. O `qwen3:1.7b`
  fica abaixo do baseline nas duas especificações; o `gemma4:e2b` fica, na prática, no baseline, porque
  responde `sim` para tudo. A divisão do B1 deve mudar: regra para todo par em que ela decide, e modelo só para o
  que ela deixa em aberto (nos 40 pares do gabarito, a regra não deixou nenhum).
- **Os modelos recitam as regras em vez de aplicá-las**, chegando a afirmar evidência que a ferramenta não devolveu
  (`par-0094`, `par-0096` no qwen; `par-0081`, `par-0122` no gemma). Instrução mais forte ("OBRIGATÓRIO") não mudou
  o qwen (GBIF consultado em 3 de 40). O gemma consulta, mas fundir nomes é sempre a saída dele.
- **A informação disponível tem um teto.** Quando o GBIF junta espécies que a Flora e Funga do Brasil separa e o nome
  está fora do catálogo da PB, nenhuma ferramenta tem como mostrar a separação. Ampliar o catálogo (§10) ataca isso
  diretamente.
- **40 itens:** um item vale 2,5 pontos percentuais. As diferenças entre execuções (6 e 7 itens) são maiores que o
  ruído de um ou dois itens; diferenças menores que isso não deveriam ser lidas como ganho. Com só 10 pares `nao`,
  a capacidade de separar espécies é a medida mais frágil do conjunto.
- **Reprodutibilidade:** `temperature 0` e seed fixa, mas a inferência em CPU com várias threads pode variar entre
  rodadas: a produção e a Exec2 divergem em 1 dos 40 pares do gabarito. O digest do modelo e o hash das
  especificações estão em cada `meta.json`. Os `meta.json` da Exec1 e do teste de fumaça registram o commit
  `8d65453`, porque começaram antes do commit do enriquecedor; os da Exec2, da produção e da Exec3 registram o
  `7fb0d3e`. Em todos, os hashes das especificações são idênticos aos arquivos do `7fb0d3e`. Toda a cadeia (coletor → pares → sorteio → medição →
  dados → carga) foi regenerada do zero e reproduziu byte a byte os arquivos versionados.
- **Próximo experimento:** forçar a ordem no laço, recusando `registrar` enquanto `consultar_gbif` não tiver sido
  chamado para um nome fora do catálogo, e medir se o modelo passa a aplicar as regras ou só a recitá-las com mais
  evidência na mão. E incluir no catálogo os sinônimos da lista nacional, não só os da PB.
