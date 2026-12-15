---
phase: 03-catalogo-mapa-pwa
plan: 02
completed: 2026-12-15
type: Summary
about: "Flora Explorer JP"
---

# 03-02 SUMMARY: Mapa

**O mapa público mostra os registros por célula de 250 m com k ≥ 3 e atraso, mais a camada do GBIF, e a demo tem carga sintética.** PR #21.

## Critérios de aceitação

| AC | Resultado |
|---|---|
| AC-1 Eventos uma vez, remoção nunca perdida | Pass (limite inferior das datas mudou, ver desvios) |
| AC-2 k ≥ 3 e atraso | Pass |
| AC-3 Formato das camadas | Pass |
| AC-4 Recálculo concorrente | Pass (20 rodadas seguidas) |
| AC-5 Cópia das espécies (C8) | Pass |
| AC-6 Ponta a ponta e prova de vermelho | Pass (vermelho em e5cd4da, desfeito em 4924c8e) |
| AC-7 Carga da demo | Pass: 24 células visíveis, 8 escondidas, nada depois de apagar |
| AC-8 Baseline | Pass: pior p95 de 160 ms no mapa e 7 ms no catálogo (alvo: 300 ms) |

## O que foi feito
- Migração `002_agregado_celula`, `POST /eventos`, workers (eventos, recálculo, espécies), C11 (`/mapa/celulas`, `/mapa/referencia`).
- `mapa-trabalhadores` no Compose; e2e com três autores na mesma célula.
- `infra/demo/carga.py`; Locust e `BASELINE.md` do catálogo e do mapa.

## Decisões
- k = 3 fixo dentro da materialized view; nenhuma variável o reduz.
- Rotas do mapa sem token.
- `nativas`, `exoticas` etc. contam registros, não espécies.

## Desvios do plano
- **Sem SQL de equivalência na referência:** os pares equivalentes já têm o mesmo `especie_catalogo_id` no seed. Um teste garante isso.
- **Carga com `--volume demo|baseline`** em vez de `--celulas` e `--registros`: assim `--apagar` não depende de repetir números.
- **Catálogo alterado** (estava fora do limite do plano): só a data mínima aceita nos eventos, pelo achado 2 da revisão. O mínimo deixou de ser o ano 2000.

## Revisões
- /security-review: nenhum achado alto ou médio.
- /code-review: 2 achados, corrigidos com teste: o aviso de dado sintético sumia com filtro; data anterior a 2000 (celular com relógio zerado) prendia o E1 na saída da identificação.

## Verificação
- Testes: mapa 79, catálogo 87, captura 162, identificação 102.

## Pendências
- Consultando o mapa sem parar, dá para estimar a hora de uma captura anônima (a contagem sobe 24 h depois). Publicar em lotes diários resolveria: decisão do grupo.
- Duas sessões extras burlam o k (aceito na resposta 2.5 até existir login): declarar na defesa.
- Leituras isoladas de cerca de 2 s no mapa, causa não investigada: olhar na Fase 5.

## Próximo
- 03-03: PWA parte 1. Precisa da máquina da demo para testar o túnel HTTPS.
