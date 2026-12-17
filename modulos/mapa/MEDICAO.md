# Medição do mapa (17/12/2026)

**Todas as leituras ficam abaixo de 300 ms no p95, também durante o recálculo (QUESTIONARIO 6.4 e 8.2).**

20 usuários, espera de 0,5 a 1,5 s entre pedidos, 1 min de aquecimento descartado e 5 min de medição.
Mesmos dados do [baseline](carga/BASELINE.md): 6.045 registros sintéticos em 330 células, 300 delas
visíveis, mais as 4.573 ocorrências do GBIF. Sem tiles.

**Parado:** sem evento chegando; o agregado é refeito só a cada 60 s.
**Com eventos:** cerca de 5 E1 por segundo, e o agregado é refeito logo depois de cada leva.

| Rota | p50 parado | p50 com eventos | p95 parado | p95 com eventos | p99 parado | p99 com eventos |
|---|---|---|---|---|---|---|
| `/mapa/celulas` (cidade inteira) | 100 ms | 110 ms | 150 ms | 160 ms | 180 ms | 200 ms |
| `/mapa/celulas?bbox` (área visível) | 8 ms | 8 ms | 42 ms | 49 ms | 57 ms | 71 ms |
| `/mapa/referencia` | 68 ms | 70 ms | 91 ms | 98 ms | 110 ms | 120 ms |

Leituras: 5.672 paradas e 5.610 com eventos, sem erro. `POST /eventos` durante a medição: p95 de 42 ms.
**Alvo de p95 abaixo de 300 ms: atendido nos dois casos.**

## Componente concorrente: recálculo em segundo plano (6.4)

O recálculo contínuo somou até 10 ms ao p95 das leituras: elas não ficam bloqueadas. Que nenhuma
leitura vê estado parcial é conferido pelos testes do módulo, no CI.

## Comparação com o baseline (p95)

| Rota | 15/12 parado | 17/12 parado | 15/12 com eventos | 17/12 com eventos |
|---|---|---|---|---|
| `/mapa/celulas` (cidade inteira) | 150 ms | 150 ms | 160 ms | 160 ms |
| `/mapa/celulas?bbox` (área visível) | 45 ms | 42 ms | 48 ms | 49 ms |
| `/mapa/referencia` | 110 ms | 91 ms | 100 ms | 98 ms |

Sem mudança relevante.

**Leituras isoladas de 2 s:** o baseline as registrou sem explicação, e elas voltaram no cenário
parado (2 leituras). As leituras de cerca de 2 s saíram todas no instante em que o Locust encerrou,
e nenhuma no meio da medição. No banco, nenhuma consulta de leitura passou de 0,5 s. O indício é de
efeito do encerramento do gerador, e não do serviço; não foi isolado com outro gerador. As do baseline não guardaram o horário, então não dá para confirmar
que a causa é a mesma.

## Condições e limites

**Máquina:** AMD Ryzen 9 9900X3D, 24 threads, 31 GB visíveis no WSL 2, Docker 29.8.2. Código do
commit `5882da7`. O gerador de carga e o servidor dividem a máquina, sem rede nem túnel no meio.
**Stack:** `flora-medicao`, um projeto do Compose à parte, com banco e fotos próprios e o
`plantnet-falso` no lugar do Pl@ntNet. O stack da demo ficou no ar, sem uso, na mesma máquina.
A cidade inteira continua sendo a leitura mais cara. Numa máquina mais lenta ou pelo túnel, os
números serão outros.

## Para repetir

```bash
M="uv run --all-packages --group carga python infra/medicao/medir.py"
$M subir
$M mapa
$M derrubar   # apaga só o stack de medição
```
