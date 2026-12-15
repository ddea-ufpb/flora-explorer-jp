---
phase: 03-catalogo-mapa-pwa
plan: 01
completed: 2026-12-15
type: Summary
about: "Flora Explorer JP"
---

# 03-01 SUMMARY: Catálogo

**O catálogo consome E1 e E3 por workers e serve o catálogo pessoal, o coletivo, o detalhe da espécie e o C8.** PR #20.

## Critérios de aceitação

| AC | Resultado |
|---|---|
| AC-1 E1 uma única vez | Pass |
| AC-2 Reidentificação e ordem | Pass |
| AC-3 E3 remove e recalcula | Pass |
| AC-4 Concorrência (50 E1; repetidos + E3) | Pass, depois de corrigir um deadlock |
| AC-5 Rotas da PWA | Pass |
| AC-6 C8 | Pass |
| AC-7 Ponta a ponta e prova de vermelho | Pass (vermelho em ad16d7c, desfeito em 5eba621) |

## O que foi feito
- Migração `002_catalogo_pessoal`: `evento` (fila), `contribuicao`, `descoberta_pessoal`, `registro_apagado`.
- `POST /eventos`, workers `flora_catalogo.trabalhadores`, rotas C10, `GET /interno/especies` (C8).
- Compose: serviço `catalogo-trabalhadores`. E2E: a espécie entra no catálogo e some com o DELETE (local: 4,2 s e 2,0 s).
- `CONTRATOS.md`: C10, E1 depois do E3, campo opcional `sintetico`, texto do C4 igual ao implementado.

## Decisões
- Os pares (explorador, espécie) são travados antes de mudar a contribuição.
- Totais por consulta, sem contador.
- A fila guarda só os campos que o catálogo usa e os esvazia depois de aplicar.

## Desvios do plano
- **Deadlock entre E1 e E3**, achado pelo teste de concorrência: a FK da descoberta esperava a linha que o E3 apagava. Corrigido pela ordem das travas.
- **Sem limite de 5 tentativas:** o plano mandava o evento para `falhou` depois da 5ª. A revisão mostrou que isso perderia uma remoção para sempre. Falha passageira agora tenta sem limite, com espera de até 5 min; só erro definitivo (espécie fora do catálogo) vira `falhou`.

## Revisões
- /security-review: nenhum achado.
- /code-review: 3 achados, todos corrigidos com teste (E3 descartado; dado pessoal em E1 que falha depois do E3; data extrema travando a fila).

## Verificação
- 85 testes no catálogo; captura 162, identificação 102, mapa 22.
- Concorrência: 107 rodadas limpas antes da revisão (37 com a CPU sob carga) e 15 depois dela.

## Falhas não explicadas
- `test_concorrencia` falhou 1 vez em 20 logo depois da correção do deadlock, sem a saída guardada. O log do banco não mostra deadlock depois da correção, e a falha não voltou.
- Um teste da identificação (não alterada) falhou 1 vez localmente e passou nas 4 seguintes.

## Próximo
- 03-02 (mapa): consome E1, E3 e C8. Copiar as correções da revisão: ordem das travas, E3 sem limite de tentativas, datas limitadas.
- Deivily revisar as mudanças do `CONTRATOS.md`.
