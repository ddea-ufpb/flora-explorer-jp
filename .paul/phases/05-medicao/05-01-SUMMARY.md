---
phase: 05-medicao
plan: 01
completed: 2026-12-17
type: Summary
about: "Flora Explorer JP"
---

# 05-01 SUMMARY: medição dos quatro módulos

**Os quatro módulos têm relatório de desempenho, com todos os alvos atendidos e o componente concorrente da captura e da identificação provado sob carga.** PR #25. A carga revelou um defeito no armazenamento de fotos, corrigido no mesmo PR. O teste no celular continua sem ser feito.

## Critérios de aceitação

| AC | Resultado |
|---|---|
| AC-1 Stack isolado | Pass. Recusa comprovada contra o stack da demo; cota e dados da demo iguais antes e depois |
| AC-2 Captura | Pass. p95 de 19 ms no envio (alvo: 2 s); 918, 1.553 e 2.170 fotos/min com 1, 2 e 4 workers |
| AC-3 Identificação | Pass. Pico de 10 chamadas com 16 workers; orçamento de 50 parou em 50; nada repetido |
| AC-4 Catálogo e mapa | Pass. p95 de 5 ms no catálogo e de até 160 ms no mapa (alvo: 300 ms), sem mudança relevante desde 15/12 |
| AC-5 Relatórios | Pass. `modulos/*/MEDICAO.md`, com os dados brutos em `infra/medicao/resultados/` |
| Checkpoint: celular real | **Não feito** |

## Defeito encontrado e corrigido
Num stack novo, parado por cerca de 5 min sem receber foto, os metadados do SeaweedFS ocupavam os 4 volumes permitidos. Daí em diante, todo envio respondia 503. O `infra/s3/iniciar.sh` agora reserva volumes para as fotos ao iniciar e permite 8 volumes. Testado do defeito à correção, inclusive numa instalação já quebrada.

## Desvios do plano
- **`infra/s3/iniciar.sh` não estava no plano.** Incluído com aprovação do usuário.
- **A primeira medição da captura foi descartada:** todos os envios falharam, pelo defeito acima. Catálogo e mapa são da primeira rodada (`5882da7`); captura e identificação, da segunda (`0111241`). O código dos módulos é o mesmo.
- **Cada usuário envia uma foto a cada 5 a 15 s**, e não a cada segundo: ritmo de quem fotografa.

## Revisão
/code-review: 6 achados, todos corrigidos. Os principais:
- um `DATABASE_URL` no `.env` levaria a medição, com os TRUNCATE dela, ao banco da demo (não aconteceu: a variável não estava definida);
- o SeaweedFS podia desistir da reserva antes de o volume server se registrar;
- uma medição que contradissesse o que deveria provar terminava com sucesso.

## Pendências
- **Celular real:** câmera, GPS, modo avião e instalação sem prova em aparelho.
- **Com o grupo (8.3):** vídeo de reserva, teste de aceitação com alguém de fora e a decisão contra a sugestão do agente.
- Leituras isoladas de 2 s: só no encerramento do gerador; não foi isolado com outra ferramenta.
