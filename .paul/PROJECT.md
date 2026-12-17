---
description: "Moradores de João Pessoa descobrem e registram a flora da rua com o celular; os registros viram catálogo coletivo e mapa de incidência (nativas × exóticas/invasoras) útil para gestores ambientais."
type: Project
about: "Flora Explorer JP"
---

# Flora Explorer JP

## What This Is

Aplicação de exploração urbana em quatro módulos independentes (`captura`, `identificacao`, `catalogo`, `mapa`): o usuário fotografa uma planta, um modelo de visão identifica a espécie com limiar de confiança, e o registro alimenta um catálogo gamificado e um mapa de incidência agregado por célula de 250 m.

## Core Value

Moradores de João Pessoa descobrem e registram a flora da rua com o celular; os registros viram catálogo coletivo e mapa de incidência (nativas × exóticas/invasoras) útil para gestores ambientais.

## Current State

| Attribute | Value |
|-----------|-------|
| Type | Application |
| Version | 0.0.0 |
| Status | Fases 1 e 2 completas: captura (C1–C3, compressão sem EXIF, E3) e identificação (fila C4, Pl@ntNet sob semáforo e orçamento, E1) rodando ponta a ponta no Compose, com job e2e no CI; Fase 3 (catálogo, mapa, PWA) a seguir |
| Last Updated | 2026-12-10 |

## Requirements

### Core Features

- **Captura** — explorador envia foto geolocalizada; sistema valida, comprime, enfileira, persiste o registro de observação
- **Identificação** — consulta identificador configurável (Pl@ntNet, iNaturalist, outros), aplica limiar de confiança; abaixo dele o registro fica *não identificado* e continua valendo como ocorrência; evidência guardada
- **Catálogo** — catálogo pessoal e coletivo de espécies, missões, pontuação e progressão
- **Mapa** — incidência por espécie em células de 250 m, distinguindo nativa / exótica / invasora; painel do gestor com coordenada precisa só para papel gestão/pesquisa

**Fatia mínima (prova do conceito):** foto geolocalizada → identificação com limiar → espécie no catálogo pessoal → ponto agregado na célula do mapa público. Ponta a ponta, sem gamificação.

### Validated (Shipped)
None yet.

### Active (In Progress)
None yet.

### Planned (Next)
- Fase 1 (Fundação, comum à turma): scaffold com CI que falha quando deve, banco com restrições no schema, deploy só com CI verde
- Fatia mínima ponta a ponta
- Gamificação (missões, pontuação, progressão)
- Painel do gestor

### Out of Scope
- Identificação de fauna — outro problema, outro modelo
- Treinar classificador botânico próprio — o sistema usa um identificador, não o produz
- Laudo técnico ou valor legal da identificação — resultado é indicativo
- Rede social completa (perfis, seguir, comentar)

## Target Users

**Primary:** Explorador (morador, estudante) — descobrir o que tem na rua e ter motivo para voltar amanhã.

**Secondary:**
- Gestor ambiental / pesquisador — ver concentração de invasoras e como muda no tempo
- Escola — usar a coleta como atividade de campo

## Context

**Business Context:** Disciplina DINF00071 — Desenvolvimento Dirigido por Especificação com Agentes · CI/UFPB · 2026.2. Um repositório, quatro módulos com responsáveis distintos (`catalogo`: Lucas Gabriel; `mapa`: Deivily Breno; `captura`, `identificacao`: a definir).

**Technical Context:**
- Contrato principal: registro de observação (foto, coordenada, espécie sugerida, confiança). Captura publica; identificação enriquece; catálogo e mapa leem.
- Dados de referência do Trabalho 2 já prontos:
  - `modulos/catalogo/enriquecimento/` — seed `especie_catalogo` (872 espécies da PB, REFLORA) e proposta `especie_nome_popular` (2.413 nomes, 292 ambíguos)
  - `modulos/mapa/enriquecimento/` — seeds `ocorrencia_referencia` (4.573 ocorrências GBIF em células de 250 m, SRID 31985) e `especie_equivalencia`
- Artefatos ainda ausentes do repo: `CONTRATOS.md`, FI-01 de cada integrante, teste de independência, telas e artefatos de arquitetura do Trabalho 1 (`especificacoes/…`, ADR-0003, ADR-0006, REQ-70..73 citados mas não versionados)

### Data Model (inicial)

| Entidade | Módulo dono | Núcleo |
|---|---|---|
| `usuario` | transversal | papel (`explorador` / `gestor` / `pesquisador` / `escola`) |
| `registro` | captura | foto (chave em storage privado), coordenada precisa, `celula_publica`, data, autor, status |
| `identificacao` | identificacao | `registro_id`, provedor, espécie sugerida, confiança, evidência (resposta bruta), `identificado` / `nao_identificado` |
| `especie_catalogo` | catalogo | `fonte_reflora_id`, nome científico, nome popular, família, bioma, origem (seed pronto) |
| `especie_nome_popular` | catalogo | nome popular → espécie (proposta C4) |
| `missao` / `progresso` | catalogo | gamificação (fora da fatia mínima) |
| `ocorrencia_referencia` | mapa | ocorrências GBIF por célula (seed pronto) |
| `especie_equivalencia` | mapa | pares de binômios = mesma espécie (seed pronto) |

Relações: `registro` 1→N `identificacao` (reidentificação); identificação aceita → `especie_catalogo`; mapa agrega `registro` + `ocorrencia_referencia` por `celula_publica`.

## Constraints

### Technical Constraints
- Independência: cada módulo tem persistência, API, componente concorrente, desempenho medido e testes — sozinho
- Identificador atrás de adaptador configurável; chaves/cotas de Pl@ntNet e iNaturalist em `.env`, fora do git
- Restrições de dados no schema (CHECK, FK, UNIQUE), não só na aplicação
- Grade pública: células de 250 m em SIRGAS 2000 / UTM 25S (SRID 31985), formato `31985:<E div 250>:<N div 250>`
- Nenhuma decisão do modelo local (LLM) entra no banco sem revisão humana — confiança declarada não separa acerto de erro (medido no Trabalho 2)

### Business Constraints
- Prazo final: **2026-12-17**
- Processo: ciclo Plan → Audit → Apply → Unify; Fase 1 (Fundação) idêntica para a turma
- Responsáveis de `captura` e `identificacao` ainda a definir

### Compliance Constraints
- Camada pública mostra registro agregado em célula, nunca o ponto exato; coordenada precisa só para gestão/pesquisa
- Fotos em armazenamento privado com acesso assinado — nunca URL pública
- Política de recorte/borrão de pessoa ou residência na foto: **em aberto**, bloqueia qualquer exposição pública de imagem
- Licenças: GBIF só CC0 / CC-BY 4.0 (CC-BY-NC excluída); REFLORA CC-BY 4.0 com atribuição
- Não guardar `recordedBy` / `identifiedBy` do GBIF (dado pessoal)

## Key Decisions

| Decision | Rationale | Date | Status |
|----------|-----------|------|--------|
| PAUL único na raiz do repo (não por módulo) | Escolha do usuário no init | 2026-12-02 | Active |
| Backend FastAPI | Aproveita código Python existente (coletores, carga) | 2026-12-02 | Active |
| Frontend PWA React | Captura de foto geolocalizada no celular sem app nativo | 2026-12-02 | Active |
| Docker Compose para execução/deploy | Escolha do usuário | 2026-12-02 | Active |
| PostgreSQL + PostGIS | Seeds já em SQL Postgres; consultas geoespaciais em SRID 31985 | 2026-12-02 | Active |
| Identificador configurável (Pl@ntNet, iNaturalist, outros) | Evita acoplamento a um provedor; permite comparar | 2026-12-02 | Active |
| Fatia mínima sem gamificação | Provar o fluxo ponta a ponta antes | 2026-12-02 | Active |
| Abaixo do limiar = *não identificado*, conta como ocorrência | Espécie errada com segurança é pior que nenhuma | 2026-12-02 | Active |

## Success Metrics

| Metric | Target | Current | Status |
|--------|--------|---------|--------|
| Fatia mínima | Funciona ponta a ponta no Docker Compose | `infra/e2e/fluxo.py` e Playwright no job e2e do CI; celular real testado, segundo o usuário (17/12) | Achieved |
| CI | Falha quando deve (teste de falha proposital comprova) | Vermelho proposital em vários planos; o último em aa333fe (03-04) | Achieved |
| Restrições de dados | Declaradas no schema (CHECK/FK/UNIQUE) | `modulos/*/db/migracoes/` | Achieved |
| Limiar de confiança | Nenhum registro abaixo dele exibido como espécie identificada | CHECK em `identificacao.identificacao`; limiar 0,75 | Achieved |
| Privacidade do ponto | Nenhuma rota pública devolve coordenada precisa | O mapa só recebe a célula (E1 não tem ponto) e aplica k ≥ 3 | Achieved |
| Desempenho | Latência medida e documentada por módulo | `modulos/*/MEDICAO.md` (17/12); alvos atendidos | Achieved |

## Tech Stack / Tools

| Layer | Technology | Notes |
|-------|------------|-------|
| Backend | FastAPI (Python) | APIs dos quatro módulos |
| Frontend | PWA React | Captura com câmera + geolocalização |
| Banco | PostgreSQL + PostGIS | SRID 31985; seeds do Trabalho 2 |
| Infra | Docker Compose | Execução local e deploy |
| Identificação | Pl@ntNet, iNaturalist, outros | Adaptador configurável |
| Enriquecimento offline | Ollama (`qwen3:1.7b`, `gemma4:e2b`) | Só Trabalho 2; decisões vão para revisão |
| Scripts de dados | Python 3.10+ stdlib | Coletores e `carregar.py` |

## Specialized Flows

See: .paul/SPECIAL-FLOWS.md

Quick Reference:
- /impeccable → UI da PWA React (required)
- /code-review → Revisão antes do UNIFY (required)
- /security-review → Privacidade, rotas públicas, storage de fotos (required)
- dataviz → Mapa de incidência e painel (optional)

## Links

| Resource | URL |
|----------|-----|
| Repository | github.com/ddea-ufpb (repo flora-explorer-jp) |
| Fonte catálogo | https://ipt.jbrj.gov.br/jbrj/resource?r=lista_especies_flora_brasil |
| Fonte mapa | https://api.gbif.org/v1/occurrence/search |

---
*Created: 2026-12-02*
