# Medição da captura (17/12/2026)

**O envio responde em 19 ms no p95, contra o alvo de 2 s (QUESTIONARIO 8.2). A compressão cresce com o
número de workers e trata cada foto uma única vez.**

É a primeira medição deste módulo: não há baseline anterior, e esta passa a ser a referência.

## Envio até o `202`

20 usuários, cada um enviando uma foto a cada 5 a 15 s, com 1 min de aquecimento descartado e 5 min
de medição. Fotos JPEG sintéticas de 2048 × 1536, o lado maior que a PWA envia, com 594 KB.

| Rota | Pedidos | Erros | p50 | p95 | p99 | Máx. |
|---|---|---|---|---|---|---|
| `POST /registros` | 596 | 0 | 17 ms | 19 ms | 23 ms | 26 ms |

**Alvo de p95 abaixo de 2 s: atendido.** A taxa foi de 2 fotos por segundo, definida pela espera
dos usuários; não é a capacidade máxima.

## Fila de compressão

Durante a mesma carga, com 2 workers, o padrão do Compose:

| | p50 | p95 | p99 | Máx. |
|---|---|---|---|---|
| Espera até um worker pegar | 0,45 s | 0,91 s | 0,96 s | 0,99 s |
| Envio até a foto comprimida | 0,52 s | 0,99 s | 1,05 s | 1,07 s |

A espera é quase toda a pausa de 1 s que o worker faz quando acha a fila vazia, e não
congestionamento.

## Componente concorrente: workers de compressão (3.6)

800 fotos na fila com os workers parados; depois, medido do primeiro início até a última conclusão.

| Workers | Tempo | Fotos por minuto | Ganho | Fotos por worker | Repetidas |
|---|---|---|---|---|---|
| 1 | 52,3 s | 918 | 1× | 800 | 0 |
| 2 | 30,9 s | 1.553 | 1,7× | 400 | 0 |
| 4 | 22,1 s | 2.170 | 2,4× | 200 | 0 |

**Cada foto uma vez só:** a soma das tarefas feitas pelos workers é igual ao número de fotos, e cada
foto gerou exatamente uma tarefa de identificação. Nenhuma ficou para trás.

De 2 para 4 workers o ganho é menor. Os workers são threads de um processo Python, o que é uma causa
provável, mas não foi isolada.

## Defeito encontrado

Num stack novo que passava minutos sem receber foto, todo envio respondia 503: os metadados do
SeaweedFS ocupavam os 4 volumes permitidos, e não sobrava nenhum para as fotos. Apareceu na primeira
tentativa desta medição, que foi descartada. Corrigido em `infra/s3/iniciar.sh`, que agora reserva
volumes para as fotos ao iniciar. Os números acima são de um stack com a mesma reserva, então
feita pelo `medir.py`.

## Condições e limites

**Máquina:** AMD Ryzen 9 9900X3D, 24 threads, 31 GB visíveis no WSL 2, Docker 29.8.2. Código do
commit `0111241`. O gerador de carga e o servidor dividem a máquina, sem rede nem túnel no meio.
**Stack:** `flora-medicao`, um projeto do Compose à parte, com banco e fotos próprios e o
`plantnet-falso` no lugar do Pl@ntNet. O stack da demo ficou no ar, sem uso, na mesma máquina.
Numa máquina mais lenta ou pelo túnel, os números serão outros. As fotos são
sintéticas: uma foto real pode ser mais pesada.

## Para repetir

```bash
M="uv run --all-packages --group carga python infra/medicao/medir.py"
$M subir
$M captura captura-vazao
$M derrubar   # apaga só o stack de medição
```
