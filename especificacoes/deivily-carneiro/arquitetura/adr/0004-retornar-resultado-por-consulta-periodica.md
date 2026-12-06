# ADR-0004 · Devolver o resultado ao app por consulta periódica com recuo, no MVP

- **Status:** aceita (2026-10-27)
- **Origem:** FI-01 §6.2 — "ainda não sei orquestrar o retorno do evento… de volta para o dispositivo mobile"

## Contexto

Com a identificação assíncrona (ADR-0001), o app precisa saber quando o registro sai de `pendente`. A dupla declarou baixo domínio exatamente neste ponto. Rede instável e app que vai para segundo plano são o caso comum, não a exceção.

## Opções consideradas

1. **Consulta periódica** de `GET /registros/{id}` com `Retry-After` e recuo (escolhida).
2. WebSocket / STOMP (Spring) mantendo conexão aberta.
3. Server-Sent Events.
4. Notificação push (FCM/APNs).

## Decisão

A05 consulta `GET /registros/{id}`: primeira consulta 1 s após o 202, depois a cada `Retry-After` (sugestão do servidor, inicial 2 s, dobrando até 15 s), parando em estado terminal. Se o app for para segundo plano, a consulta para; ao voltar, A04/A05 consultam de novo. Nenhuma conexão persistente.

## Consequências

- **+** Funciona igual em rede ruim, sobrevive a reconexões, é trivial de testar e de medir (a métrica ponta a ponta é calculada no servidor: `finalizado_em − recebido_em`).
- **+** Remove o maior risco técnico declarado no FI-01 do caminho crítico do MVP.
- **−** Latência percebida soma até um intervalo de consulta (≤ 2 s nos primeiros segundos) — compatível com a meta-hipótese de 4 s do FI-01 §10.1 apenas se o processamento for rápido; o benchmark (Q4) mede os dois termos separados.
- **−** Mais requisições que um push. Com 40 alunos × ~5 consultas por registro, a carga é desprezível frente ao upload.
- Push (opção 4) fica como evolução pós-MVP para avisar resultados de capturas enviadas em segundo plano; exigirá novo ADR (dados do dispositivo de menor).
