# Gabarito de fotos da identificação (QUESTIONARIO 4.2)

40 fotos públicas de 31 espécies de plantas de João Pessoa, usadas para calibrar o limiar de
confiança da identificação. Substitui as fotos que o grupo tiraria à mão, por decisão do grupo com
o professor (06/12/2026).

## De onde vêm

- **Fonte:** GBIF, conjunto *iNaturalist Research-grade Observations*
  (`datasetKey 50c9509d-22c7-4a22-a47d-8c48425ef4a7`): observações em que a comunidade do
  iNaturalist concordou com a espécie.
- **Recorte:** plantas vasculares identificadas até espécie, no bbox de João Pessoa, com foto.
- **Licença:** só fotos CC0 ou CC-BY 4.0 (39 CC-BY e 1 CC0). CC-BY-NC fica de fora.
- **O que fica no repositório:** a URL da foto, a licença, o **crédito** do autor (a CC-BY exige
  atribuição) e o link da observação original. As fotos em si não são copiadas.

## Composição

| | Fotos |
|---|---|
| Espécies do catálogo REFLORA da PB | 34 (29 espécies) |
| Espécies fora do catálogo da PB (testam o caminho `nao_identificado`, 4.3) | 6 |
| Total | 40 (31 espécies) |

Todas as miniaturas foram conferidas a olho: nenhuma tem rosto ou fachada. Seis candidatas foram
excluídas ou preteridas, cada uma com o motivo, em `EXCLUIDAS` no [`selecionar.py`](selecionar.py).

## Campos de `fotos.jsonl`

| Campo | Significado |
|---|---|
| `id` | `foto-NN`, estável |
| `gbif_id`, `observacao` | ocorrência no GBIF e link da observação no iNaturalist |
| `especie`, `familia` | espécie conferida pela comunidade: é o rótulo do gabarito |
| `foto_url` | URL da foto (o tamanho pode ser trocado de `original` para `medium`) |
| `licenca`, `credito` | licença da foto e autor a ser creditado |
| `data` | data da observação |
| `no_catalogo_pb` | se a espécie está em `especie_catalogo` |

## Limites (declarados)

- **Possível contaminação.** O Pl@ntNet pode ter usado fotos do iNaturalist ou do GBIF no treino ou
  na base de comparação. Se usou, ele acerta mais nessas fotos do que em fotos novas, e o limiar
  calibrado aqui sai otimista. Sem fotos próprias para comparar, isso fica registrado como limite da
  medição, e o limiar é revisto com os primeiros registros reais.
- **O rótulo é da comunidade do iNaturalist**, não do grupo. O grau de pesquisa exige concordância
  da comunidade, mas não é verificação de especialista.
- **O GBIF muda com o tempo:** rodar o `selecionar.py` de novo pode trazer outras observações. A
  seleção usada é a de `fotos.jsonl`.
