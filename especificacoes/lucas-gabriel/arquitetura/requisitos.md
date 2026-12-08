# Requisitos (EARS)

Moldes: **Ubíquo** · **Evento** (QUANDO) · **Estado** (ENQUANTO) · **Indesejado** (SE … ENTÃO) · **Opcional** (ONDE).
Os ids são estáveis: não renumere; requisito removido vira "retirado".
Valores marcados com † são configuráveis (`application.yml`) e o número aqui é o padrão.

## 1. Conta e acesso

| ID | Molde | Requisito | Telas | Contrato |
|---|---|---|---|---|
| REQ-01 | Ubíquo | O SISTEMA DEVE autenticar todo usuário por Google OIDC e emitir um token de acesso (JWT) válido por 60 min†. | A01, W01 | `POST /auth/sessao` |
| REQ-02 | Evento | QUANDO um usuário entrar pelo app pela primeira vez, O SISTEMA DEVE criar `usuario` com `papel = adolescente`, `apelido` gerado (ex.: "Ipê-Curioso-42"), `nivel = 1` e `pontuacao_total = 0`, sem exibir o nome real em nenhuma tela. | A01 | `POST /auth/sessao` |
| REQ-03 | Opcional | ONDE o e-mail do usuário constar na lista de acesso do painel, O SISTEMA DEVE atribuir o `papel` indicado na lista (`professor` ou `pesquisador`); SE não constar e o login vier do painel, ENTÃO O SISTEMA DEVE responder 403 `SEM_ACESSO_PAINEL`. | W01 | `POST /auth/sessao` |
| REQ-04 | Indesejado | SE uma requisição chegar sem token válido, ENTÃO O SISTEMA DEVE responder 401; SE chegar com `papel` sem permissão para a operação, ENTÃO DEVE responder 403. | todas | todas as operações |
| REQ-05 | Estado | ENQUANTO `usuario.aceite_termos_em` for nulo, O SISTEMA DEVE recusar `POST /registros` e `POST /matriculas` com 403 `TERMOS_PENDENTES`. | A01, A04, A10 | `POST /me/termos` |
| REQ-31 | Evento | QUANDO o usuário confirmar a exclusão da conta, O SISTEMA DEVE apagar `usuario`, seus `registro`, fotos, `descoberta`, `conquista_usuario`, `matricula` e `desafio_cumprido` em até 24 h, e responder 202. | A09 | `DELETE /me` |

## 2. Captura e envio (app)

| ID | Molde | Requisito | Telas | Contrato |
|---|---|---|---|---|
| REQ-06 | Evento | QUANDO a câmera capturar uma foto, O APP DEVE gravar no aparelho `client_uuid`, a foto, `latitude`, `longitude`, `precisao_m` e `capturado_em` antes de qualquer tentativa de envio. | A03, A04 | — (armazenamento local) |
| REQ-07 | Estado | ENQUANTO um registro existir só no aparelho, O APP DEVE exibi-lo como "Salvo no aparelho — será enviado quando houver internet" e NÃO DEVE exibir espécie nem pontos para ele. | A04, A05, A06 | — |
| REQ-08 | Evento | QUANDO a conexão voltar, ou o app abrir com conexão, O APP DEVE reenviar os registros locais em ordem de `capturado_em`, no máximo 2 por vez. | A06 | `POST /registros` |

## 3. Ingestão (API)

| ID | Molde | Requisito | Telas | Contrato |
|---|---|---|---|---|
| REQ-09 | Evento | QUANDO um `POST /registros` válido chegar, O SISTEMA DEVE gravar o `registro` com `status = pendente` e um `outbox_evento` na mesma transação e responder 202 com `id`, `status` e `celula_id`. | A04 | `POST /registros` |
| REQ-10 | Indesejado | SE chegar um `POST /registros` com `client_uuid` já existente para o mesmo usuário, ENTÃO O SISTEMA DEVE responder 200 com o mesmo `id` e o `status` atual, sem criar outro registro. | A04, A06 | `POST /registros` |
| REQ-11 | Indesejado | SE o ponto (`latitude`, `longitude`) estiver fora do polígono do município de João Pessoa, ENTÃO O SISTEMA DEVE recusar o registro com 422 `FORA_DA_AREA`. | A04, A06 | `POST /registros` |
| REQ-12 | Indesejado | SE a foto tiver mais de 8 MB†, ENTÃO O SISTEMA DEVE responder 413; SE não for JPEG, PNG ou HEIC, ENTÃO DEVE responder 415. | A04 | `POST /registros` |
| REQ-13 | Indesejado | SE `precisao_m` for maior que 100†, ENTÃO O SISTEMA DEVE recusar com 422 `PRECISAO_INSUFICIENTE`. | A04 | `POST /registros` |
| REQ-14 | Indesejado | SE `capturado_em` estiver mais de 5 min no futuro ou mais de 30 dias† no passado, ENTÃO O SISTEMA DEVE recusar com 422 `DATA_INVALIDA`. | A06 | `POST /registros` |

## 4. Processamento

| ID | Molde | Requisito | Telas | Contrato |
|---|---|---|---|---|
| REQ-15 | Ubíquo | O SISTEMA DEVE publicar todo `outbox_evento` não publicado no canal `registro.recebido` e só marcar `publicado_em` após a confirmação do broker. | — | AsyncAPI `registro.recebido` |
| REQ-16 | Evento | QUANDO o worker consumir `registro.recebido`, O WORKER DEVE publicar `identificacao.resultado` com `registro_id`, `especie_id` (ou nulo), `confianca` e `modelo_versao`; no MVP, `especie_id` é escolhido aleatoriamente do catálogo. | A05 | AsyncAPI `identificacao.resultado` |
| REQ-17 | Evento | QUANDO chegar um resultado com `especie_id` não nulo e `confianca` ≥ 0,70†, O SISTEMA DEVE mudar o registro para `identificado`. | A05 | AsyncAPI `identificacao.resultado`; `GET /registros/{id}` |
| REQ-18 | Evento | QUANDO chegar um resultado com `especie_id` nulo ou `confianca` < 0,70†, O SISTEMA DEVE mudar o registro para `nao_identificado` com `pontos_concedidos = 0`. | A05 | idem |
| REQ-19 | Indesejado | SE o processamento de um registro falhar, ENTÃO O SISTEMA DEVE reentregá-lo até 3 vezes com recuo de 2, 4 e 8 s e, esgotadas as tentativas, mudar o registro para `falha` e enviar a mensagem à DLQ. | A05, A06 | AsyncAPI DLQ |
| REQ-20 | Indesejado | SE um registro ficar `pendente` ou `processando` por mais de 10 min†, ENTÃO O SISTEMA DEVE republicá-lo, no máximo 3 vezes, e depois mudá-lo para `falha`. | A06 | AsyncAPI `registro.recebido` |
| REQ-21 | Ubíquo | O SISTEMA DEVE aplicar o resultado de cada registro no máximo uma vez, ainda que o receba repetido. | A05 | AsyncAPI `identificacao.resultado` |

## 5. Gamificação e catálogo

| ID | Molde | Requisito | Telas | Contrato |
|---|---|---|---|---|
| REQ-22 | Evento | QUANDO um registro passar a `identificado`, O SISTEMA DEVE conceder 10 pontos†, mais 40† se for a primeira `descoberta` daquela espécie pelo usuário, somando em `pontuacao_total` de forma atômica e gravando `pontos_concedidos`. | A05, A09 | `GET /registros/{id}`; `GET /me/progresso` |
| REQ-23 | Evento | QUANDO `pontuacao_total` cruzar o limiar de um nível (tabela `nivel_limiar`), O SISTEMA DEVE atualizar `usuario.nivel` na mesma transação. | A05, A09 | `GET /me/progresso` |
| REQ-24 | Evento | QUANDO o critério de uma `conquista` for satisfeito, O SISTEMA DEVE desbloqueá-la uma única vez e somar seus `pontos`. | A05, A09 | `GET /me/progresso` |
| REQ-25 | Evento | QUANDO um usuário tiver a primeira identificação de uma espécie, O SISTEMA DEVE criar a `descoberta` correspondente com `primeira_descoberta_em`. | A07 | `GET /me/catalogo` |
| REQ-26 | Ubíquo | O SISTEMA DEVE exibir no perfil da espécie `nome_popular`, `nome_cientifico`, `familia`, `origem`, `status_ameaca`, `descricao`, `curiosidade` e a fonte (Reflora). | A08 | `GET /especies/{id}` |
| REQ-27 | Opcional | ONDE a espécie tiver `origem = exotica_invasora`, O SISTEMA DEVE exibir no resultado e no perfil um alerta explicando o impacto e orientando a não arrancar a planta por conta própria. | A05, A08 | `GET /especies/{id}` |
| REQ-41 | Ubíquo | O SISTEMA DEVE listar no catálogo do jogador todas as espécies de `especie_catalogo`, marcando as descobertas e informando o total descoberto sobre o total do catálogo. | A07 | `GET /me/catalogo` |
| REQ-38 | Evento | QUANDO o jogador abrir o mapa de exploração, O SISTEMA DEVE devolver as células num raio de 2 km† com o número de espécies distintas já identificadas em cada uma, sem identificar outros jogadores. | A02 | `GET /explorar/celulas` |

## 6. Privacidade

| ID | Molde | Requisito | Telas | Contrato |
|---|---|---|---|---|
| REQ-28 | Ubíquo | O SISTEMA NÃO DEVE incluir `latitude`, `longitude`, `capturado_em`, `foto_url` nem `usuario_id` de registros em respostas a quem não for o autor; DEVE usar apenas `celula_id`, o centro da célula e contagens. | A02, P02, G01 | `/explorar/celulas`, `/turmas/{id}/progresso`, `/relatorios/*` |
| REQ-29 | Ubíquo | O SISTEMA DEVE servir a foto de um registro apenas ao autor, por URL assinada válida por 15 min†. | A05, A08 | `GET /registros/{id}` |
| REQ-30 | Ubíquo | O SISTEMA DEVE mostrar ao professor, sobre alunos das suas turmas, apenas `apelido`, `nivel`, `pontuacao_total`, número de descobertas e desafios cumpridos. | P02 | `GET /turmas/{id}/progresso` |

## 7. Turmas e desafios

| ID | Molde | Requisito | Telas | Contrato |
|---|---|---|---|---|
| REQ-32 | Evento | QUANDO um professor criar uma turma, O SISTEMA DEVE gerar um `codigo_convite` único de 6 caracteres alfanuméricos maiúsculos, sem caracteres ambíguos (0/O, 1/I). | P01 | `POST /turmas` |
| REQ-33 | Evento | QUANDO um adolescente informar um `codigo_convite` válido, O SISTEMA DEVE criar a `matricula` e devolver a turma e seus desafios ativos. | A10 | `POST /matriculas` |
| REQ-34 | Indesejado | SE o `codigo_convite` não existir, ENTÃO O SISTEMA DEVE responder 404 `TURMA_NAO_ENCONTRADA`; SE o aluno já estiver matriculado, ENTÃO DEVE responder 200 com a matrícula existente. | A10 | `POST /matriculas` |
| REQ-35 | Indesejado | SE um desafio chegar com `fim` ≤ `inicio`, `especie_alvo_id` inexistente ou turma de outro professor, ENTÃO O SISTEMA DEVE recusar com 422 (datas/espécie) ou 403 (turma). | P03 | `POST /turmas/{id}/desafios` |
| REQ-39 | Opcional | ONDE o usuário estiver matriculado em turma com desafio ativo, QUANDO um registro dele for identificado como a `especie_alvo_id` dentro do período, O SISTEMA DEVE criar `desafio_cumprido` uma única vez e somar `pontos_premio`. | A10, P02 | `GET /me/desafios`; `GET /turmas/{id}/progresso` |

## 8. Relatórios do pesquisador

| ID | Molde | Requisito | Telas | Contrato |
|---|---|---|---|---|
| REQ-36 | Evento | QUANDO o pesquisador consultar ocorrências, O SISTEMA DEVE devolver contagens de registros identificados agregadas por `celula_id`, espécie e mês, filtráveis por `origem`, `especie_id`, período e área. | G01 | `GET /relatorios/ocorrencias` |
| REQ-37 | Evento | QUANDO o pesquisador pedir a exportação, O SISTEMA DEVE gerar CSV com as colunas `celula_id`, `centro_lat`, `centro_lon`, `especie_id`, `nome_cientifico`, `origem`, `mes`, `contagem` — e nenhuma coluna de usuário. | G01 | `GET /relatorios/ocorrencias.csv` |

## 9. Transversais

| ID | Molde | Requisito | Telas | Contrato |
|---|---|---|---|---|
| REQ-40 | Ubíquo | A API e o worker DEVEM expor, em formato Prometheus, latência por rota, profundidade das filas e o tempo entre `recebido_em` e a aplicação do resultado. | — | `/actuator/prometheus`, `/metrics` |
| REQ-42 | Ubíquo | O SISTEMA DEVE responder erros no formato `application/problem+json` (RFC 9457) com um campo `codigo` estável (ex.: `FORA_DA_AREA`). | todas | `components.schemas.Problema` |

## Matriz requisito → teste (envelope "testes")

Cada REQ terá ao menos um teste nomeado `REQ-xx_<descricao>` (JUnit, pytest ou Jest). A verificação de cobertura está em QA-05.
