# Inventário e navegação — Flora Explorer JP

> Camada 2. Ids estáveis: **A** = app do adolescente · **P** = painel do professor · **R** = painel do pesquisador · **X** = transversais (entrada e consentimento).
> Coluna **MVP**: S = features 1–3 do FI-01 (núcleo do jogo); N = features 4–5 (pós-MVP, especificadas porque este trabalho cobre o sistema inteiro).

## 1. Quadro de telas

| ID | Tela | Ator | Superfície | Fluxo principal | MVP | Ficha |
|---|---|---|---|---|---|---|
| A01 | Explorar | adolescente | app mobile | Exploração | S | [A01-explorar.md](A01-explorar.md) |
| A02 | Câmera | adolescente | app mobile | Captura | S | [A02-camera.md](A02-camera.md) |
| A03 | Confirmar local | adolescente | app mobile | Captura | S | [A03-confirmar-local.md](A03-confirmar-local.md) |
| A04 | Envios | adolescente | app mobile | Captura (offline) | S | [A04-envios.md](A04-envios.md) |
| A05 | Resultado do registro | adolescente | app mobile | Identificação e recompensa | S | [A05-resultado.md](A05-resultado.md) |
| A06 | Meu herbário | adolescente | app mobile | Catálogo pessoal | S | [A06-herbario.md](A06-herbario.md) |
| A07 | Perfil da espécie | adolescente | app mobile | Aprendizado | S | [A07-especie.md](A07-especie.md) |
| A08 | Meu progresso | adolescente | app mobile | Gamificação | S | [A08-progresso.md](A08-progresso.md) |
| A09 | Turma e desafios | adolescente | app mobile | Desafios escolares | N | [A09-turma-desafios.md](A09-turma-desafios.md) |
| A10 | Cadastro e autorização | adolescente | app mobile | Entrada / consentimento | S | [A10-cadastro.md](A10-cadastro.md) |
| P01 | Minhas turmas | professor | painel web | Gestão de turmas | N | [P01-turmas.md](P01-turmas.md) |
| P02 | Progresso da turma | professor | painel web | Acompanhamento | N | [P02-progresso-turma.md](P02-progresso-turma.md) |
| P03 | Desafio | professor | painel web | Criação de desafios | N | [P03-desafio.md](P03-desafio.md) |
| R01 | Mapa de ocorrências | pesquisador | painel web | Análise espacial | N | [R01-mapa-ocorrencias.md](R01-mapa-ocorrencias.md) |
| R02 | Relatório por espécie | pesquisador | painel web | Análise / exportação | N | [R02-relatorio-especies.md](R02-relatorio-especies.md) |
| X01 | Entrar | todos | app mobile e painel web | Entrada (infraestrutura) | S | [X01-entrar.md](X01-entrar.md) |
| X02 | Decisão do responsável | responsável | página web (mobile) | Consentimento | S | [X02-decisao-responsavel.md](X02-decisao-responsavel.md) |

**17 telas.** Sem contar X01 e X02, são **15 telas de fluxo de valor** (captura, identificação, catálogo, progresso, turmas e análise) — acima do piso de 10. X01 é a única tela de pura infraestrutura e foi mantida porque decide o roteamento por papel. X02 não é *boilerplate*: é o fluxo de consentimento exigido pelo público menor de idade (ADR-0007).

## 2. Cobertura

| Ator | Telas | Superfície |
|---|---|---|
| Adolescente | A01–A10, X01 | app mobile |
| Professor | X01, P01, P02, P03 | painel web |
| Pesquisador / gestor | X01, R01, R02 | painel web |
| Responsável | X02 | página web |

| Feature do FI-01 §4.2 | Telas |
|---|---|
| 1 · Captura geolocalizada e identificação | A02, A03, A04, A05 |
| 2 · Catálogo e perfis das plantas | A06, A07 |
| 3 · Gamificação (XP, níveis, conquistas) | A05, A08 |
| 4 · Painel pedagógico (turmas, desafios) | P01, P02, P03, A09 |
| 5 · Painel cartográfico nativas/invasoras | R01, R02 |
| (derivada da LGPD/ECA Digital) · Consentimento | A10, X02 |

## 3. Mapa de navegação

### 3.1 App do adolescente

```mermaid
flowchart LR
    X01["X01 Entrar"] -->|"usuário novo"| A10["A10 Cadastro"]
    X01 -->|"perfil existente"| A01["A01 Explorar"]
    A10 --> A01

    A01 -->|"Fotografar"| A02["A02 Câmera"]
    A02 -->|"Usar esta foto"| A03["A03 Confirmar local"]
    A03 -->|"Voltar"| A02
    A03 -->|"Confirmar e guardar"| A04["A04 Envios"]
    A04 -->|"item enviado"| A05["A05 Resultado"]
    A05 -->|"Ver espécie"| A07["A07 Espécie"]
    A05 -->|"Fotografar outra"| A02
    A05 -->|"Ver progresso"| A08["A08 Progresso"]

    A01 -->|"selo de pendentes"| A04
    A01 -->|"desafio"| A09["A09 Turma e desafios"]
    A09 -->|"espécie-alvo"| A07
    A09 -->|"ver área"| A01
    A04 -->|"consentimento pendente"| A10

    A06["A06 Herbário"] -->|"espécie"| A07
    A06 -->|"vazio: Fotografar"| A02
    A07 -->|"Fotografar"| A02
```

Barra de navegação inferior, presente em A01, A04, A06, A08 e A09: **Explorar (A01) · Envios (A04) · Herbário (A06) · Progresso (A08) · Turma (A09)**. A02, A03, A05, A07 e A10 são telas de tarefa, sem barra.

**Fluxo principal (captura → recompensa):** A01 → A02 → A03 → A04 → A05 → A07.
**Fluxo offline:** A02 → A03 → A04 (guardada) … rede volta … A04 (enviada) → A05.

### 3.2 Painel web

```mermaid
flowchart LR
    X01w["X01 Entrar"] -->|"professor"| P01["P01 Minhas turmas"]
    X01w -->|"pesquisador"| R01["R01 Mapa de ocorrências"]
    X01w -->|"visitante: 'Sou professor(a)'"| P01
    P01 -->|"abrir turma"| P02["P02 Progresso da turma"]
    P01 -->|"novo desafio"| P03["P03 Desafio"]
    P02 -->|"abrir desafio"| P03
    P03 -->|"salvar"| P02
    R01 -->|"ver relatório"| R02["R02 Relatório por espécie"]
    R02 -->|"ver no mapa"| R01
```

### 3.3 Responsável

```mermaid
flowchart LR
    email(["E-mail com link"]) --> X02["X02 Decisão do responsável"]
    X02 -->|"concede"| ok(["Envios do adolescente liberados — A04"])
    X02 -->|"nega / revoga"| bloq(["Envios bloqueados — A04, A10"])
```
