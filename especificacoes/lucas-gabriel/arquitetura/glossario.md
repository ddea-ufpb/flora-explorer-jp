# Glossário (arc42 §12)

| Termo | Definição | Nome no modelo |
|---|---|---|
| Adolescente / jogador | Usuário de 13–15 anos que usa o app para explorar e registrar plantas | `usuario.papel = adolescente` |
| Professor | Usuário do painel que cria turmas e desafios | `papel = professor` |
| Pesquisador / gestor ambiental | Usuário do painel que consulta ocorrências agregadas | `papel = pesquisador` |
| Apelido | Nome gerado pelo sistema, único nome do jogador visível a terceiros | `usuario.apelido` |
| Registro | Uma foto geolocalizada enviada por um jogador, com seu estado de identificação | `registro` |
| `client_uuid` | Identificador gerado no aparelho no momento da captura; torna o envio idempotente | `registro.client_uuid` |
| Registro local | Registro que ainda só existe no aparelho (sem rede ou não enviado) | SQLite do app |
| Identificação | Associação de um registro a uma espécie do catálogo, feita pelo worker | `registro.especie_id`, `confianca` |
| Confiança | Probabilidade (0–1) devolvida pelo worker para a espécie sugerida | `registro.confianca` |
| Limiar de confiança | Valor mínimo (0,70) para aceitar a identificação | configuração |
| Espécie / catálogo | Conjunto fechado de espécies de João Pessoa importado do Reflora | `especie_catalogo` |
| Origem | Classificação da espécie: nativa, exótica ou exótica invasora | `especie_catalogo.origem` |
| Espécie invasora | Exótica que se espalha e ameaça o ecossistema local | `origem = exotica_invasora` |
| Descoberta | Primeira vez que um jogador tem uma espécie identificada; compõe seu catálogo pessoal | `descoberta` |
| Catálogo pessoal | Visão do catálogo com as descobertas do jogador marcadas | `GET /me/catalogo` |
| Pontos / pontuação | Recompensa por registro identificado e por conquistas | `pontuacao_total`, `pontos_concedidos` |
| Nível | Faixa de pontuação do jogador | `usuario.nivel`, `nivel_limiar` |
| Conquista | Medalha desbloqueada uma única vez ao cumprir um critério | `conquista`, `conquista_usuario` |
| Turma | Grupo de alunos de um professor, com código de convite | `turma`, `matricula` |
| Código de convite | 6 caracteres que o aluno digita para entrar na turma | `turma.codigo_convite` |
| Desafio semanal | Meta lançada pelo professor: encontrar uma espécie-alvo num período | `desafio_semanal` |
| Célula | Quadrado da grade de 0,005° (≈ 550 m) usado para mostrar localização sem expor o ponto exato | `celula_id` |
| Ocorrência | Contagem agregada de registros identificados por célula, espécie e mês | `GET /relatorios/ocorrencias` |
| Área atendida | Polígono do município de João Pessoa; registros fora dele são recusados | `area_atendida` |
| Outbox | Tabela onde eventos são gravados na mesma transação do registro antes de irem para a fila | `outbox_evento` |
| Worker | Serviço Python que consome registros e devolve a identificação | contêiner `worker` |
| DLQ | Fila de mensagens que esgotaram as tentativas | `registro.recebido.dlq` |
| Aceite de termos | Concordância do usuário com os termos de uso e privacidade, obrigatória para registrar | `usuario.aceite_termos_em` |
