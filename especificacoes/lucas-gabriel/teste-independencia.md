# Teste de independência: Lucas Gabriel · `identificacao` e `catalogo`

Data: 2026-12-06. Não há modelo do teste nos materiais da disciplina que eu tenho. Usei a regra do
README: *"Cada módulo tem persistência, API, componente concorrente, desempenho medido e testes
— os cinco, sozinho."* Para cada um dos meus módulos, respondo:

- se cada item existe **sem os outros três módulos rodando**;
- de quem o módulo depende e qual duplo substitui cada dependência;
- o que quebraria a independência.

Se o professor tiver outro formato, adapto.

## Pergunta-chave

> Com `captura` e `mapa` desligados, e sem chave do Pl@ntNet, meus módulos sobem, atendem a
> própria API e passam nos próprios testes, inclusive o de concorrência e o de carga?

| | `identificacao` | `catalogo` |
|---|---|---|
| Resposta | **Sim**, com os duplos de C3, C5, C6 e Pl@ntNet | **Sim**, com o arquivo de eventos E1/E3 |

## `identificacao`

| Item | Sozinho? | Como |
|---|---|---|
| Persistência | Sim | Schema e papel próprios (`identificacao_app`). Não lê nenhum outro schema |
| API | Sim | C4 recebe tarefas de qualquer cliente HTTP, e o teste faz o papel da `captura` |
| Concorrente | Sim | Workers e fila são internos. A carga vem do Locust direto em C4 |
| Desempenho | Sim | Medido contra o `plantnet-falso`, que tem latência controlada |
| Testes | Sim | Nenhum teste precisa de rede externa, chave ou cota |

| Depende de | Contrato | Duplo | Se o vizinho cair em produção |
|---|---|---|---|
| `captura` (foto) | C3 | `MockTransport` + servidor de arquivos do gabarito | A tarefa volta à fila com espera crescente e não gasta cota |
| `catalogo` (nome → espécie) | C5 | resolvedor com dicionário fixo | Idem: sem resolver, não publica E1 incompleto |
| `mapa` (equivalência) | C6 | lista fixa de pares | Segue sem o passo 2 da 4.3 (degrada, não para) |
| Pl@ntNet | externo | `plantnet-falso` + respostas gravadas | 3 tentativas e depois `rejeitado`, ou fila até 00:00 UTC no 429 |

Ponto fraco: C5 está no caminho de toda identificação. Se o `catalogo` cair, as tarefas acumulam.
Uma alternativa seria uma cópia local de `nome_cientifico → especie_id` (872 linhas, renovada por
C8). Fica registrada para decidir na Fase 2, se a medição mostrar que é preciso.

## `catalogo`

| Item | Sozinho? | Como |
|---|---|---|
| Persistência | Sim | Schema próprio. Os seeds do Trabalho 2 já carregam no CI |
| API | Sim | C5, C8 e as rotas públicas respondem só com os dados do próprio schema |
| Concorrente | Sim | O teste injeta 50 E1 simultâneos em `POST /eventos`, sem precisar da `identificacao` |
| Desempenho | Sim | Locust nas leituras e injetor de eventos |
| Testes | Sim | Os eventos vêm de `eventos_e1.jsonl`. Nenhuma chamada a outro módulo na fatia mínima |

| Depende de | Contrato | Duplo | Se o vizinho cair em produção |
|---|---|---|---|
| `identificacao` (eventos) | E1 | arquivo de eventos fixo | Nada quebra. Os eventos ficam na outbox dela e chegam depois |
| `captura` (apagamento) | E3 | arquivo de eventos fixo | Idem |
| `mapa` ("ainda não encontradas", Fase 4) | C9 | JSON fixo | A seção some da tela, e o resto funciona |

## O que quebraria a independência (e está proibido)

- Ler `captura.registro` ou `mapa.*` direto no banco. Os papéis já impedem isso desde a Fase 1.
- Importar código de outro módulo. Cada módulo é um pacote próprio.
- Um teste que dependa de outro módulo rodando ou do Pl@ntNet real.
- Um campo de evento sem dono neste par de contratos. Mudança passa pelo CODEOWNERS do consumidor
  ([`CONTRATOS.md`](../../CONTRATOS.md), regra 7).
