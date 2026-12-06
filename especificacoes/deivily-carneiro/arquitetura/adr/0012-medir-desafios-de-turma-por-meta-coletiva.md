# ADR-0012 · Medir desafios de turma por meta coletiva

- **Status:** aceita (2026-10-27)
- **Origem:** FI-01 §3.2 (estudantes sem smartphone como parte afetada) e §9 (`DesafioSemanal`)

## Contexto

Turmas que adotarem o app terão alunos sem smartphone. Se o desafio for individual, esses alunos ficam formalmente para trás num instrumento usado pelo professor — exclusão produzida pelo sistema.

## Opções consideradas

1. Desafio individual (cada aluno precisa registrar a espécie-alvo).
2. **Desafio com `meta_coletiva`: a turma inteira soma registros válidos; quem registrou ganha seus pontos, e o desafio "fecha" para todos quando a meta é atingida** (escolhida).
3. Registro com coautores (vários alunos num registro).

## Decisão

`desafio.meta_coletiva` define quantos registros válidos da turma fecham o desafio. A09 e P03 mostram o progresso coletivo (`registros_turma / meta_coletiva`); o progresso individual continua visível apenas ao próprio aluno e ao professor (REQ-45). Atividade em grupo (um aparelho por dupla) é orientação pedagógica nas diretrizes, sem mudança de modelo.

A opção 3 foi adiada: exigiria identificar colegas dentro do app, o que aproxima o produto de rede social (fora de escopo, FI-01 §5).

## Consequências

- **+** O aluno sem aparelho participa da meta da turma; o professor não recebe um "placar" que o penalize.
- **+** Regra simples e testável (REQ-55).
- **−** Pontos individuais continuam favorecendo quem tem aparelho; mitigação parcial, registrada como consequência aceita.
