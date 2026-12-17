---
description: "Flora Explorer JP — milestone and phase structure"
type: Roadmap
about: "Flora Explorer JP"
---

# Roadmap: Flora Explorer JP

## Overview

Aplicação de exploração urbana em quatro módulos independentes (`captura`, `identificacao`, `catalogo`, `mapa`): o usuário fotografa uma planta, um modelo de visão identifica a espécie com limiar de confiança, e o registro alimenta um catálogo gamificado e um mapa de incidência agregado por célula de 250 m. Caminho: fundação comum → fatia mínima (captura → identificação → catálogo/mapa/PWA) → gamificação e painel → medição e entrega. Prazo final: 2026-12-17.

## Current Milestone
**v0.1 Initial Release** (v0.1.0)
Status: In progress
Phases: 4 of 5 complete

## Phases

| Phase | Name | Plans | Status | Completed |
|-------|------|-------|--------|-----------|
| 1 | Fundação | 3 | Complete | 2026-12-03 |
| 2 | Captura + Identificação | 4 | Complete | 2026-12-10 |
| 3 | Catálogo + Mapa + PWA (fatia mínima) | 4 | Complete | 2026-12-17 |
| 4 | Gamificação + Painel do gestor | TBD | Adiada (fora da entrega de 17/12) | - |
| 5 | Medição e fechamento | 1 | Complete | 2026-12-17 |

## Phase Details

### Phase 1: Fundação

**Goal:** Base comum à turma: scaffold dos quatro módulos com CI que falha quando deve, banco com restrições de dados no schema e seeds do Trabalho 2 carregados, deploy que só publica com CI verde.
**Depends on:** Nothing (first phase)
**Research:** Unlikely (padrões conhecidos: FastAPI, GitHub Actions, PostGIS)
**Janela:** 02–05/12

**Scope:**
- Scaffold FastAPI por módulo, workspace uv, lint + testes
- CI GitHub Actions com prova de falha
- Postgres + PostGIS no Docker Compose, schema por módulo com CHECK/FK/UNIQUE, carga dos seeds
- Deploy condicionado ao CI verde

**Plans:**
- [x] 01-01: Scaffold dos 4 módulos + CI que falha quando deve
- [x] 01-02: Postgres/PostGIS no Compose, schemas com restrições, carga dos seeds
- [x] 01-03: Deploy condicionado ao CI verde (imagens no GHCR + proteção de main)

### Phase 2: Captura + Identificação

**Goal:** Foto geolocalizada recebida, validada, comprimida, enfileirada e persistida em storage privado; identificação via adaptador configurável (Pl@ntNet, iNaturalist) com limiar de confiança e evidência guardada.
**Depends on:** Phase 1 (schema, CI)
**Research:** Likely (APIs Pl@ntNet/iNaturalist, cotas, formato de resposta)
**Entrada:** respostas do `QUESTIONARIO.md` (seções 1–4)
**Janela:** 06–09/12

**Plans:**
- [x] 02-01: Captura — sessão anônima (C1), envio validado e idempotente (C2), S3 privado (SeaweedFS), fila de compressão
- [x] 02-02: Captura — workers de compressão (sem EXIF), C3, chamada C4, consumo de E1, DELETE + E3
- [x] 02-03: Identificação — fila de tarefas (C4), adaptador Pl@ntNet + `plantnet-falso`, workers com semáforo e orçamento, resolução (C5/C6), E1 por outbox
- [x] 02-04: Integração no Compose (apps, workers, plantnet-falso, C5/C6 reais) e fluxo ponta a ponta captura → identificação (job e2e)

### Phase 3: Catálogo + Mapa + PWA (fatia mínima)

**Goal:** Fluxo ponta a ponta: espécie identificada entra no catálogo pessoal/coletivo; mapa público agrega por célula de 250 m (nativa/exótica); PWA React cobre captura → resultado → catálogo → mapa.
**Depends on:** Phase 2 (registro e identificação)
**Research:** Unlikely
**Entrada:** respostas do `QUESTIONARIO-FASE3.md` (PR #19)
**Janela:** 10–13/12 (vencida sem início; planejada em 15/12)

**Plans:**
- [x] 03-01: Catálogo — consumo de E1/E3 por workers, catálogo pessoal e coletivo, detalhe da espécie, C8
- [x] 03-02: Mapa — consumo de E1/E3, células com k ≥ 3 e atraso, camada GBIF, C8; carga sintética da demo e baseline Locust dos dois módulos
- [x] 03-03: PWA parte 1 — esqueleto, nginx (proxy e fotos na mesma origem), aviso, câmera, confirmação, fila offline, resultado; Playwright + axe-core dessas telas no e2e (teste no celular informado pelo usuário em 17/12)
- [x] 03-04: PWA parte 2 — meu catálogo, detalhe e mapa, com os mesmos testes

### Phase 4: Gamificação + Painel do gestor

**Goal:** Missões, pontuação, progressão; painel do gestor com coordenada precisa restrita por papel.
**Depends on:** Phase 3
**Research:** Unlikely
**Janela:** 14–15/12

### Phase 5: Medição e fechamento

**Goal:** Componente concorrente e latência medidos por módulo, revisão de segurança/privacidade, entrega.
**Depends on:** Phase 3 (a Fase 4 ficou fora da entrega)
**Research:** Unlikely
**Janela:** 16–17/12

**Plans:**
- [x] 05-01: Medição oficial dos quatro módulos em stack isolado, relatórios e roteiro de aceitação no celular

---
*Roadmap created: 2026-12-02*
*Last updated: 2026-12-15 (Phase 3 planejada em 4 planos)*
