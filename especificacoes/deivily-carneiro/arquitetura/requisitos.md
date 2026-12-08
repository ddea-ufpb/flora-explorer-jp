# Requisitos — Flora Explorer JP (EARS)

> Sintaxe EARS (Mavin et al., 2009) nos cinco moldes: **Ubíquo**, **Evento** (QUANDO), **Estado** (ENQUANTO), **Indesejado** (SE … ENTÃO), **Opcional** (ONDE).
> "O SISTEMA" = conjunto app + API + worker, salvo quando o requisito nomeia o contêiner (O APP, A API, O WORKER).
> Ids estáveis e com lacunas propositais por grupo (novos requisitos entram sem renumerar). Coluna **Verificação**: como o teste decide passou/falhou.
> **[C]** = requisito crítico: exige teste de injeção de falha no APPLY (ver `qualidade.md`, Q5).
> Coluna **MVP**: requisitos das features 1–3 do FI-01 (S) ou das features 4–5 (N).

## 1. Conta, autenticação e consentimento

| Id | Molde | Requisito | Verificação | Telas | MVP |
|---|---|---|---|---|---|
| REQ-01 | Ubíquo | O SISTEMA DEVE autenticar todo usuário por um provedor OIDC e NÃO DEVE armazenar senhas. | Teste de integração: não existe coluna/tabela de senha; `POST /auth/sessao` só aceita `id_token` OIDC válido | X01 | S |
| REQ-02 | Evento | QUANDO um adolescente concluir o cadastro, O SISTEMA DEVE criar `usuario` com `status_consentimento = pendente` e enviar ao `email_responsavel` um link pessoal de decisão, válido por 7 dias enquanto a decisão estiver pendente. | Teste: após `POST /contas/adolescente`, existe `consentimento` com `expira_em = criado_em + 7 d` e 1 e-mail no servidor SMTP de teste | A10 | S |
| REQ-03 [C] | Estado | ENQUANTO `usuario.status_consentimento` ≠ `concedido`, A API DEVE recusar `POST /registros` desse usuário com HTTP 403 e `type = consentimento-pendente`. | Teste de integração por estado (`pendente`, `negado`, `revogado`) | A04, A10 | S |
| REQ-04 | Ubíquo | O SISTEMA DEVE guardar do usuário apenas `oidc_provedor`, `oidc_sub`, `apelido` e, para adolescentes, `ano_nascimento`; NÃO DEVE guardar nome civil, e-mail próprio nem foto de perfil vindos do provedor. | Teste de esquema + inspeção do mapeamento das *claims* | X01, A10 | S |
| REQ-05 | Evento | QUANDO o responsável registrar uma decisão em X02, O SISTEMA DEVE gravar `decisao`, `decidido_em` e apagar `email_responsavel` (mantendo apenas `email_responsavel_hash`). | Teste: após decisão, `email_responsavel IS NULL` | X02 | S |
| REQ-06 | Indesejado | SE `ano_nascimento` indicar idade inferior a 13 anos, ENTÃO O SISTEMA DEVE recusar o cadastro com HTTP 422 `type = idade-fora-do-publico`. | Teste de borda: 12 anos recusa, 13 aceita | A10 | S |
| REQ-07 | Indesejado | SE o link for usado após `expira_em` com a decisão ainda `pendente`, ou pedir uma transição diferente de `pendente → concedido/negado` e `concedido → revogado`, ENTÃO O SISTEMA DEVE responder HTTP 410 (expirado) ou 409 (transição inválida), e A10 DEVE oferecer ao adolescente reenviar o pedido. | Teste com relógio controlado (dia 8) e com cada transição proibida | X02, A10 | S |
| REQ-07a | Ubíquo | O SISTEMA DEVE permitir ao professor criar o próprio perfil no primeiro acesso ao painel; o papel `pesquisador` DEVE ser concedido apenas por administrador. Contas recém-autenticadas sem perfil ficam com `papel = visitante`, sem acesso a dados. | Teste: `visitante` recebe 403 em todas as rotas exceto `/me` e `/contas/*` | X01 | S |
| REQ-08 | Evento | QUANDO o responsável revogar o consentimento, O SISTEMA DEVE bloquear novos envios imediatamente e excluir fotos e `registro.geom` do adolescente em até 15 dias, mantendo apenas contagens agregadas já publicadas. | Teste: job de expurgo remove objetos do bucket e linhas; contagem agregada inalterada | X02 | S |
| REQ-09 | Ubíquo | O SISTEMA DEVE autorizar cada operação pelo `papel` do usuário e pela propriedade do recurso (dono do registro; professor da turma). | Matriz de testes papel × operação (403 esperado nas células proibidas) | todas | S |

## 2. Captura e envio (app)

| Id | Molde | Requisito | Verificação | Telas | MVP |
|---|---|---|---|---|---|
| REQ-10 | Ubíquo | O APP DEVE obter fotos somente pela câmera do próprio aplicativo; NÃO DEVE permitir importar da galeria. | Teste de UI: não há seletor de galeria em A02 | A02 | S |
| REQ-11 [C] | Evento | QUANDO uma foto for capturada, O APP DEVE remover todos os metadados EXIF antes de gravá-la no armazenamento local. | Teste: arquivo na fila local não contém segmento APP1/EXIF | A02 | S |
| REQ-12 | Evento | QUANDO o adolescente confirmar a captura em A03, O APP DEVE gravar na fila local `idempotency_key` (UUIDv4), `hash_foto` (SHA-256), lon, lat, `precisao_m` e `capturado_em` **antes** de qualquer tentativa de envio. | Teste: matar o app logo após confirmar não perde a captura | A03, A04 | S |
| REQ-13 | Estado | ENQUANTO o dispositivo estiver sem rede, O APP DEVE manter as capturas na fila local e exibir a contagem de pendentes em A01 e A04. | Teste em modo avião | A01, A04 | S |
| REQ-14 | Evento | QUANDO a rede voltar, O APP DEVE enviar as capturas pendentes em ordem de `capturado_em`, no máximo 2 em paralelo, repetindo falhas transitórias (5xx, timeout) com recuo exponencial de 2 s a 5 min. | Teste com servidor simulado devolvendo 503 | A04 | S |
| REQ-15 | Indesejado | SE a fila local atingir o limite de capturas pendentes, ENTÃO O APP DEVE bloquear novas capturas e explicar como liberar espaço. *Limite: a definir na Semana 5 (lacuna FI-01 §12).* | Teste com limite configurado | A02, A04 | S |
| REQ-16 [C] | Evento | QUANDO `POST /registros` chegar com `Idempotency-Key` já gravada para o mesmo usuário e o mesmo `hash_foto`, A API DEVE devolver HTTP 200 com o registro existente, sem criar outro. | Teste concorrente: 3 requisições simultâneas → 1 linha, 3 respostas com o mesmo `id` | A04 | S |
| REQ-17 | Indesejado | SE a `Idempotency-Key` já existir para o usuário com `hash_foto` diferente, ENTÃO A API DEVE responder HTTP 409 `type = chave-reutilizada`. | Teste de integração | A04 | S |
| REQ-18 [C] | Indesejado | SE o ponto não estiver contido no limite municipal de João Pessoa (`limite_municipal.codigo_ibge = '2507507'`), ENTÃO A API DEVE responder HTTP 422 `type = fora-da-area` e o banco DEVE rejeitar a inserção mesmo se a API não verificar (trigger *fail-closed*). | Teste de API + teste de banco inserindo direto | A03, A04 | S |
| REQ-19 | Indesejado | SE `precisao_m` > 100, ENTÃO A API DEVE responder HTTP 422 `type = precisao-insuficiente`; O APP DEVE pedir confirmação no mapa quando `precisao_m` > 50. | Teste de borda (50/51, 100/101) | A03 | S |
| REQ-20 | Indesejado | SE `capturado_em` for anterior a `recebido_em − 7 dias` ou posterior a `recebido_em + 5 min`, ENTÃO A API DEVE responder HTTP 422 `type = data-captura-invalida`. | Teste com relógio controlado | A04 | S |
| REQ-21 | Indesejado | SE o usuário exceder `limite_registros_hora` (60) registros aceitos na última hora, ENTÃO A API DEVE responder HTTP 429 com `Retry-After`. | Teste: 61º envio em 1 h → 429 | A04 | S |
| REQ-22 [C] | Evento | QUANDO um registro válido for aceito, A API DEVE gravar, na **mesma transação**, a linha em `registro` (`status = pendente`) e a linha em `outbox_evento`, e responder HTTP 202 com `id` e `status`. | Teste: falha forçada após o INSERT do registro desfaz ambos | A04, A05 | S |
| REQ-23 | Ubíquo | O SISTEMA DEVE armazenar fotos em bucket privado e entregá-las apenas ao autor do registro, por URL pré-assinada válida por no máximo 5 min. | Teste: outro usuário recebe 404; URL expira | A05, A06 | S |
| REQ-24 | Ubíquo | O APP NÃO DEVE coletar localização em segundo plano; a posição é lida apenas em A01 (consulta de áreas) e em A03 (captura). | Revisão de permissões do manifesto (sem `ACCESS_BACKGROUND_LOCATION` / `Always`) | A01, A03 | S |

## 3. Processamento assíncrono (identificação)

| Id | Molde | Requisito | Verificação | Telas | MVP |
|---|---|---|---|---|---|
| REQ-30 | Evento | QUANDO existir `outbox_evento` com `publicado_em IS NULL`, A API DEVE publicá-lo em `registro.identificar` com confirmação do broker e só então preencher `publicado_em` (entrega pelo menos uma vez). | Teste: derrubar o broker, voltar → evento publicado | — | S |
| REQ-31 | Evento | QUANDO o worker consumir `registro.identificar`, O WORKER DEVE publicar exatamente um `registro.identificado` por tentativa bem-sucedida e só então confirmar (*ack*) a mensagem. | Teste com *kill* entre processamento e *ack* → reentrega, um resultado efetivo | — | S |
| REQ-32 | Indesejado | SE o processamento falhar, ENTÃO O WORKER DEVE reprocessar até 3 tentativas com recuo (10 s, 60 s, 300 s) e, esgotadas, enviar à fila de mensagens mortas; A API DEVE então marcar o registro como `falhou`. | Teste com identificador que lança exceção | A05 | S |
| REQ-33 [C] | Evento | QUANDO chegar `registro.identificado` para registro que já não está `pendente`, A API DEVE descartá-lo sem alterar dados nem creditar XP. | Teste: entregar o mesmo resultado 2× → 1 lançamento | — | S |
| REQ-34 | Indesejado | SE `confianca` < `limiar_confianca`, ENTÃO A API DEVE gravar `status = nao_identificado` com até 3 `candidatos` e NÃO DEVE creditar XP de identificação. | Teste de borda (0,699/0,700) | A05 | S |
| REQ-35 | Opcional | ONDE o perfil `identificador = mock` estiver ativo, O WORKER DEVE associar uma `especie_catalogo` sorteada do catálogo com `confianca = 1.000` e `modelo_versao = 'mock'`. | Teste unitário do worker | A05 | S |
| REQ-36 | Ubíquo | O SISTEMA DEVE levar todo registro aceito a um estado terminal em até 10 min e DEVE emitir alerta quando houver registro `pendente` há mais de 10 min. | Métrica `registro_pendente_idade_max_segundos` + regra de alerta | A05 | S |

## 4. Gamificação e catálogo pessoal

| Id | Molde | Requisito | Verificação | Telas | MVP |
|---|---|---|---|---|---|
| REQ-40 [C] | Evento | QUANDO um registro passar a `identificado`, A API DEVE inserir `lancamento_xp` (`origem = registro`) e somar os pontos a `usuario.pontuacao_total` **na mesma transação**; a unicidade (`usuario_id`, `origem`, `origem_id`) DEVE impedir crédito duplo. | Teste concorrente + invariante `pontuacao_total = Σ lancamento_xp.pontos` | A05, A08 | S |
| REQ-41 [C] | Evento | QUANDO for o primeiro registro identificado do usuário para uma espécie, A API DEVE criar `descoberta` e creditar `xp_primeira_descoberta`; duas confirmações simultâneas da mesma espécie DEVEM gerar uma única descoberta. | Teste concorrente: 2 resultados simultâneos da mesma espécie → 1 `descoberta` | A05, A06 | S |
| REQ-42 | Ubíquo | O SISTEMA DEVE derivar `usuario.nivel` de `pontuacao_total` pela regra de `parametro_jogo.xp_por_nivel_base` e atualizá-lo na mesma transação do crédito. | Teste de tabela (0→1, 100→2, 400→3) | A05, A08 | S |
| REQ-43 | Evento | QUANDO o critério de uma `conquista` for satisfeito, A API DEVE concedê-la uma única vez (`usuario_conquista` PK) e incluí-la em `conquistas_novas` da resposta de `GET /registros/{id}`. | Teste unitário do avaliador + teste de unicidade | A05, A08 | S |
| REQ-44 | Ubíquo | O SISTEMA DEVE conceder recompensas apenas por regras determinísticas e publicadas; NÃO DEVE oferecer recompensa aleatória, caixa de recompensa, compra ou moeda paga. | Revisão: `conquista.criterio` sem sorteio; ausência de rotas de pagamento | A05, A08 | S |
| REQ-45 | Ubíquo | O SISTEMA NÃO DEVE exibir ranking nominal entre adolescentes; o progresso individual é visível apenas ao próprio adolescente e ao professor das suas turmas. | Teste de autorização + revisão de telas | A08, A09, P02 | S |
| REQ-46 | Ubíquo | O SISTEMA NÃO DEVE enviar notificações que pressionem o retorno ao app (sequências diárias, "você vai perder…"). | Revisão de textos e de gatilhos de notificação | A01, A08 | S |

## 5. Exploração, espécies e desafios

| Id | Molde | Requisito | Verificação | Telas | MVP |
|---|---|---|---|---|---|
| REQ-50 | Evento | QUANDO A01 consultar `GET /areas-publicas` com lon/lat, A API DEVE devolver as `area_publica` cujo polígono esteja a até 2 km do ponto, ordenadas por distância, com os desafios ativos das turmas do usuário. | Teste com áreas a 1,9 km e 2,1 km | A01 | S |
| REQ-51 | Ubíquo | O SISTEMA DEVE indicar como destino de exploração apenas `area_publica` cadastrada; NÃO DEVE apontar o local de registros de outros usuários. | Teste: resposta de `/areas-publicas` não contém dados de `registro` | A01, A09 | S |
| REQ-52 | Evento | QUANDO uma espécie for solicitada, A API DEVE devolver o perfil de `especie_catalogo`, incluindo `cuidado` quando existir. | Teste de contrato | A07 | S |
| REQ-53 | Evento | QUANDO o resultado for uma espécie com `origem = exotica_invasora`, O APP DEVE mostrar orientação para **não** arrancar nem manusear a planta. | Teste de UI | A05, A07 | S |
| REQ-54 | Evento | QUANDO o adolescente informar `codigo_convite` válido, A API DEVE criar `matricula`; SE o código for inválido ou a turma estiver inativa, ENTÃO DEVE responder HTTP 404. | Teste de integração | A09 | N |
| REQ-55 | Evento | QUANDO um registro identificado tiver `especie_id = desafio.especie_alvo_id` de desafio ativo de turma do autor, com `capturado_em` entre `inicio` e `fim` e, se houver `area_publica_id`, ponto contido na área, A API DEVE criar `participacao_desafio` (uma por usuário e desafio) e creditar `pontos_premio` uma única vez. | Teste de cada condição isolada + teste concorrente | A05, A09 | N |

## 6. Professor

| Id | Molde | Requisito | Verificação | Telas | MVP |
|---|---|---|---|---|---|
| REQ-60 | Evento | QUANDO o professor criar uma turma, A API DEVE gerar `codigo_convite` único de 8 caracteres de um alfabeto sem caracteres ambíguos. | Teste de unicidade com colisão forçada | P01 | N |
| REQ-61 | Ubíquo | A API DEVE expor ao professor, por aluno das suas turmas, apenas `apelido`, `nivel`, `pontuacao_total`, contagem de registros, contagem de descobertas e participações em desafios; NÃO DEVE expor `registro.geom`, `celula_publica` nem fotos. | Teste de contrato: schema de resposta não contém esses campos | P02 | N |
| REQ-62 | Indesejado | SE `fim` ≤ `inicio`, `pontos_premio` fora de 1–500 ou `especie_alvo_id` inexistente, ENTÃO A API DEVE responder HTTP 422 indicando o campo. | Teste de borda | P03 | N |
| REQ-63 | Evento | QUANDO o professor desativar uma turma, A API DEVE encerrar seus desafios ativos e impedir novas matrículas, preservando o histórico. | Teste de integração | P01 | N |

## 7. Pesquisador / gestor ambiental

| Id | Molde | Requisito | Verificação | Telas | MVP |
|---|---|---|---|---|---|
| REQ-70 [C] | Ubíquo | A API DEVE expor ocorrências apenas agregadas por `celula_publica` (grade de 250 m em SRID 31985); nenhuma operação DEVE devolver `registro.geom` a quem não é o autor. | Teste de contrato em todas as rotas + teste de banco no papel `pesquisador` | R01, R02 | N |
| REQ-71 [C] | Indesejado | SE uma célula tiver menos de `k_anonimato_celula` (3) usuários distintos no filtro consultado, ENTÃO A API DEVE omitir a célula. | Teste com 2 e 3 usuários na mesma célula | R01, R02 | N |
| REQ-72 | Ubíquo | A API DEVE considerar nas agregações apenas registros `identificado` com `finalizado_em` anterior a `agora − atraso_publicacao_h` (24 h). | Teste com relógio controlado | R01, R02 | N |
| REQ-73 | Evento | QUANDO o pesquisador solicitar exportação, A API DEVE gerar CSV com as mesmas agregações e restrições de REQ-70 a REQ-72. | Teste: CSV e GeoJSON da mesma consulta têm as mesmas células | R02 | N |

## 8. Catálogo, API e operação

| Id | Molde | Requisito | Verificação | Telas | MVP |
|---|---|---|---|---|---|
| REQ-80 | Ubíquo | A API DEVE ser servida sob o prefixo `/api/v1` e descrita em `contratos/api-v1.openapi.yaml`; mudança incompatível DEVE criar `/api/v2`. | Teste de contrato gerado do OpenAPI na CI | todas | S |
| REQ-81 | Indesejado | SE uma requisição falhar, ENTÃO A API DEVE responder `application/problem+json` (RFC 9457) com `type`, `title`, `status` e, quando aplicável, `campo`. | Teste de contrato dos erros | todas | S |
| REQ-82 | Ubíquo | O SISTEMA DEVE expor métricas Prometheus: `registro_ponta_a_ponta_segundos` (histograma), profundidade das filas, `registro_pendente_idade_max_segundos` e latência HTTP por rota. | Teste: `/actuator/prometheus` contém as séries | — | S |
| REQ-85 | Evento | QUANDO o job de importação for executado, O SISTEMA DEVE carregar o recorte de espécies de João Pessoa a partir do Flora e Funga do Brasil em `especie_catalogo`, de forma idempotente por `nome_cientifico`; O SISTEMA NÃO DEVE consultar a fonte externa em tempo de execução. | Teste: rodar 2× → mesma contagem | A07 | S |
| REQ-86 | Ubíquo | O SISTEMA DEVE manter `especie_catalogo` somente leitura para todos os papéis de aplicação; apenas o papel de banco do job de importação escreve nela. | Teste de banco: INSERT pelo papel da API falha | A07 | S |
| REQ-90 | Ubíquo | O SISTEMA DEVE atender WCAG 2.2 nível AA em todas as telas. | Auditoria automatizada (axe) + roteiro manual com TalkBack/VoiceOver | todas | S |
