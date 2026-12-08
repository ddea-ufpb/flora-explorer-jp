# Dados, privacidade e impacto (arc42 §8 — conceito transversal)

> O FI-01 deixou a seção 8 em branco. Este documento a preenche no formato da disciplina: **dado identificado → mitigação que vira restrição técnica → o que fica em aberto**. Tudo aqui é decisão desta especificação, não do FI-01, e deve ser conferido pela dupla antes do `/paul:init`.

## 1. Que dados o sistema toca

| Dado | De quem | Sensível? | Por que é necessário | Onde |
|---|---|---|---|---|
| Ponto exato e instante da captura | adolescente | **Sim** — localização de menor | conferir área atendida e área de desafio; base da célula pública | `registro.geom`, `capturado_em` |
| Foto da planta | adolescente (autor); frequentadores (se aparecerem) | **Sim** — pode conter rostos de terceiros | identificação da espécie; herbário pessoal | bucket privado, `registro.foto_chave` |
| Identificador OIDC | todos | Médio | autenticação | `usuario.oidc_sub` |
| Apelido, ano de nascimento | adolescente | Baixo | exibição; idade mínima | `usuario` |
| E-mail do responsável | responsável | Médio | pedir consentimento | `consentimento.email_responsavel` (apagado após decisão) |
| Pontos, nível, conquistas | adolescente | Baixo | jogo; acompanhamento do professor | `lancamento_xp`, `usuario`, `usuario_conquista` |
| Turmas e matrículas | professor, adolescente | Baixo | desafios escolares | `turma`, `matricula` |
| Ocorrências agregadas | — (derivado) | Não, após agregação | pesquisa e gestão | *view* `ocorrencia_celula` |

## 2. O dado mais sensível — e por quê

**O par (ponto exato, instante) dos registros de um adolescente.** Uma sequência desses pares revela rotina: onde mora, onde estuda, em que horário passa sozinho por uma praça. É dado de menor de idade, com risco à integridade física se exposto — mais grave que a foto, que já não carrega EXIF e não é mostrada a terceiros.

## 3. Mitigações e o que mudam na especificação

| Mitigação | O que ela muda na especificação |
|---|---|
| Ponto exato nunca sai para terceiros; camada pública por célula de 250 m | coluna `celula_publica` preenchida por trigger; schemas `ProgressoAluno` e `ColecaoCelulas` sem coordenadas; REQ-61, REQ-70; ADR-0003 |
| Célula só aparece com ≥ 3 usuários distintos e 24 h de atraso | *view* agregada com `HAVING count(DISTINCT usuario_id) >= k`; filtro por `finalizado_em`; REQ-71, REQ-72 — **preserva a função** (o pesquisador tem o mapa) em vez de amputá-la |
| EXIF removido no aparelho e reconferido na API | REQ-11; erro `foto-invalida`; teste com arquivo EXIF |
| Fotos só para o autor, por URL de 5 min | bucket privado; operação `obterFotoRegistro` com checagem de dono; REQ-23; ADR-0006 |
| Sem localização em segundo plano | manifesto sem permissão *background*; REQ-24 |
| Destinos só em áreas públicas | tabela `area_publica`; REQ-51 — o app nunca leva o adolescente a um quintal ou terreno privado |
| Consentimento do responsável e revogação com expurgo | tabelas `consentimento`, `status_consentimento`; REQ-02 a REQ-08; ADR-0007 |
| Minimização da identidade | sem nome civil, e-mail próprio ou foto de perfil; REQ-04 |
| Privilégio mínimo no banco | papéis `flora_api`, `flora_importador`, `flora_leitura_pesquisa`; worker sem credencial de banco (c4-conteineres) |

## 4. Consequências não pretendidas

| Consequência | Ampliar / mitigar / evitar | Como |
|---|---|---|
| Adolescentes entram em áreas perigosas ou propriedade privada atrás de uma espécie | **Evitar** | destinos só em `area_publica` (REQ-51); nenhum mapa de "onde a espécie rara está" para o adolescente |
| Arrancar plantas invasoras (ou tóxicas) "para ajudar" | **Mitigar** | aviso de não manuseio e campo `cuidado` (REQ-52, REQ-53) |
| Turma vira competição que expõe quem não tem celular | **Mitigar** | sem ranking (REQ-45), meta coletiva (ADR-0012), P02 ordenado por apelido |
| Gamificação induz uso compulsivo | **Evitar** | sem sorteio, sequência diária ou notificação de pressão (ADR-0011, REQ-44, REQ-46) |
| Professores usam o app para avaliar alunos | **Mitigar** | P02 orienta a não usar pontos como nota; "controle de notas" fora de escopo (FI-01 §5) |
| Dados mostram onde o órgão ambiental deveria agir | **Ampliar** | R01/R02 com filtro de exóticas invasoras e exportação CSV |
| Espécie rara em área pouco visitada nunca aparece no mapa (k-anonimato) | aceitar, com transparência | nota metodológica em R01 e R02 |
| Picos de jovens em parques pequenos | **Mitigar** | desafios podem não indicar área; professor escolhe a área |

## 5. O que fica em aberto

| Decisão de dados não tomada | Por que ainda não | Quando |
|---|---|---|
| Base legal definitiva e prazo de expurgo (hoje: consentimento do responsável; 15 dias) | depende de orientação jurídica da universidade e da leitura do Decreto 12.880/2026 | antes do `/paul:init` |
| Desfoque automático de rostos | desnecessário enquanto fotos não forem mostradas a terceiros; vira obrigatório se houver validação por especialista | quando a validação for requisito |
| Retenção de fotos de registros antigos | depende do uso pelo modelo de IA (reentreino?) | Semana 4, junto com a escolha do modelo |
| Tamanho máximo da fila local no aparelho | FI-01 §12 | Semana 5 |
| Hospedagem e região do armazenamento | MVP roda local; piloto com escola exige decisão | antes de qualquer piloto |
