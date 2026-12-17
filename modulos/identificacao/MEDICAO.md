# Medição da identificação (17/12/2026)

**A vazão cresce com os workers até o teto de 10 chamadas simultâneas, que nunca é ultrapassado. O
orçamento diário para exatamente no limite.** O grupo não fixou alvo para este módulo (8.2).

É a primeira medição: não há baseline anterior, e esta passa a ser a referência.

## Componente concorrente: workers com semáforo (4.7)

Contra o `plantnet-falso`, com 1 a 3 s de latência sorteada por chamada. A fila é enchida com os
workers parados e medida até esvaziar.

| Workers | Tarefas | Por minuto | Ganho | Pico de chamadas | p95 com a fila cheia | Repetidas |
|---|---|---|---|---|---|---|
| 1 | 60 | 31 | 1× | 1 | 113 s | 0 |
| 2 | 120 | 61 | 2× | 2 | 113 s | 0 |
| 4 | 240 | 118 | 3,8× | 4 | 118 s | 0 |
| 16 | 600 | 294 | 9,6× | 10 | 118 s | 0 |

- **Teto respeitado:** com 16 workers, o pico visto pelo `plantnet-falso` foi de 10, metade do limite de
  20 do Pl@ntNet.
- **Nada repetido:** o número de chamadas, o de resultados e a soma dos workers são iguais ao de tarefas.
- **O p95 com a fila cheia** depende do tamanho da fila, escolhido para cada rodada durar cerca de 2
  min. Não é o tempo que uma pessoa espera.

## Da fila até o resultado, com chegada constante

Uma foto a cada 2 s por 5 min, com 2 workers, o padrão do Compose:

| Tarefas | p50 | p95 | p99 | Máx. |
|---|---|---|---|---|
| 150 | 2,6 s | 3,6 s | 3,9 s | 3,9 s |

Dessa espera, 1 a 3 s são a latência simulada do provedor. Com 2 workers, a capacidade é de cerca de
61 por minuto: acima disso a fila cresce, e é preciso aumentar `--identificacao`.

## Orçamento diário

Orçamento de 50 para 100 tarefas, com 16 workers disputando as últimas reservas:

| Chamadas feitas | Concluídas | Adiadas para depois da 00:00 UTC |
|---|---|---|
| 50 | 50 | 50 |

## Condições e limites

**Máquina:** AMD Ryzen 9 9900X3D, 24 threads, 31 GB visíveis no WSL 2, Docker 29.8.2. Código do
commit `0111241`. O gerador de carga e o servidor dividem a máquina, sem rede nem túnel no meio.
**Stack:** `flora-medicao`, um projeto do Compose à parte, com banco e fotos próprios e o
`plantnet-falso` no lugar do Pl@ntNet. O stack da demo ficou no ar, sem uso, na mesma máquina.
O Pl@ntNet real não foi medido sob carga, para não gastar a cota: a latência de 1 a 3 s é a suposição
do grupo (4.7). Em dois testes avulsos no mesmo dia, do envio ao resultado, o serviço real levou 3,0 s e 5,2 s.

## Para repetir

```bash
M="uv run --all-packages --group carga python infra/medicao/medir.py"
$M subir
$M captura captura-vazao identificacao identificacao-chegada orcamento
$M derrubar   # apaga só o stack de medição
```

A identificação usa as fotos que a captura deixou, por isso as duas rodam juntas.
