# Teste de independência: Deivily Breno · `captura` e `mapa`

Data: 2026-12-06. Segue o mesmo formato do teste de Lucas Gabriel
([`../lucas-gabriel/teste-independencia.md`](../lucas-gabriel/teste-independencia.md)), a partir da
regra do README: *"Cada módulo tem persistência, API, componente concorrente, desempenho medido e
testes — os cinco, sozinho."* Para cada um dos meus módulos, respondo:

- se cada item existe **sem os outros três módulos rodando**;
- de quem o módulo depende e qual duplo substitui cada dependência;
- o que quebraria a independência.

Se o professor tiver outro formato, adapto.

## Pergunta-chave

> Com `identificacao` e `catalogo` desligados, meus módulos sobem, atendem a própria API e passam
> nos próprios testes, inclusive o de concorrência e o de carga?

| | `captura` | `mapa` |
|---|---|---|
| Resposta | **Sim**, com o servidor falso de C4 e o arquivo de eventos E1 | **Sim**, com o arquivo de eventos E1/E3, o servidor falso de C7 e o JSON fixo de C8 |

## `captura`

| Item | Sozinho? | Como |
|---|---|---|
| Persistência | Sim | Schema e papel próprios (`captura_app`). Não lê nenhum outro schema. O MinIO é infraestrutura do Compose, não outro módulo |
| API | Sim | C1, C2, C3 e C7 respondem só com os dados do próprio schema e do bucket. O teste faz o papel da PWA e da `identificacao` |
| Concorrente | Sim | Os workers de compressão e a `fila_compressao` são internos. A carga vem do Locust direto em C2 |
| Desempenho | Sim | Medido com o servidor falso de C4, que responde `202` na hora, para isolar o tempo da própria `captura` |
| Testes | Sim | Nenhum teste precisa de outro módulo nem do Pl@ntNet |

| Depende de | Contrato | Duplo | Se o vizinho cair em produção |
|---|---|---|---|
| `identificacao` (criar tarefa) | C4 | servidor HTTP falso que grava as tarefas e responde `202` | O registro fica em `processando` e a chamada a C4 é refeita com espera crescente. Nada se perde: a tarefa está na `fila_compressao` até C4 confirmar |
| `identificacao` (resultado) | E1 | arquivo `eventos_e1.jsonl`, com um caso de cada `resultado` e um evento repetido | O status final só chega quando o E1 chegar, porque os eventos ficam na outbox dela. A PWA continua mostrando "Identificando…" |

Ponto fraco: enquanto a `identificacao` estiver fora, o explorador não vê resultado. O envio, a
foto e o ponto ficam seguros, mas a experiência piora. A mitigação é a mensagem honesta na tela de
resultado (A05 do meu Trabalho 1).

## `mapa`

| Item | Sozinho? | Como |
|---|---|---|
| Persistência | Sim | Schema próprio. Os seeds do Trabalho 2 (`ocorrencia_referencia` e `especie_equivalencia`) já carregam no CI |
| API | Sim | C6, C9 e as rotas públicas respondem só com os dados do próprio schema |
| Concorrente | Sim | O recálculo da `agregado_celula` é interno. O teste injeta E1 enquanto o Locust lê |
| Desempenho | Sim | Locust nas leituras e injetor de eventos, sem nenhum outro módulo |
| Testes | Sim | Os eventos vêm de arquivo, C7 de um servidor falso com 20 pontos sintéticos dentro de JP, e C8 de um JSON fixo com 10 espécies |

| Depende de | Contrato | Duplo | Se o vizinho cair em produção |
|---|---|---|---|
| `identificacao` (eventos) | E1 | arquivo de eventos fixo | Nada quebra. Os eventos chegam depois, pela outbox dela, e entram no próximo recálculo |
| `captura` (apagamento) | E3 | arquivo de eventos fixo | Idem |
| `captura` (pontos precisos, painel) | C7 | servidor falso com 20 pontos | Só o painel do gestor (Fase 4) perde os pontos. A camada pública segue, porque usa só agregados |
| `catalogo` (origem das espécies) | C8 | JSON fixo com 10 espécies | O mapa usa a última cópia guardada, renovada a cada hora. Sem cópia nenhuma, a origem aparece como "desconhecida" e a contagem por célula continua |

## O que quebraria a independência (e está proibido)

- Ler `identificacao.*` ou `catalogo.*` direto no banco. Os papéis já impedem isso desde a Fase 1.
- Importar código de outro módulo. Cada módulo é um pacote próprio.
- Um teste que dependa de outro módulo rodando, do Pl@ntNet real ou de tiles do OSM.
- Mandar coordenada precisa em evento ou rota pública: isso tornaria o `mapa` dependente de uma
  garantia de privacidade que ele não controla ([`CONTRATOS.md`](../../CONTRATOS.md), regra 3).
- Um campo de evento sem dono neste par de contratos. Mudança passa pelo CODEOWNERS do consumidor
  ([`CONTRATOS.md`](../../CONTRATOS.md), regra 7).
