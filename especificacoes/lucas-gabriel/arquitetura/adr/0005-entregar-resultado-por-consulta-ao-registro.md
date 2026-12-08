# ADR-0005 · Entregar o resultado da identificação ao app por consulta ao registro

- **Status:** aceita
- **Data:** 2026-10-27

## Contexto

Com a fila assíncrona (ADR-0001), o resultado chega depois do `202`. O FI-01 (§6.2) declara como lacuna "orquestrar o retorno do evento do worker para o backend e de volta para o mobile". O app passa a maior parte do tempo em rede móvel instável, e o adolescente pode fechar o app e voltar depois.

## Opções consideradas

1. **WebSocket/STOMP** — tempo real, mas conexões caem com frequência em 4G; exige reconexão e estado no servidor.
2. **Push (FCM)** — funciona com o app fechado, mas adiciona dependência externa, configuração por plataforma e coleta de *token* do aparelho de um menor.
3. **Consulta ao registro (*polling*)** com recuo: `GET /registros/{id}` em 1 s, 2 s, 4 s, 8 s (teto 8 s) enquanto a tela A05 está aberta; ao reabrir o app, `GET /me/registros?status=pendente,processando`.

## Decisão

Opção 3. O estado do registro é a fonte da verdade; o app apenas o lê. A resposta traz `ETag`; o app envia `If-None-Match` e recebe `304` enquanto nada muda.

## Consequências

- **+** Sem estado de conexão no servidor; robusto a quedas de rede; mesma API para "agora" e "depois".
- **+** Fácil de testar (é um GET) e de medir (QA-04).
- **−** Até ~8 s de atraso extra no pior caso de recuo; com a meta de < 4 s, o app só chega ao teto se o processamento já estiver atrasado.
- **−** Mais requisições; mitigadas por `304` e pela parada do *polling* quando a tela fecha.
- **Revisão:** reabrir se o piloto mostrar que alunos fecham o app antes do resultado (então considerar push).
