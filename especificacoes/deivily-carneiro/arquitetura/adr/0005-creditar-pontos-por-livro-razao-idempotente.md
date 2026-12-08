# ADR-0005 · Creditar pontos por livro-razão (`lancamento_xp`) com chave única, não por incremento direto

- **Status:** aceita (2026-10-27)
- **Origem:** FI-01 §4.2 feature 3 (XP, níveis, conquistas) e §9 (`Usuario.pontuacao_total`)

## Contexto

- `usuario.pontuacao_total` é o recurso compartilhado mais disputado: resultados de vários registros do mesmo aluno chegam em paralelo (vários workers), e uma mesma mensagem pode ser entregue duas vezes (ADR-0001).
- Um `UPDATE usuario SET pontuacao_total = pontuacao_total + 10` executado em reentrega credita duas vezes; um "ler, somar, gravar" em duas transações perde atualização.
- Professores e o próprio adolescente vão comparar números; um ponto fantasma destrói a confiança no jogo.

## Opções consideradas

1. Incremento direto no `usuario`.
2. Bloqueio pessimista (`SELECT … FOR UPDATE`) no usuário antes de somar.
3. **Tabela `lancamento_xp` com `UNIQUE (usuario_id, origem, origem_id)`; incremento do total só quando o INSERT de fato insere, na mesma transação** (escolhida).

## Decisão

Todo crédito é uma linha em `lancamento_xp`. O consumidor de `registro.identificado` faz, numa transação: `UPDATE registro … WHERE status = 'pendente'` (se 0 linhas, encerra — REQ-33); `INSERT … ON CONFLICT DO NOTHING RETURNING` em `descoberta` e `lancamento_xp`; soma ao `pontuacao_total` apenas os pontos efetivamente inseridos; recalcula `nivel`.

## Consequências

- **+** Propriedade de segurança verificável: `pontuacao_total = Σ lancamento_xp.pontos` em qualquer instante (teste de invariante, Q3).
- **+** Histórico auditável ("de onde vieram meus pontos") — base de A08 e de qualquer contestação.
- **+** Funciona sem lock explícito; o banco serializa pela restrição única.
- **−** Uma tabela a mais, que cresce com o uso (estimativa: poucas linhas por registro — aceitável).
- **−** O total cacheado em `usuario` precisa de teste de consistência; se divergir, a soma do razão prevalece.
