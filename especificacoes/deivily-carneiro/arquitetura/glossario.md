# Glossário (arc42 §12)

Vocabulário único para telas, requisitos, contratos e código. Coluna **No modelo** aponta o nome técnico.

| Termo | Definição | No modelo |
|---|---|---|
| Adolescente | Usuário de 13 a 17 anos que joga pelo app; público-alvo é 13–15 (FI-01) | `usuario.papel = adolescente` |
| Área pública | Praça, parque, jardim ou orla cadastrado; único tipo de destino sugerido pelo app | `area_publica` |
| Área atendida | Território do município de João Pessoa; fora dela, registro é recusado | `limite_municipal` (2507507) |
| Captura | Foto + localização + instante, criada no aparelho, ainda não aceita pelo servidor | item da fila local |
| Catálogo (de espécies) | Lista oficial e somente leitura de espécies do recorte de JP | `especie_catalogo` |
| Célula pública | Quadrado de 250 m × 250 m de uma grade fixa (SIRGAS 2000 / UTM 25S); menor unidade de localização exposta a terceiros | `registro.celula_publica` |
| Código de convite | 8 caracteres que o professor compartilha para o aluno entrar na turma | `turma.codigo_convite` |
| Confiança | Número de 0 a 1 que o identificador atribui à sua melhor hipótese | `registro.confianca` |
| Conquista | Marco com critério publicado e determinístico (ex.: "registrou 10 espécies diferentes") | `conquista`, `usuario_conquista` |
| Consentimento | Decisão do responsável que libera (ou não) o envio de registros do adolescente | `consentimento`, `usuario.status_consentimento` |
| Desafio | Missão de turma: registrar uma espécie-alvo num período, opcionalmente numa área, com meta coletiva | `desafio` |
| Descoberta | Primeira vez que um usuário registra uma espécie com sucesso; compõe o herbário | `descoberta` |
| Estado terminal | `identificado`, `nao_identificado` ou `falhou`; dele o registro não sai | `registro.status` |
| Exótica invasora | Espécie não nativa que se espalha e ameaça a flora nativa; foco do pesquisador | `especie_catalogo.origem = exotica_invasora` |
| Fila local | Armazenamento no aparelho das capturas ainda não aceitas | SQLite do app |
| Herbário | Nome, na interface, do catálogo pessoal de descobertas (tela A06) | `descoberta` |
| Idempotency-Key | UUID gerado no aparelho por captura; reenviar com a mesma chave não cria outro registro | `registro.idempotency_key` |
| k-anonimato | Uma célula só é mostrada se ao menos k usuários distintos registraram nela (k = 3) | `parametro_jogo.k_anonimato_celula` |
| Lançamento de XP | Uma linha do livro-razão de pontos, com origem única | `lancamento_xp` |
| Limiar de confiança | Confiança mínima para considerar a planta identificada | `parametro_jogo.limiar_confianca` |
| Meta coletiva | Nº de registros válidos da turma que conclui o desafio para todos | `desafio.meta_coletiva` |
| Nível | Faixa de progresso derivada da pontuação: nível *n* exige `100·(n−1)²` XP (1: 0; 2: 100; 3: 400; 4: 900) | `usuario.nivel` |
| Nativa | Espécie de ocorrência natural no Brasil (aqui, em especial da Mata Atlântica) | `origem = nativa` |
| Outbox | Tabela que guarda, na mesma transação do registro, o evento a publicar | `outbox_evento` |
| Professor | Usuário adulto que cria turmas e desafios | `papel = professor` |
| Pesquisador | Pesquisador ou gestor ambiental que consulta dados agregados | `papel = pesquisador` |
| Registro | Captura aceita pelo servidor, com estado de identificação | `registro` |
| Responsável | Pai, mãe ou responsável legal que decide o consentimento | `consentimento.email_responsavel_hash` |
| Turma | Grupo de alunos de um professor | `turma`, `matricula` |
| Worker | Processo que identifica a planta a partir da foto | contêiner `worker` |
| XP | Pontos de experiência | `lancamento_xp.pontos`, `usuario.pontuacao_total` |
