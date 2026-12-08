# ADR-0006 · Manter um catálogo de espécies fechado, importado do Reflora no setup

- **Status:** aceita
- **Data:** 2026-10-27

## Contexto

O FI-01 (§9.1) decidiu que espécies são instâncias fixas de um catálogo mantido pelo sistema e que registros apenas apontam para elas, "para que o jogador não destrua o banco botânico". O FI-01 (§10.3–10.4) limita o catálogo a um recorte das espécies mais comuns de João Pessoa e indica o Reflora/JBRJ como fonte, com a condição de que o projeto continue existindo se a fonte cair.

## Opções consideradas

1. **Consultar o Reflora em tempo real** a cada exibição — dependência externa no caminho crítico.
2. **Catálogo aberto**, em que o usuário sugere espécies novas — exige curadoria e moderação.
3. **Importação única para `especie_catalogo`**, com script versionado e lista de espécies do recorte.

## Decisão

Opção 3. Um script de setup importa do Reflora as espécies da lista de recorte (arquivo versionado no repositório) para `especie_catalogo`, guardando `fonte_reflora_id`. Origem (`nativa`, `exotica`, `exotica_invasora`) e textos de curiosidade são revisados manualmente na importação. Nenhuma rota da API cria ou altera espécie; o worker só pode devolver `especie_id` existente ou `null`.

## Consequências

- **+** O sistema funciona sem o Reflora; dados consistentes; o worker tem um conjunto de classes fechado (bom para o modelo).
- **+** O catálogo do jogador tem tamanho conhecido, o que permite "X de N espécies" (A07).
- **−** Planta fora do recorte vira `nao_identificado`, o que pode frustrar o jogador (A05 explica e não tira pontos).
- **−** Atualizar o catálogo exige rodar o script e um novo deploy.
