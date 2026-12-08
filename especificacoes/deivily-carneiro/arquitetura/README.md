# Arquitetura — Flora Explorer JP

Especificação arquitetural do sistema completo (app do adolescente, painel do professor, painel do pesquisador e consentimento do responsável), escrita como entrada do `/paul:init` e do `/paul:plan`.

- **Autor:** Deivily Breno Silva Carneiro · DINF00071 · 2026.2
- **Base:** FI-01 de 2026-09-23 (Deivily Carneiro e Lucas Fontes)
- **Data:** 2026-10-27

## 1. Padrão escolhido: arc42 enxuto

**Referência:** Starke, G.; Hruschka, P. *arc42 — template for documentation of software and system architecture* (https://arc42.org), usado como índice; dentro de cada seção, o padrão mais adequado ao tipo de informação:

| Peça | Padrão | Referência |
|---|---|---|
| Contexto e contêineres | C4, níveis 1 e 2, em Mermaid | Brown, *The C4 model* (c4model.com) |
| Decisões | ADR no formato MADR | Nygard (2011); adr.github.io/madr |
| Requisitos | EARS (cinco moldes) | Mavin et al., IEEE RE 2009 |
| Contratos | OpenAPI 3.1 (síncrono) e AsyncAPI 3.0 (fila) | spec.openapis.org; asyncapi.com |
| Qualidade | Cenários de seis partes | Bass, Clements, Kazman, *Software Architecture in Practice*, 4ª ed. |

### Por que arc42 enxuto — à luz das seis informações que o PAUL consome

| O PAUL precisa de… | Onde está aqui | Como vira insumo do plano |
|---|---|---|
| **Limites e vizinhos** | `c4-contexto.md` (dentro/fora, partes afetadas) e `c4-conteineres.md` (responsabilidades, "não faz") | Escopo do PROJECT.md; *boundaries* de cada plano ("o worker não escreve no banco") |
| **Decisões e porquês** | `adr/` (12 ADRs, com opções descartadas) | Decisões que o agente não reabre a cada sessão; a AUDIT cobra desvio contra ADR aceito |
| **Contratos** | `contratos/api-v1.openapi.yaml`, `contratos/eventos.asyncapi.yaml`, `contratos/modelo-dados.md` | Tarefas com `files` e `verify` precisos (operationId, tabela, coluna) |
| **Requisitos testáveis** | `requisitos.md` (EARS, ids REQ-xx, coluna de verificação) | Critérios de aceite Given/When/Then quase diretos: Given = estado; When = gatilho EARS; Then = resposta |
| **Qualidade com medida** | `qualidade.md` (Q1–Q5, um por item do envelope) | ACs do envelope; Q5 define a injeção de falha do APPLY |
| **Restrições** | §3 deste README, `dados-e-privacidade.md` | O que a AUDIT (persona Compliance) verifica: stack, LGPD/ECA Digital, privilégio mínimo |

Alternativas consideradas: **arc42 completo** — seções como "visão de tempo de execução" e "riscos técnicos" duplicariam requisitos e ADRs num trabalho de 60 h; **4+1 / ISO 42010** — forte em visões, fraco em requisitos testáveis e contratos, que são o que o PAUL mais consome; **Kiro / Spec Kit** — bons formatos de spec por *feature*, mas presos a ferramenta e sem lugar natural para ADRs e cenários de qualidade. O arc42 enxuto dá o índice estável e deixa cada informação no formato que melhor vira tarefa.

## 2. Metas (arc42 §1)

**Problema (FI-01 §2):** adolescentes urbanos crescem desconectados da flora de João Pessoa; o ensino é genérico, e espécies nativas e invasoras ficam invisíveis.

**Aposta central (FI-01 §4.4):** exploração física + progressão e conquistas rompem o desinteresse e transformam o adolescente em agente de ciência cidadã.

**MVP (FI-01 §4.3):** features 1–3 — captura geolocalizada com identificação, catálogo pessoal e perfis, gamificação. As features 4 (turmas) e 5 (mapa do pesquisador) estão especificadas, marcadas como pós-MVP.

**Metas de qualidade, em ordem de prioridade:**

1. **Privacidade de menores** — nenhuma tela ou rota expõe onde um adolescente esteve (ADR-0003, ADR-0006, ADR-0007).
2. **Correção sob concorrência** — reenvio e reentrega nunca duplicam registro nem pontos (ADR-0002, ADR-0005, ADR-0010; Q3).
3. **Funcionar com rede ruim** — captura offline e resultado assíncrono honesto (ADR-0001, ADR-0002, ADR-0004).

**Partes interessadas:** adolescentes; professores; pesquisadores e gestores ambientais; responsáveis; frequentadores dos parques e estudantes sem smartphone (partes afetadas); professor da disciplina (avaliação).

## 3. Restrições (arc42 §2)

| Tipo | Restrição | Fonte |
|---|---|---|
| Prazo | MVP fechável em 60 h de disciplina | FI-01 §10.3 |
| Recursos | Claude Pro; execução parcial com modelo local a partir da Semana 8 | FI-01 §10.3 |
| Stack | TypeScript (React Native/Expo; React + Vite), Java 21 + Spring Boot, Python (worker e importação), PostgreSQL + PostGIS, RabbitMQ, Docker, Prometheus + Grafana | FI-01 §6; ADR-0008 |
| Stack (acrescentada aqui) | MinIO/S3 para fotos; Flyway; Testcontainers; pgTAP; k6; pytest | ADR-0006; `qualidade.md` — **não estavam no FI-01** |
| Domínio do problema | Só flora; só João Pessoa (Mata Atlântica); catálogo reduzido às espécies mais comuns | FI-01 §5, §10.3 |
| Fora de escopo | Rede social/chat; fauna; outros municípios/biomas; notas escolares | FI-01 §5 |
| Legal | LGPD (art. 14, melhor interesse de crianças e adolescentes); ECA Digital — Lei 15.211/2025, em vigor desde 17/03/2026, regulamentada pelo Decreto 12.880/2026 (veda caixas de recompensa em jogos acessíveis a menores) | ADR-0007, ADR-0011 |
| Acessibilidade | WCAG 2.2 AA | Trabalho 1; `../telas/diretrizes.md` |
| Fonte de dados | Flora e Funga do Brasil (JBRJ), importação em lote; o sistema funciona sem ela | FI-01 §10.4; ADR-0009 |
| IA | Modelo real indefinido (TensorFlow × PyTorch, Semana 4); MVP com identificador simulado | FI-01 §11.4, §12; REQ-35 |

## 4. Envelope da disciplina — onde cada item vive

O FI-01 deixou a seção 7 em branco; preenchida aqui.

| Item | Onde vive no sistema | Detalhe |
|---|---|---|
| Persistência | PostgreSQL + PostGIS, esquema `flora`; fotos no bucket privado | `contratos/modelo-dados.md`; Q1 |
| API com contrato | REST `/api/v1` (Spring Boot), OpenAPI 3.1; eventos AsyncAPI 3.0 | `contratos/`; REQ-80, REQ-81; Q2 |
| Componente concorrente | Envio offline em rajada com `Idempotency-Key`; outbox com `SKIP LOCKED`; N workers consumindo `registro.identificar`; consumidor de resultados idempotente; livro-razão de XP com unicidade | ADR-0001, 0002, 0005, 0010; Q3 |
| Desempenho medido | Tempo ponta a ponta envio → resultado e latência de `POST /registros` sob rajada de turma; consulta de áreas próximas | Q4 (k6 + Prometheus/Grafana) |
| Testes | Unitários (JUnit 5, pytest, Jest), integração (Testcontainers), banco (pgTAP), contrato (OpenAPI), carga (k6), injeção de falha nas regras [C] | Q5 |

**A concorrência, em detalhe (FI-01 §7.1):**

| Pergunta | Resposta |
|---|---|
| Que trabalho acontece ao mesmo tempo? | Dezenas de aparelhos de uma turma descarregando a fila offline; vários workers identificando; vários resultados do mesmo aluno sendo aplicados; réplicas do *relay* da outbox |
| Que recurso é compartilhado? | `usuario.pontuacao_total` e `descoberta` (primeira descoberta de cada espécie); a linha de `registro` (resultado × reentrega); a fila `registro.identificar`; `outbox_evento` |
| O que NUNCA pode acontecer? | Uma captura virar dois registros; um registro gerar dois créditos de XP ou duas "primeiras descobertas"; um resultado alterar registro já terminal |
| O que TEM que acabar acontecendo? | Todo registro aceito chega a estado terminal (≤ 10 min, com alerta); toda captura guardada é enviada quando houver rede e consentimento |

**O desempenho, em detalhe (FI-01 §7.2):** operação = envio e identificação (`POST /registros` → `finalizado_em`); carga = 40 usuários, 1 envio a cada 30 s por 10 min, 1/2/4 workers; geração = k6 com fotos e coordenadas de amostra. *Baseline* ainda não medido — meta numérica só depois da primeira medição.

## 5. Índice dos artefatos

| arc42 | Conteúdo | Arquivo |
|---|---|---|
| §1–2 | Metas e restrições | este README |
| §3 | Contexto (C4 nível 1) | [c4-contexto.md](c4-contexto.md) |
| §5 | Contêineres (C4 nível 2) | [c4-conteineres.md](c4-conteineres.md) |
| §8 | Dados, privacidade e impacto | [dados-e-privacidade.md](dados-e-privacidade.md) |
| §9 | Decisões | [adr/](adr/) — ver lista abaixo |
| — | Requisitos (EARS) | [requisitos.md](requisitos.md) |
| — | Contratos e modelo de dados | [contratos/api-v1.openapi.yaml](contratos/api-v1.openapi.yaml), [contratos/eventos.asyncapi.yaml](contratos/eventos.asyncapi.yaml), [contratos/modelo-dados.md](contratos/modelo-dados.md) |
| §10 | Cenários de qualidade | [qualidade.md](qualidade.md) |
| §12 | Glossário | [glossario.md](glossario.md) |
| — | Rastreabilidade tela ↔ contrato ↔ requisito | [rastreabilidade.md](rastreabilidade.md) |
| — | Telas | [../telas/](../telas/) |

**ADRs**

| Id | Decisão | Status |
|---|---|---|
| [0001](adr/0001-processar-identificacao-em-worker-assincrono.md) | Identificação em worker Python assíncrono via RabbitMQ | aceita |
| [0002](adr/0002-captura-offline-first-com-envio-idempotente.md) | Fila local no aparelho + envio idempotente | aceita |
| [0003](adr/0003-separar-ponto-privado-de-celula-publica.md) | Ponto privado × célula pública de 250 m, k = 3, atraso 24 h | aceita |
| [0004](adr/0004-retornar-resultado-por-consulta-periodica.md) | Resultado por consulta periódica no MVP | aceita |
| [0005](adr/0005-creditar-pontos-por-livro-razao-idempotente.md) | Pontos por livro-razão com chave única | aceita |
| [0006](adr/0006-armazenar-fotos-em-bucket-privado-sem-exif.md) | Fotos em bucket privado, sem EXIF, só para o autor | aceita |
| [0007](adr/0007-vincular-conta-de-adolescente-ao-consentimento-do-responsavel.md) | Consentimento do responsável e minimização | **proposta** |
| [0008](adr/0008-separar-painel-web-do-app-mobile.md) | Painel web separado (React + Vite) | aceita |
| [0009](adr/0009-importar-e-congelar-o-catalogo-de-especies.md) | Catálogo importado e somente leitura | aceita |
| [0010](adr/0010-publicar-eventos-pela-outbox-transacional.md) | Outbox transacional | aceita |
| [0011](adr/0011-usar-recompensas-deterministicas-sem-mecanicas-de-retencao-compulsiva.md) | Recompensas determinísticas, sem *loot box* nem pressão | aceita |
| [0012](adr/0012-medir-desafios-de-turma-por-meta-coletiva.md) | Desafios por meta coletiva | aceita |

## 6. Divergências entre o FI-01 e esta especificação

O FI-01 avisa: "o que você não escrever aqui, o agente vai inventar". Esta lista existe para que a auditoria do PROJECT.md saiba onde olhar — cada linha é algo que **não** veio do FI-01.

| # | O que foi decidido aqui | Onde | Por que |
|---|---|---|---|
| 1 | Seções 7 (envelope) e 8 (dados) preenchidas | §4; `dados-e-privacidade.md` | estavam em branco no FI-01 |
| 2 | Consentimento do responsável, papel `visitante`, tela X02 | ADR-0007; REQ-02 a REQ-08, REQ-07a | público de 13–15 anos + localização |
| 3 | Painel web em React + Vite, não React Native | ADR-0008 | FI-01 citava só React Native |
| 4 | MinIO/S3 para fotos | ADR-0006 | FI-01 tinha `foto_url` sem dizer onde |
| 5 | Outbox transacional | ADR-0010 | consequência da fila assíncrona |
| 6 | Resultado por consulta periódica | ADR-0004 | lacuna declarada no FI-01 §6.2 |
| 7 | Entidades novas: `consentimento`, `lancamento_xp`, `outbox_evento`, `turma`, `matricula`, `area_publica`, `limite_municipal`, `parametro_jogo`, `conquista` | `modelo-dados.md` §4 | ver ADR de cada uma |
| 8 | `DesafioSemanal` → `desafio` com período livre e `meta_coletiva` | ADR-0012 | inclusão de alunos sem aparelho |
| 9 | Valores de jogo (10/50 XP, curva de nível) e limiar de confiança 0,70 | `parametro_jogo` | parâmetros provisórios, não decisões |
| 10 | Testcontainers, pgTAP, k6, pytest, Flyway | `qualidade.md` | ferramentas de teste/medição não listadas no FI-01 |
| 11 | Envio retorna **202** (assíncrono); o FI-01 §11.3 já dizia 202 — mantido | REQ-22 | coerente com o FI-01 |
| 12 | Meta de 4 s tratada como hipótese, não como meta | Q4 | FI-01 §7.2 pede baseline antes |
| 13 | Métrica de *recall* > 85% de invasoras (FI-01 §10.1) não entra no MVP | — | MVP usa identificador simulado; volta com o modelo real (Semana 4) |

## 7. Lacunas declaradas

| O que ainda não está decidido | Por que | Quando |
|---|---|---|
| Biblioteca e modelo de IA (TensorFlow × PyTorch), hardware | FI-01 §12 | Semana 4 |
| Tamanho máximo da fila local (REQ-15) | FI-01 §12 | Semana 5 |
| Base legal e prazo de expurgo (ADR-0007) | validação jurídica | antes do `/paul:init` |
| Fluxo de liberação de pesquisadores (hoje: administrador por script) | baixa prioridade no MVP | quando a feature 5 entrar |
| Hospedagem pública | MVP roda em Docker Compose | antes de piloto com escola |
| Tamanho do recorte do catálogo | depende do modelo de IA | Semana 4 |
