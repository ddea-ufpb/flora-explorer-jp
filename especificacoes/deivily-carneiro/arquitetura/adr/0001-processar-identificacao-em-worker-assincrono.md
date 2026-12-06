# ADR-0001 · Processar a identificação de imagens num worker Python assíncrono, via RabbitMQ

- **Status:** aceita (2026-10-27)
- **Origem:** FI-01 §6.1 (alternativa descartada) e §10.2 ("Fila assíncrona para inferência")

## Contexto

- A identificação botânica é a operação mais cara do sistema (CPU/GPU, segundos por imagem) e a única que depende de um modelo de IA ainda não escolhido (FI-01 §12: TensorFlow × PyTorch, Semana 4).
- O uso típico é em rajada: uma turma inteira (até ~40 alunos) sai ao parque e envia ao mesmo tempo, muitas vezes ao recuperar sinal, com a fila offline acumulada.
- O ecossistema de IA é Python; o serviço transacional (contas, pontos, turmas) é Java/Spring Boot, que a dupla domina (FI-01 §6).
- Um pico de inferência não pode derrubar login, catálogo nem painel.

## Opções consideradas

1. **Inferência síncrona dentro da API Java** (chamada a biblioteca ou serviço HTTP bloqueante).
2. **Tudo em Python (FastAPI)**, API e inferência no mesmo serviço — considerada e descartada no FI-01 §6.1.
3. **API Java aceita e enfileira; worker Python consome de RabbitMQ** (escolhida).
4. Mesma ideia com Kafka ou com tabela-fila no PostgreSQL (`SELECT … FOR UPDATE SKIP LOCKED`).

## Decisão

A API responde `202 Accepted` ao receber a captura e publica `registro.identificar` (via outbox, ADR-0010). Um ou mais workers Python consomem com `prefetch = 1`, publicam `registro.identificado` e só então confirmam a mensagem. RabbitMQ porque o FI-01 já o declara, oferece fila de mensagens mortas e reentrega nativas e tem painel para a verificação da primeira fatia (FI-01 §11.3).

## Consequências

- **+** Picos de envio enchem a fila em vez de derrubar a API; a vazão de identificação escala adicionando workers.
- **+** O modelo de IA troca de biblioteca sem tocar na API (o contrato é `eventos.asyncapi.yaml`). No MVP o worker é simulado (REQ-35).
- **+** Gera naturalmente o componente concorrente do envelope (consumidores paralelos, reentrega, idempotência).
- **−** O resultado deixa de ser imediato: o app precisa de um mecanismo de retorno (ADR-0004) e de um estado `pendente` honesto na interface.
- **−** Entrega "pelo menos uma vez" obriga consumidores idempotentes (REQ-31, REQ-33) e um teste de reentrega.
- **−** Mais um contêiner para operar; é a parte da stack com domínio declarado "médio" (FI-01 §6.2).
- Kafka foi descartado por excesso de operação para o volume esperado; a tabela-fila no PostgreSQL fica como **plano B** se o RabbitMQ se mostrar caro de operar no prazo — o contrato AsyncAPI permaneceria igual.
