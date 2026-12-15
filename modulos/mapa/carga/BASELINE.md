# Baseline do mapa (15/12/2026)

Primeira medição, para comparação. A oficial é da Fase 5 (QUESTIONARIO 6.4 e 8.2).

**Condições:** 20 usuários, espera de 0,5 a 1,5 s entre pedidos, 1 min de aquecimento descartado e 5
min de medição. Locust 2.48.0 na mesma máquina do Compose (Docker Desktop no WSL 2), um processo
uvicorn. AMD Ryzen 9 9900X3D, 24 threads, 31 GB visíveis no WSL. Código do commit `55ffdb5`. Sem tiles.

**Dados:** `infra/demo/carga.py --volume baseline --rodada 1`: 6.045 registros sintéticos em 330
células, 300 delas visíveis, mais as 4.573 ocorrências do GBIF em 341 células.

**Parado:** sem evento chegando; o agregado é refeito só a cada 60 s.
**Com eventos:** cerca de 5 E1 por segundo, e o agregado é refeito logo depois de cada leva.

| Rota | p50 parado | p50 com eventos | p95 parado | p95 com eventos | p99 parado | p99 com eventos |
|---|---|---|---|---|---|---|
| `/mapa/celulas` (cidade inteira) | 110 ms | 110 ms | 150 ms | 160 ms | 180 ms | 190 ms |
| `/mapa/celulas?bbox` | 8 ms | 8 ms | 45 ms | 48 ms | 66 ms | 69 ms |
| `/mapa/referencia` | 72 ms | 72 ms | 110 ms | 100 ms | 130 ms | 120 ms |

Leituras: 5.651 paradas e 5.616 com eventos, sem erro. `POST /eventos` durante a medição: p95 de 47
ms. **Alvo de p95 abaixo de 300 ms: atendido nos dois casos.** O recálculo somou até 10 ms ao p95.

**Pontos de atenção:**
- As duas medições têm leituras isoladas de cerca de 2 s (máximos de 2.010 ms parado e 1.970 ms com
  eventos). Como aparecem também sem eventos, o recálculo por evento não as explica. A causa não foi
  investigada.
- A cidade inteira é a leitura mais cara. A PWA deve pedir a área visível (`bbox`).
- Gerador e servidor dividem a máquina, sem rede nem túnel no meio. Na máquina da demo os números
  serão outros.

Para repetir, veja o começo do [`locustfile.py`](locustfile.py).
