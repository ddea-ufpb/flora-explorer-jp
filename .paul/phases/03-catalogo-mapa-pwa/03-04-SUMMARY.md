---
phase: 03-catalogo-mapa-pwa
plan: 04
completed: 2026-12-17
type: Summary
about: "Flora Explorer JP"
---

# 03-04 SUMMARY: PWA parte 2

**A planta identificada aparece no catálogo da pessoa, tem página própria e entra no mapa da cidade. As 7 telas da fatia mínima estão prontas, e a Fase 3 termina aqui.** PR #23. O app ainda não foi aberto num celular de verdade.

## Critérios de aceitação

| AC | Resultado |
|---|---|
| AC-1 Minhas espécies | Pass |
| AC-2 Todas da cidade | Pass |
| AC-3 Espécie | Pass |
| AC-4 Mapa | Pass |
| AC-5 Lista equivalente | Pass |
| AC-6 Fundo do OpenStreetMap | Pass (Referer só com a origem; mapa real conferido em imagem) |
| AC-7 Rede, erro e sessão | Pass |
| AC-8 Acessível e provado no CI | Pass (vermelho em aa333fe, desfeito em b333c28) |

O usuário aprovou o visual em 17/12.

## Decisões
- A sessão tem trava própria: ler o catálogo não espera um envio lento.
- Se o catálogo recusar a sessão antes de ela vencer, a leitura usa uma provisória, só na memória. A da pessoa nunca é trocada por causa de uma leitura.
- Célula em círculo no zoom da cidade e no quadrado real de 250 m a partir do zoom 15.
- O lugar em palavras é a distância e a direção até o Centro (ponto aproximado): o projeto não tem base de bairros.
- O e2e carrega os dados da demo e falha se algum pedido sair para a internet.

## Desvios do plano
- Nenhum de escopo. A skill opcional dataviz não foi usada.

## Revisões
- /security-review: nenhum achado alto ou médio.
- /code-review: 8 achados, corrigidos em 3c8eea6. Os principais:
  - tela branca se o arquivo do mapa não carregasse, ou na lista em Chrome anterior ao 110;
  - uma recusa do catálogo trocava a sessão e cortava a pessoa das próprias fotos;
  - de perto, o toque só valia perto do centro da célula;
  - com a sessão vencida, a espécie dizia "Ainda não encontrada".
- Achado na conferência das imagens: "Ver no mapa" não centralizava a célula (cf875a2).

## Verificação
- Vitest 94, Playwright 14 (28/28 com repetição dupla), `fluxo.py` ok a partir do banco limpo.

## Pendências
- **Celular real** (AC-8 do 03-03): câmera, GPS, modo avião e HTTPS sem prova em aparelho.
- **Pl@ntNet real na máquina da demo:** `PLANTNET_CHAVE` e `PLANTNET_URL` no `.env`. Esta máquina usa o plantnet-falso.
- Teste manual com TalkBack (resposta 4.7).

## Próximo
- Fase 5: medição e fechamento. A Fase 4 ficou fora da entrega de 17/12.
