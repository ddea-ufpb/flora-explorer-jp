# ADR-0010 · Publicar `registro.identificar` por uma outbox transacional

- **Status:** aceita (2026-10-27)
- **Origem:** decorre de ADR-0001; não estava no FI-01

## Contexto

Ao aceitar uma captura, a API precisa fazer duas coisas que não compartilham transação: gravar `registro` no PostgreSQL e publicar a mensagem no RabbitMQ. Se gravar e cair antes de publicar, o registro fica `pendente` para sempre (viola a vivacidade, REQ-36). Se publicar e a transação falhar, o worker processa um registro que não existe.

## Opções consideradas

1. Publicar dentro do método transacional e torcer.
2. Publicar após o *commit* (callback) — ainda perde mensagens se o processo cair entre o *commit* e a publicação.
3. **Outbox: gravar `outbox_evento` na mesma transação do `registro`; um *relay* publica e marca `publicado_em`** (escolhida).
4. Varredura periódica de registros `pendente` antigos para republicar.

## Decisão

Opção 3, com *relay* dentro da própria API (tarefa agendada a cada 500 ms + disparo imediato após o *commit*), usando `SELECT … FOR UPDATE SKIP LOCKED` para que réplicas da API não publiquem o mesmo evento em paralelo. Publicação com *publisher confirms* (REQ-30). A varredura (opção 4) fica como rede de segurança operacional: alerta, não republica.

## Consequências

- **+** Nenhum registro aceito fica sem mensagem; nenhuma mensagem aponta para registro inexistente.
- **+** Mais um ponto de concorrência real e testável (vários *relays*, `SKIP LOCKED`).
- **−** A entrega passa a ser "pelo menos uma vez" também na publicação — coberta pela idempotência do consumidor (REQ-33).
- **−** Latência extra de até 500 ms no pior caso; medida separadamente no benchmark (Q4).
