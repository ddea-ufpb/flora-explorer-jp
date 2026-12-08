# Cenários de qualidade (arc42 §10)

Formato de 6 partes (Bass, Clements, Kazman). Um cenário por item do envelope da disciplina.
Medidas marcadas **[baseline]** só recebem número depois da primeira medição (FI-01 §7.2: "a meta numérica entra depois de medir").

## QA-01 · Persistência — registro aceito nunca se perde

| Parte | Conteúdo |
|---|---|
| Fonte | Falha de infraestrutura |
| Estímulo | `kill -9` no contêiner da API logo após responder `202`, ou reinício do RabbitMQ com mensagens na fila |
| Ambiente | Operação normal, 20 registros sendo enviados |
| Artefato | `POST /registros`, tabela `registro`, `outbox_evento`, fila `registro.recebido` |
| Resposta | Todo registro que recebeu `202` existe no banco após o reinício e chega a um estado final (`identificado`, `nao_identificado` ou `falha`) |
| Medida | **0 registros perdidos em 100 execuções** do script de falha; todo registro aceito em estado final em ≤ 15 min (10 min da varredura REQ-20 + folga) |

Rastreio: REQ-09, REQ-15, REQ-20 · ADR-0002. Verificação: teste de integração com Testcontainers que derruba os contêineres.

## QA-02 · API com contrato — implementação fiel ao OpenAPI e sem vazamento

| Parte | Conteúdo |
|---|---|
| Fonte | Desenvolvedor (ou agente) alterando um *endpoint* |
| Estímulo | *Pull request* que muda um controlador ou DTO |
| Ambiente | Pipeline de CI |
| Artefato | `contratos/openapi.yaml` e a API Core |
| Resposta | O teste de contrato valida requisições e respostas reais contra o OpenAPI; respostas de terceiros são verificadas contra a lista de campos proibidos (REQ-28) |
| Medida | **100% das `operationId` do OpenAPI cobertas** por ao menos um teste de contrato; **0 respostas** de `/explorar`, `/turmas/*`, `/relatorios/*` contendo `latitude`, `longitude`, `foto_url` ou `usuario_id`; PR bloqueado se qualquer verificação falhar |

Rastreio: REQ-28, REQ-30, REQ-42 · ADR-0004. Ferramentas: validador OpenAPI (ex.: `swagger-request-validator`) nos testes JUnit.

## QA-03 · Concorrência — reenvios e resultados paralelos

| Parte | Conteúdo |
|---|---|
| Fonte | Fila offline de um aluno + consumidores paralelos |
| Estímulo | (a) 20 reenvios simultâneos do mesmo `client_uuid`; (b) 50 resultados simultâneos de registros distintos do mesmo aluno, cada um entregue 2 vezes |
| Ambiente | Operação normal, 2 instâncias da API, 2 workers |
| Artefato | `POST /registros`; consumidor de `identificacao.resultado` |
| Resposta | (a) um registro gravado; todos recebem o mesmo `id`. (b) `pontuacao_total` final igual à soma esperada; nenhuma conquista ou descoberta duplicada |
| Medida | **0 duplicatas e 0 pontos perdidos ou em dobro em 50 execuções** de cada caso; p95 do `POST` repetido **[baseline]** ms |

Propriedades: **segurança** — nunca dois registros para o mesmo (`usuario_id`, `client_uuid`); nunca pontos aplicados duas vezes para um registro. **Vivacidade** — todo registro aceito acaba em estado final (QA-01).
Rastreio: REQ-10, REQ-21, REQ-22, REQ-24 · ADR-0003, ADR-0007.

## QA-04 · Desempenho medido — turma inteira enviando ao mesmo tempo

| Parte | Conteúdo |
|---|---|
| Fonte | Turma de 40 alunos ao fim de uma aula de campo |
| Estímulo | 40 usuários virtuais (k6) enviando, cada um, 5 fotos de ~2 MB em 60 s (200 envios) |
| Ambiente | Docker Compose em uma máquina de referência (registrar CPU/RAM no relatório); worker simulado (`mock-0`) com atraso fixo de 300 ms |
| Artefato | `POST /registros` e o caminho completo até o resultado aplicado |
| Resposta | Todos os envios aceitos; fila drena; resultados aplicados |
| Medida | (1) p95 da latência de `POST /registros`: **[baseline]**; (2) p95 do tempo `recebido_em` → resultado aplicado (métrica REQ-40): meta provisória **< 4 s**, vinda do FI-01 §10.1 (adolescente sob o sol perde o interesse); (3) taxa de erro 5xx **= 0%** |

Como medir: script `carga/turma.js` (k6) + painel Grafana com histogramas Micrometer. A meta (1) é fixada após a primeira medição; a (2) é revista se o baseline mostrar que é irreal.

## QA-05 · Testes — todo requisito com teste que o prova

| Parte | Conteúdo |
|---|---|
| Fonte | Professor/audit do PAUL |
| Estímulo | Execução da suíte completa no CI a cada *push* |
| Ambiente | CI com Testcontainers (PostgreSQL+PostGIS, RabbitMQ, MinIO) |
| Artefato | Suítes JUnit (API), pytest (worker), Jest (app) |
| Resposta | Relatório lista, para cada REQ-xx, os testes nomeados `REQ-xx_*` e o resultado |
| Medida | **100% dos REQ com ≥ 1 teste** (verificado por script que cruza `requisitos.md` com os nomes dos testes); cobertura de linhas **≥ 70%** nos pacotes de domínio; suíte completa em **≤ 10 min** |

Rastreio: todos os REQ.
