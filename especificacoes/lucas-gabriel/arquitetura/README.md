# Flora Explorer JP · Arquitetura

> Trabalho 1 — Programação com Agentes (DINF00071 · 2026.2)
> Entrada: FI-01 do Flora Explorer JP (23/09/2026). Saída: insumo do `/paul:init` e do `/paul:plan`.

## 1. Padrão escolhido: arc42 enxuto

O arc42 (Starke & Hruschka) é usado como **índice**. Cada seção usa o padrão que melhor serve àquela informação:

| Peça | Padrão | Seção arc42 | Arquivo |
|---|---|---|---|
| Metas e restrições | texto | §1–2 | este README (seções 3 e 4) |
| Contexto | C4 nível 1 (Mermaid) | §3 | [c4-contexto.md](c4-contexto.md) |
| Contêineres | C4 nível 2 (Mermaid) | §5 | [c4-conteineres.md](c4-conteineres.md) |
| Decisões | ADR · MADR | §9 | [adr/](adr/) (7 ADRs) |
| Requisitos | EARS | — | [requisitos.md](requisitos.md) (REQ-01 a REQ-42) |
| Contratos e dados | OpenAPI 3.1 · AsyncAPI 3.0 · tabela | — | [contratos/](contratos/) |
| Qualidade | cenários de 6 partes (Bass et al.) | §10 | [qualidade.md](qualidade.md) |
| Glossário | texto | §12 | [glossario.md](glossario.md) |

### 1.1 Justificativa — como o padrão entrega as seis informações da seção 3.1

| Informação que o PAUL consome | Onde está nesta especificação | Por que este padrão entrega bem |
|---|---|---|
| **Limites e vizinhos** → escopo no PROJECT.md e *boundaries* do plano | C4 nível 1 (atores e sistemas externos) e nível 2 (contêineres); seção 4 deste README (fora de escopo) | O C4 obriga a desenhar o que está **fora** da caixa do sistema (Google OAuth, Reflora, IBGE), o que vira fronteira explícita para o agente. |
| **Decisões e porquês** → decisões que o agente não reabre | `adr/0001…0007` | O MADR registra opções descartadas e consequências; o agente lê o "por que não" e não propõe de novo a opção rejeitada. |
| **Contratos** → tasks com `files` e `verify` precisos | `contratos/openapi.yaml`, `contratos/asyncapi.yaml`, `contratos/modelo-dados.md` | Contrato em formato de máquina dá ao agente o caminho, o payload e o código HTTP; o `verify` de cada task vira "a chamada X devolve Y". |
| **Requisitos testáveis** → ACs Given/When/Then | `requisitos.md` (EARS) | Cada molde EARS mapeia direto em Given (estado/condição) / When (gatilho) / Then (resposta). Os ids REQ-xx são citados nas fichas de tela. |
| **Qualidade com medida** → ACs do envelope | `qualidade.md` (5 cenários: persistência, API, concorrência, desempenho, testes) | O cenário de 6 partes força estímulo, artefato e **medida**, o que vira um AC verificável por script. |
| **Restrições** → stack, hospedagem, LGPD | seção 3 deste README + ADR-0004 (privacidade) | Texto curto e normativo; o audit do PAUL compara a implementação contra esta lista. |

Alternativas consideradas: arc42 completo (seções 6–8 e 11 não acrescentam informação consumida pelo PAUL neste estágio, só volume); Spec Kit/Kiro (bons para *features* isoladas, mas não dão visão de contêineres nem cenários de qualidade com medida).

## 2. Metas (arc42 §1)

**O que é:** um jogo mobile de exploração urbana que usa geolocalização e visão computacional para registrar e catalogar espécies de plantas de João Pessoa (FI-01 §1.2).

**Aposta central (FI-01 §4.4):** gamificação + exploração física rompem o desinteresse adolescente por biodiversidade e transformam o jogador em agente de ciência cidadã.

**Metas de qualidade, em ordem de prioridade:**

1. **Nunca perder um registro aceito** — um registro que recebeu `202` sobrevive a queda de qualquer contêiner (cenário QA-01).
2. **Nunca mentir sobre o envio** — o app distingue "salvo no aparelho", "enviado, identificando" e "identificado" (REQ-07, REQ-09).
3. **Privacidade do adolescente** — coordenada exata e foto só para o autor (REQ-28 a REQ-30, ADR-0004).
4. **Resultado rápido sob o sol** — meta provisória de < 4 s da chegada ao resultado (FI-01 §10.1; QA-04).
5. **Correção sob concorrência** — reenvios e processamento paralelo não duplicam registros nem perdem pontos (QA-03).

**Atores:** adolescente (13–15 anos, app mobile), professor (painel web), pesquisador/gestor ambiental (painel web).

## 3. Restrições (arc42 §2)

| Tipo | Restrição | Origem |
|---|---|---|
| Stack | App: React Native (Expo) + TypeScript, com alvo web para o painel (React Native Web). API: Java 21 + Spring Boot 3. Worker: Python 3.12. | FI-01 §6 |
| Persistência | PostgreSQL 16 + PostGIS 3 | FI-01 §6 |
| Mensageria | RabbitMQ 3.13 (filas *quorum*, mensagens persistentes) | FI-01 §6, ADR-0001 |
| Arquivos | Fotos em armazenamento de objetos S3-compatível (MinIO em dev) | decisão desta especificação |
| Observabilidade | Prometheus + Grafana; Spring Actuator/Micrometer | FI-01 §6 |
| Testes | JUnit 5 + Testcontainers (API), Jest (app), pytest (worker), k6 (carga) | FI-01 §6 + esta especificação |
| Execução | Docker Compose em dev; todos os serviços em contêiner | FI-01 §6 |
| Área atendida | Município de João Pessoa (polígono IBGE) | FI-01 §5 |
| Catálogo | Recorte reduzido das espécies mais comuns de JP, importado do Reflora/JBRJ no setup | FI-01 §10.3–10.4, ADR-0006 |
| LGPD | Usuários adolescentes: tratamento orientado pelo melhor interesse (LGPD art. 14); minimização; sem nome real visível; dado exato só para o titular | esta especificação, ADR-0004 |
| Acessibilidade | WCAG 2.2 AA | enunciado |
| Prazo | Disciplina de 60 h; MVP fechável no semestre | FI-01 §10.3 |
| IA no MVP | O worker devolve espécie simulada; o modelo real é decidido na Semana 4 | FI-01 §11.4, §12 |

## 4. Fora de escopo (limites para o PAUL)

Rede social e chat · identificação de fauna · outros biomas/cidades · lançamento de notas escolares (FI-01 §5). Também fora: moderação de fotos por humanos, aplicativo nativo para tablet específico, edição do catálogo pelo usuário (ADR-0006).

## 5. Índice dos artefatos

- [c4-contexto.md](c4-contexto.md) · [c4-conteineres.md](c4-conteineres.md)
- ADRs: [0001](adr/0001-processar-identificacao-em-fila-assincrona.md) · [0002](adr/0002-publicar-eventos-por-outbox-transacional.md) · [0003](adr/0003-tornar-envio-idempotente-com-client-uuid.md) · [0004](adr/0004-expor-localizacao-publica-apenas-por-celula.md) · [0005](adr/0005-entregar-resultado-por-consulta-ao-registro.md) · [0006](adr/0006-manter-catalogo-fechado-importado-do-reflora.md) · [0007](adr/0007-aplicar-pontos-e-conquistas-com-operacoes-atomicas.md)
- [requisitos.md](requisitos.md)
- [contratos/openapi.yaml](contratos/openapi.yaml) · [contratos/asyncapi.yaml](contratos/asyncapi.yaml) · [contratos/modelo-dados.md](contratos/modelo-dados.md)
- [qualidade.md](qualidade.md) · [glossario.md](glossario.md)
- Telas: [../telas/inventario.md](../telas/inventario.md)

## 6. O que esta especificação decidiu além do FI-01 (para revisão)

O FI-01 deixou em branco as seções 7 (envelope), 7.1, 7.2 e 8 (dados e privacidade). Esta especificação **preencheu** esses pontos; eles precisam ser conferidos pelo grupo antes da consolidação:

| Ponto | Decisão tomada aqui | Onde |
|---|---|---|
| Componente concorrente | Fila de identificação + reenvio offline idempotente + incremento atômico de pontos | ADR-0001, 0003, 0007; QA-03 |
| Desempenho medido | `POST /registros` e tempo chegada→resultado, carga de uma turma (40 alunos) gerada com k6 | QA-04 |
| Dado mais sensível | Coordenada exata + carimbo de tempo de um adolescente (revela rotina e localização) | ADR-0004 |
| Retorno assíncrono ao app (lacuna do FI-01 §6.2) | Consulta ao registro (*polling* com recuo) | ADR-0005 |
| Papéis do painel | Professor/pesquisador liberados por lista de e-mails configurada no deploy | REQ-03 |
| Armazenamento de fotos | MinIO/S3, URL assinada de 15 min | REQ-29 |

## 7. Questões em aberto

| O que não está decidido | Por quê | Quando |
|---|---|---|
| Framework do modelo de IA (TensorFlow × PyTorch) e hardware | Depende de avaliação de bibliotecas (FI-01 §12) | Semana 4 |
| Formato e limite do cache offline no aparelho | Tamanho médio das fotos ainda não medido (FI-01 §12) | Semana 5 |
| Consentimento de responsável para menores | Precisa de orientação da escola parceira; hoje há só aceite de termos (REQ-05) | Antes de qualquer piloto com alunos reais |
| Metas numéricas de desempenho além da do FI-01 | Baseline não medido | Após a primeira medição com k6 |
| Tamanho da célula pública (≈ 550 m) | Equilíbrio entre utilidade para o gestor e privacidade não validado | Com o pesquisador, antes da feature 5 |

## 8. Referências

Brown, S. *C4 model* (c4model.com) · Starke, G.; Hruschka, P. *arc42* (arc42.org) · Nygard, M. *Documenting Architecture Decisions*, 2011 · MADR (adr.github.io/madr) · Mavin, A. et al. *EARS*, IEEE RE 2009 · Bass, L.; Clements, P.; Kazman, R. *Software Architecture in Practice*, 4ª ed., 2021 · OpenAPI 3.1 · AsyncAPI 3.0 · W3C WCAG 2.2 · Lei 13.709/2018 (LGPD).
