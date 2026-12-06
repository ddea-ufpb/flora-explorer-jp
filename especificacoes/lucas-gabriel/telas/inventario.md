# Inventário e navegação

## Superfícies

| Superfície | Tecnologia | Atores |
|---|---|---|
| **App mobile** | React Native (Expo) | Adolescente |
| **Painel web** | React Native Web | Professor, Pesquisador |

## Quadro de telas (15)

| ID | Tela | Ator | Superfície | Feature (FI-01 §4.2) | MVP? |
|---|---|---|---|---|---|
| A01 | Entrar e aceitar termos | adolescente | app | infraestrutura | sim |
| A02 | Explorar (início e mapa) | adolescente | app | 1, 3 | sim |
| A03 | Câmera | adolescente | app | 1 | sim |
| A04 | Confirmar registro | adolescente | app | 1 | sim |
| A05 | Identificação e resultado | adolescente | app | 1, 3 | sim |
| A06 | Fila de envios | adolescente | app | 1 | sim |
| A07 | Catálogo | adolescente | app | 2 | sim |
| A08 | Perfil da espécie | adolescente | app | 2 | sim |
| A09 | Progresso e conquistas | adolescente | app | 3 | sim |
| A10 | Minha turma e desafios | adolescente | app | 4 | não |
| W01 | Entrar no painel | professor, pesquisador | painel | infraestrutura | não |
| P01 | Minhas turmas | professor | painel | 4 | não |
| P02 | Progresso da turma | professor | painel | 4 | não |
| P03 | Novo desafio | professor | painel | 4 | não |
| G01 | Mapa de ocorrências | pesquisador | painel | 5 | não |

**Cobertura:** os 3 atores e as 2 superfícies aparecem; as 5 features do FI-01 têm ao menos uma tela; telas de infraestrutura: A01, W01.

## Mapa de navegação

```mermaid
flowchart LR
  subgraph App["App mobile — adolescente"]
    A01[A01 Entrar] --> A02[A02 Explorar]
    A02 -->|câmera| A03[A03 Câmera]
    A03 --> A04[A04 Confirmar]
    A04 -->|com rede| A05[A05 Identificação]
    A04 -->|sem rede| A06[A06 Fila de envios]
    A06 -->|toca registro enviado| A05
    A05 -->|ver espécie| A08[A08 Perfil da espécie]
    A05 -->|nova foto| A03
    A05 -->|subiu de nível / conquista| A09[A09 Progresso]
    A02 --> A07[A07 Catálogo]
    A07 --> A08
    A02 --> A09
    A02 --> A10[A10 Turma e desafios]
    A10 -->|espécie-alvo| A08
    A02 -->|aviso de pendentes| A06
  end
  subgraph Painel["Painel web"]
    W01[W01 Entrar] -->|professor| P01[P01 Minhas turmas]
    P01 --> P02[P02 Progresso da turma]
    P02 --> P03[P03 Novo desafio]
    P01 --> P03
    P03 --> P02
    W01 -->|pesquisador| G01[G01 Mapa de ocorrências]
  end
```

## Fluxos principais

| Fluxo | Caminho | Requisitos centrais |
|---|---|---|
| F1 · Primeiro acesso | A01 → A02 | REQ-01, 02, 05 |
| F2 · Registrar planta com rede | A02 → A03 → A04 → A05 → A08 | REQ-06, 09, 16–18, 22 |
| F3 · Registrar sem rede e enviar depois | A03 → A04 → A06 → (rede volta) → A05 | REQ-06–08, 10 |
| F4 · Completar o catálogo | A02 → A07 → A08 | REQ-25, 26, 41 |
| F5 · Acompanhar progresso | A05/A02 → A09 | REQ-22–24 |
| F6 · Entrar na turma e cumprir desafio | A02 → A10 → A08 → A03… | REQ-33, 34, 39 |
| F7 · Professor lança desafio | W01 → P01 → P03 → P02 | REQ-32, 35, 30 |
| F8 · Pesquisador consulta invasoras | W01 → G01 | REQ-36, 37, 28 |

## Telas × contratos (resumo de rastreabilidade)

| Tela | Operações (OpenAPI `operationId`) |
|---|---|
| A01 | `criarSessao`, `aceitarTermos` |
| A02 | `obterProgresso`, `listarCelulasProximas`, `listarMeusRegistros`, `listarMeusDesafios` |
| A03 | — (câmera e GPS do aparelho; grava local) |
| A04 | `enviarRegistro` |
| A05 | `obterRegistro` |
| A06 | `enviarRegistro`, `listarMeusRegistros` |
| A07 | `obterMeuCatalogo` |
| A08 | `obterEspecie` |
| A09 | `obterProgresso`, `excluirConta`, `obterMe` |
| A10 | `listarMeusDesafios`, `entrarNaTurma` |
| W01 | `criarSessao` |
| P01 | `listarMinhasTurmas`, `criarTurma` |
| P02 | `obterProgressoTurma` |
| P03 | `buscarEspecies`, `criarDesafio` |
| G01 | `consultarOcorrencias`, `exportarOcorrencias`, `buscarEspecies` |
