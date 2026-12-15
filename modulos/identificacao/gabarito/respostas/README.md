# Respostas gravadas do Pl@ntNet

Aqui ficam as respostas reais do Pl@ntNet às 40 fotos do gabarito, uma por arquivo
(`foto-NN.json`, com `{id, status, resposta}`), sem as imagens de referência (QUESTIONARIO 4.4).

Gravadas em 11/12/2026 por Lucas Gabriel, com a conta do grupo: as 40 vieram com status 200 e
nenhuma contém a chave. Os testes unitários e o `plantnet-falso` continuam usando respostas
sintéticas com a mesma estrutura (`src/flora_identificacao/respostas_plantnet.py`), porque o CI não
tem chave (4.6).

## Calibração (11/12/2026)

Saída do `calibrar.py`:

| Limiar | Identificadas | Certas | Precisão | Cobertura |
|---|---|---|---|---|
| 0,30 | 32 | 27 | 84% | 80% |
| 0,35 | 32 | 27 | 84% | 80% |
| 0,40 | 32 | 27 | 84% | 80% |
| 0,45 | 30 | 25 | 83% | 75% |
| 0,50 | 28 | 23 | 82% | 70% |
| 0,55 | 27 | 22 | 81% | 68% |
| 0,60 | 25 | 21 | 84% | 62% |
| 0,65 | 24 | 20 | 83% | 60% |
| 0,70 | 22 | 19 | 86% | 55% |
| **0,75** | **17** | **16** | **94%** | **42%** |
| 0,80 | 14 | 13 | 93% | 35% |
| 0,85 | 13 | 12 | 92% | 32% |
| 0,90 | 12 | 11 | 92% | 30% |

**Limiar escolhido: 0,75**, o menor com precisão ≥ 90% (critério da resposta 4.2), aprovado pelo
grupo em 11/12. Vale para `LIMIAR` no Compose, no `.env.example` e no padrão do código. Limites
declarados:
- a cobertura cai de 70% (com 0,50) para 42%: mais da metade das fotos vira `nao_identificado`;
- a amostra é pequena: são 16 acertos em 17 identificadas, e mais um erro levaria a precisão a 89%;
- o script não resolve pelo catálogo (C5/C6), então um nome de fora da PB com score alto conta aqui
  como identificado, e no sistema ele seria `nao_identificado`;
- o Pl@ntNet pode ter visto essas fotos do iNaturalist no treino ([README do gabarito](../README.md)),
  e nesse caso o limiar está otimista. Ele é revisto com os primeiros registros reais.

Com a chave no `.env` (nunca no repositório):

```bash
uv run --package flora-identificacao python modulos/identificacao/gabarito/gravar_respostas.py
uv run python modulos/identificacao/gabarito/calibrar.py
```

Para regravar: o primeiro gasta 40 identificações da cota do dia e não refaz o que já foi gravado. O segundo
imprime precisão e cobertura de 0,30 a 0,90 e o menor limiar com precisão ≥ 90%, que vai para
`LIMIAR`.
