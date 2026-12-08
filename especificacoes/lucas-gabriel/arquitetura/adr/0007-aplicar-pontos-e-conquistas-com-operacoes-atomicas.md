# ADR-0007 · Aplicar pontos, descobertas e conquistas com operações atômicas no banco

- **Status:** aceita
- **Data:** 2026-10-27

## Contexto

Vários resultados do mesmo aluno podem chegar em paralelo (ele enviou 10 fotos de uma vez e há mais de um consumidor), e o mesmo resultado pode chegar duas vezes (entrega "pelo menos uma vez", ADR-0001/0002). Os recursos compartilhados são: a linha do `usuario` (`pontuacao_total`, `nivel`), a linha de `descoberta` (primeira vez que o aluno acha uma espécie) e `conquista_usuario`. Um *read-modify-write* em Java perderia incrementos; um reprocessamento daria pontos em dobro.

## Opções consideradas

1. **Ler, somar em Java e gravar** — perde atualizações sob concorrência.
2. ***Lock* pessimista no usuário** (`SELECT … FOR UPDATE`) — correto, mas serializa e é fácil de esquecer em um caminho.
3. **Operações atômicas e restrições de unicidade**, numa única transação por resultado, com marcador de "resultado já aplicado".

## Decisão

Opção 3. Para cada `identificacao.resultado`, em **uma transação**:

1. `UPDATE registro SET status=…, especie_id=…, confianca=… WHERE id=:id AND status IN ('pendente','processando') RETURNING …` — se 0 linhas, o resultado já foi aplicado: *ack* e fim (REQ-21).
2. `INSERT INTO descoberta … ON CONFLICT (usuario_id, especie_id) DO NOTHING` — se inseriu, é primeira descoberta (+40).
3. `UPDATE usuario SET pontuacao_total = pontuacao_total + :pontos …` — incremento no banco, nunca em memória.
4. `INSERT INTO conquista_usuario … ON CONFLICT DO NOTHING` e `INSERT INTO desafio_cumprido … ON CONFLICT DO NOTHING`.
5. `UPDATE registro SET pontos_concedidos = :pontos`.

## Consequências

- **+** Segurança: nunca duplica pontos, conquista ou desafio; nunca perde incremento (QA-03).
- **+** Vivacidade: nenhuma transação espera *lock* longo; reentregas terminam com *ack*.
- **−** A regra de pontuação fica dividida entre SQL e Java; precisa de testes de integração com Testcontainers.
- **−** O nível é recalculado a partir de `pontuacao_total` dentro da mesma transação, o que acopla a tabela de níveis ao serviço.
