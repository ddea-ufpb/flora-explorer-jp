# Medição do catálogo (17/12/2026)

**As leituras respondem em 5 ms no p95, contra o alvo de 300 ms (QUESTIONARIO 8.2).**

20 usuários, espera de 0,5 a 1,5 s entre pedidos, 1 min de aquecimento descartado e 5 min de medição,
com os mesmos 6.045 registros sintéticos de 200 autores do [baseline](carga/BASELINE.md).

| Rota | Pedidos | Erros | p50 | p95 | p99 | Máx. |
|---|---|---|---|---|---|---|
| `GET /catalogo/meu` | 2.706 | 0 | 4 ms | 5 ms | 6 ms | 2.066 ms |
| `GET /catalogo/coletivo` | 1.276 | 0 | 5 ms | 6 ms | 7 ms | 2.068 ms |
| `GET /catalogo/especies/{id}` | 1.941 | 0 | 3 ms | 4 ms | 5 ms | 16 ms |
| Total | 5.923 | 0 | 4 ms | 5 ms | 6 ms | 2.068 ms |

**Alvo de p95 abaixo de 300 ms: atendido.** Vazão de 19,9 pedidos por segundo, limitada pela espera
dos usuários.

## Comparação com o baseline (p95)

| Rota | 15/12 | 17/12 |
|---|---|---|
| `GET /catalogo/meu` | 5 ms | 5 ms |
| `GET /catalogo/coletivo` | 7 ms | 6 ms |
| `GET /catalogo/especies/{id}` | 5 ms | 4 ms |
| Total | 6 ms | 5 ms |

Sem mudança relevante: a diferença é de 1 ms.

**Máximos de 2 s:** As leituras de cerca de 2 s saíram todas no instante em que o Locust encerrou,
e nenhuma no meio da medição. No banco, nenhuma consulta de leitura passou de 0,5 s. O indício é de
efeito do encerramento do gerador, e não do serviço; não foi isolado com outro gerador.

## Componente concorrente (5.5)

Não faz parte desta carga. A prova é o teste `test_50_e1_simultaneos_uma_primeira_descoberta`, em
[`tests/test_concorrencia.py`](tests/test_concorrencia.py), que roda no CI.

## Condições e limites

**Máquina:** AMD Ryzen 9 9900X3D, 24 threads, 31 GB visíveis no WSL 2, Docker 29.8.2. Código do
commit `5882da7`. O gerador de carga e o servidor dividem a máquina, sem rede nem túnel no meio.
**Stack:** `flora-medicao`, um projeto do Compose à parte, com banco e fotos próprios e o
`plantnet-falso` no lugar do Pl@ntNet. O stack da demo ficou no ar, sem uso, na mesma máquina.
Numa máquina mais lenta ou pelo túnel, os números serão outros.

## Para repetir

```bash
M="uv run --all-packages --group carga python infra/medicao/medir.py"
$M subir
$M catalogo
$M derrubar   # apaga só o stack de medição
```
