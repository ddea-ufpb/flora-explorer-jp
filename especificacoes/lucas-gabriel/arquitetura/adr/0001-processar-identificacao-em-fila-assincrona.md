# ADR-0001 · Processar a identificação em fila assíncrona com worker Python separado

- **Status:** aceita
- **Data:** 2026-10-27

## Contexto

Uma turma inteira (≈ 40 alunos) pode enviar fotos ao mesmo tempo ao sair de uma aula de campo (FI-01 §10.2). A inferência de imagem é pesada e, a partir da Semana 4, roda em Python (TensorFlow ou PyTorch, ainda não decidido). A API transacional é Spring Boot. Se a inferência rodar dentro da requisição HTTP, um pico de envios bloqueia as threads da API e derruba também catálogo, login e painel.

## Opções consideradas

1. **Inferência síncrona dentro da API** (chamada HTTP ao modelo durante o `POST`).
2. **Fila RabbitMQ + worker Python separado** — a API aceita, enfileira e responde `202`.
3. **Backend único em Python (FastAPI)** com tarefas em segundo plano (descartada no FI-01 §6.1).

## Decisão

Opção 2. A API grava o registro como `pendente` e publica `registro.recebido`; o worker consome, identifica e publica `identificacao.resultado`; a API consome o resultado e aplica os efeitos. Filas *quorum*, mensagens persistentes, `prefetch` = 4 por worker, *ack* manual só após publicar o resultado. Falhas são reentregues até 3 vezes com recuo; depois vão para a DLQ (REQ-19).

## Consequências

- **+** Picos de envio viram crescimento da fila, não erro 5xx; a API responde rápido (QA-04).
- **+** O worker escala horizontalmente e pode trocar de modelo sem mexer na API.
- **+** No MVP o worker devolve uma espécie simulada (FI-01 §11.2), e o contrato já é o definitivo.
- **−** O resultado deixa de ser imediato; o app precisa saber esperar (ADR-0005).
- **−** Entrega "pelo menos uma vez" exige consumidores idempotentes (ADR-0007).
- **−** Mais um contêiner para operar e monitorar.
