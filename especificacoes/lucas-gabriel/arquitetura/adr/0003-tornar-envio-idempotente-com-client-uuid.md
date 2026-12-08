# ADR-0003 · Tornar o envio offline idempotente com um `client_uuid` gerado no aparelho

- **Status:** aceita
- **Data:** 2026-10-27

## Contexto

O FI-01 (§10.2) decidiu que a câmera é *offline-first*: o aluno fotografa no parque, com 4G falho, e o envio acontece depois. Reenvios automáticos, toques repetidos em "tentar de novo" e quedas de conexão depois que o servidor gravou mas antes de a resposta chegar geram o **mesmo registro enviado várias vezes, às vezes em paralelo**. Sem proteção, o aluno ganharia pontos em dobro e o gestor veria ocorrências duplicadas.

## Opções consideradas

1. **Deduplicar por conteúdo** (hash da foto + coordenada) — frágil: recompressão muda o hash.
2. **Chave de idempotência gerada no aparelho** (`client_uuid`, UUID v4) no momento da captura.
3. **Cabeçalho `Idempotency-Key` com tabela de respostas** — mais genérico, mais infraestrutura.

## Decisão

Opção 2. O app gera `client_uuid` ao capturar e o grava junto do registro local (REQ-06). O banco tem `UNIQUE (usuario_id, client_uuid)` em `registro`. A API faz `INSERT … ON CONFLICT (usuario_id, client_uuid) DO NOTHING RETURNING id`; se não inserir, busca o existente e responde `200` com o **mesmo `id`** (REQ-10). A foto só é gravada no MinIO sob a chave `registros/{usuario_id}/{client_uuid}.jpg`, então reenvios sobrescrevem o mesmo objeto.

## Consequências

- **+** N reenvios simultâneos produzem exatamente 1 registro (QA-03); a unicidade é garantida pelo banco, não por *lock* na aplicação.
- **+** O app pode reenviar sem medo, o que simplifica a fila local.
- **−** O app precisa persistir o `client_uuid` antes de tentar enviar; perder o armazenamento local perde o registro não enviado (risco aceito; cache offline é lacuna da Semana 5).
- **−** Dois aparelhos do mesmo usuário não colidem (UUID v4), mas também não deduplicam fotos iguais tiradas em aparelhos diferentes — aceitável.
