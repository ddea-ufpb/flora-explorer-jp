# Medições (gerado por `medir.py`)

Gabarito: 40 pares rotulados à mão · distribuição {'sim': 29, 'nao': 10, 'indeterminado': 1}.
Baseline sem modelo: responder sempre `sim` acerta 29/40 = 72.5%.

| Medida | exec1-pobre | exec2-boa | exec3-boa-gemma |
|---|---|---|---|
| Modelo | `qwen3:1.7b` | `qwen3:1.7b` | `gemma4:e2b` |
| Especificação | pobre | boa | boa |
| Formato válido | 39/40 | 40/40 | 40/40 |
| Acurácia | 17/40 = 42.5% | 23/40 = 57.5% | 30/40 = 75.0% |
| Tempo total | 16.3 min | 18.2 min | 20.2 min |
| Passos por item | 3.17 | 2.08 | 4.95 |
| Não resolvidos | 1 | 0 | 0 |
| Chamadas inválidas | 0 | 0 | 0 |
| Itens que chamaram consultar_gbif | 1 | 3 | 40 |
| Itens que chamaram buscar_semelhante | 40 | 0 | 0 |
| Confiança declarada | alta: 23, baixa: 14, media: 2, None: 1 | alta: 26, baixa: 2, media: 12 | alta: 34, media: 6 |

## Matriz de confusão · exec1-pobre (linhas = gabarito, colunas = modelo)

| gabarito \ modelo | sim | nao | indeterminado | não resolvido |
|---|---|---|---|---|
| **sim** | 11 | 17 | 0 | 1 |
| **nao** | 4 | 6 | 0 | 0 |
| **indeterminado** | 0 | 1 | 0 | 0 |

## Matriz de confusão · exec2-boa (linhas = gabarito, colunas = modelo)

| gabarito \ modelo | sim | nao | indeterminado | não resolvido |
|---|---|---|---|---|
| **sim** | 20 | 5 | 4 | 0 |
| **nao** | 6 | 3 | 1 | 0 |
| **indeterminado** | 0 | 1 | 0 | 0 |

## Matriz de confusão · exec3-boa-gemma (linhas = gabarito, colunas = modelo)

| gabarito \ modelo | sim | nao | indeterminado | não resolvido |
|---|---|---|---|---|
| **sim** | 29 | 0 | 0 | 0 |
| **nao** | 10 | 0 | 0 | 0 |
| **indeterminado** | 0 | 0 | 1 | 0 |
