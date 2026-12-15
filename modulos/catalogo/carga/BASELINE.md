# Baseline do catálogo (15/12/2026)

Primeira medição, para comparação. A oficial é da Fase 5 (QUESTIONARIO 8.2).

**Condições:** 20 usuários, espera de 0,5 a 1,5 s entre pedidos, 1 min de aquecimento descartado e 5
min de medição. Locust 2.48.0 na mesma máquina do Compose (Docker Desktop no WSL 2), um processo
uvicorn. AMD Ryzen 9 9900X3D, 24 threads, 31 GB visíveis no WSL. Código do commit `55ffdb5`.

**Dados:** `infra/demo/carga.py --volume baseline --rodada 1`, com 6.045 registros sintéticos de 200
autores.

| Rota | Pedidos | Erros | p50 | p95 | p99 | Máx. |
|---|---|---|---|---|---|---|
| `GET /catalogo/meu` | 2.603 | 0 | 4 ms | 5 ms | 6 ms | 10 ms |
| `GET /catalogo/coletivo` | 1.269 | 0 | 5 ms | 7 ms | 7 ms | 8 ms |
| `GET /catalogo/especies/{id}` | 1.983 | 0 | 4 ms | 5 ms | 5 ms | 14 ms |
| Total | 5.855 | 0 | 4 ms | 6 ms | 7 ms | 14 ms |

Vazão: 19,9 pedidos/s, limitada pela espera dos usuários; não é a capacidade máxima. **Alvo de p95
abaixo de 300 ms: atendido.**

**Limites:** gerador e servidor dividem a máquina, sem rede nem túnel no meio. A máquina é bem mais
rápida que um notebook comum: na da demo os números serão outros.

Para repetir, veja o começo do [`locustfile.py`](locustfile.py).
