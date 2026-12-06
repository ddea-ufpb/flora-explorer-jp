# ADR-0008 · Construir o painel do professor e do pesquisador como aplicação web separada (React + Vite), sobre a mesma API

- **Status:** aceita (2026-10-27)
- **Origem:** FI-01 §3.1 (professor em PC/tablet; pesquisador em desktop) e §6 (interface: React Native)

## Contexto

O FI-01 declara React Native como interface, mas dois dos três papéis usam desktop/tablet e telas de natureza diferente: tabelas, mapas de grade, exportação CSV. O adolescente usa câmera, GPS e fila offline — recursos nativos.

## Opções consideradas

1. Um só projeto Expo/React Native com alvo web (react-native-web) para tudo.
2. **App mobile em React Native (Expo) + painel web em React + Vite (TypeScript), compartilhando um pacote de tipos gerado do OpenAPI** (escolhida).
3. Painel renderizado pelo Spring Boot (Thymeleaf).

## Decisão

Dois clientes, mesmo contrato (`api-v1.openapi.yaml`). Tipos TypeScript gerados do OpenAPI num pacote compartilhado do monorepo, para que app e painel quebrem na compilação quando o contrato mudar.

## Consequências

- **+** Cada cliente usa as bibliotecas certas para sua superfície (câmera/GPS nativos; tabelas e mapas web).
- **+** O painel não entra no MVP (features 4–5): pode começar depois sem afetar o app.
- **+** Mesma linguagem (TypeScript) e mesmo paradigma (React) — domínio alto declarado.
- **−** Dois *builds* e dois conjuntos de testes de interface.
- **−** Diverge da letra do FI-01 ("React Native" como interface única) — registrado para a auditoria do PROJECT.md.
