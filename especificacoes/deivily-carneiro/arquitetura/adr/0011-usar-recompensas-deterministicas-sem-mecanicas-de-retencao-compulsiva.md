# ADR-0011 · Usar só recompensas determinísticas e publicadas; nada de sorteio, compra ou pressão para voltar

- **Status:** aceita (2026-10-27)
- **Origem:** FI-01 §4.2 feature 3 e §4.4 (aposta central na gamificação)

## Contexto

- A aposta central do FI-01 é a gamificação romper o desinteresse adolescente.
- O ECA Digital proíbe caixas de recompensa (*loot boxes*) em jogos acessíveis a crianças e adolescentes; também é vedado direcionar publicidade a esse público por perfilamento.
- Mecânicas de retenção compulsiva (sequência diária, "você vai perder…") empurram o adolescente para o parque em qualquer condição, inclusive sozinho, à noite ou com chuva — contra a própria proposta educativa.

## Opções consideradas

1. Gamificação "de mercado": recompensas aleatórias, sequências diárias, ranking geral.
2. **Gamificação por progressão explícita: XP fixo por ação, níveis com regra publicada, conquistas com critério declarado, desafios de turma com meta coletiva** (escolhida).

## Decisão

- Toda recompensa decorre de regra determinística visível em A08 (`conquista.criterio` + texto) — REQ-44.
- Sem moeda, sem loja, sem compra, sem publicidade.
- Sem ranking nominal entre adolescentes (REQ-45); sem notificações de pressão (REQ-46).
- Valores numéricos em `parametro_jogo`, ajustáveis sem novo deploy.

## Consequências

- **+** Conformidade com a proibição de *loot boxes* por construção.
- **+** Cada recompensa é testável: dado o histórico, o resultado é único.
- **−** Abre mão de mecânicas que comprovadamente aumentam retenção. Essa é a principal tensão com a aposta central do FI-01: se o engajamento for baixo, a resposta será conteúdo (novos desafios, novas espécies), não mecânicas compulsivas.
