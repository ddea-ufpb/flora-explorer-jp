# ADR-0002 · Gravar a captura numa fila local do dispositivo e enviá-la de forma idempotente

- **Status:** aceita (2026-10-27)
- **Origem:** FI-01 §10.2 ("Uso offline-first na câmera")

## Contexto

- Parques de João Pessoa têm sinal 4G irregular; o FI-01 prevê tirar a foto no parque e "subir depois, em casa".
- Reenvio é inevitável: timeout com o servidor tendo gravado, app fechado no meio do envio, sincronização disparada duas vezes.
- Sem proteção, cada reenvio criaria um registro e creditaria XP de novo — premiando justamente quem tem rede ruim com duplicatas, e sujando os dados dos pesquisadores.

## Opções consideradas

1. Exigir rede no momento da captura (sem modo offline).
2. Fila local + deduplicação no servidor por `hash_foto` apenas.
3. **Fila local + `Idempotency-Key` (UUIDv4) gerada no dispositivo no momento da confirmação, com `hash_foto` conferido** (escolhida).

## Decisão

Ao confirmar a captura (A03), o app grava na fila local (SQLite) a foto sem EXIF e `idempotency_key`, `hash_foto`, lon, lat, `precisao_m` e `capturado_em` — antes de tentar enviar (REQ-12). O envio usa o cabeçalho `Idempotency-Key`. A API garante, por restrição `UNIQUE (usuario_id, idempotency_key)`, que reenvios devolvem o mesmo registro (REQ-16) e que reuso da chave com outra foto é erro (REQ-17).

Só o `hash_foto` (opção 2) foi descartado porque o mesmo arquivo poderia legitimamente não se repetir, e porque o hash sozinho não distingue "reenvio" de "outra pessoa enviou a mesma imagem".

## Consequências

- **+** O adolescente nunca perde uma captura por falta de sinal; a interface pode dizer a verdade: "guardado no aparelho" × "enviado" (princípio 2 das diretrizes).
- **+** Duplicatas e crédito duplo ficam impossíveis por construção, não por cuidado.
- **−** Armazenamento no aparelho: o tamanho máximo da fila ainda não foi decidido (lacuna FI-01 §12, Semana 5) — REQ-15 fica parametrizado.
- **−** `capturado_em` vem do relógio do aparelho; por isso há janela de aceitação (REQ-20) e `recebido_em` separado.
- **−** Fotos ficam alguns dias no aparelho do menor; são apagadas da fila local assim que o servidor confirma.
