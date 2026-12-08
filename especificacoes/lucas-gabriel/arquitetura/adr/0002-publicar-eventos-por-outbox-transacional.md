# ADR-0002 · Publicar eventos na fila por meio de uma outbox transacional

- **Status:** aceita
- **Data:** 2026-10-27

## Contexto

Ao aceitar um registro, a API precisa (a) gravá-lo no banco e (b) publicá-lo no RabbitMQ. Banco e broker não compartilham transação. Se a API gravar e cair antes de publicar, o registro fica `pendente` para sempre; se publicar e o *commit* falhar, o worker processa um registro que não existe. A meta de qualidade nº 1 é nunca perder um registro aceito.

## Opções consideradas

1. **Gravar e publicar em sequência** (sem garantia).
2. **Outbox transacional** — gravar `registro` e `outbox_evento` na mesma transação; um publicador lê a outbox e publica.
3. **Transação distribuída (XA)** — não suportada de forma prática pelo RabbitMQ.

## Decisão

Opção 2. A tabela `outbox_evento` recebe o evento na mesma transação do `INSERT` do registro. Um publicador agendado (a cada 500 ms) lê lotes com `SELECT … FOR UPDATE SKIP LOCKED`, publica com *publisher confirms* e marca `publicado_em`. Uma varredura republica registros `pendente`/`processando` há mais de 10 min (REQ-20).

## Consequências

- **+** `202` só sai depois do *commit*; registro e evento existem juntos ou nenhum existe (QA-01).
- **+** `SKIP LOCKED` permite mais de uma instância da API sem publicar duas vezes o mesmo lote.
- **−** Atraso extra de até ~500 ms entre aceitar e publicar (entra na medida de QA-04).
- **−** O evento pode ser publicado mais de uma vez (queda entre publicar e marcar); tratado pela idempotência do consumidor (ADR-0007).
- **−** A outbox precisa de limpeza periódica (eventos publicados há > 7 dias).
