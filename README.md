# Flora Explorer JP

Exploração urbana com propósito: fotografar a flora de João Pessoa, identificar a espécie e
transformar o resultado em catálogo coletivo e mapa de incidência.

> **Status:** a aplicação ainda não começou. Os módulos `catalogo` e `mapa` já têm os dados de referência do
> Trabalho 2 (coleta, enriquecimento com modelo local e carga). Este README também recebe os artefatos que
> alimentam o `/paul:init` de cada módulo.
>
> **Disciplina:** DINF00071 — Desenvolvimento Dirigido por Especificação com Agentes · CI/UFPB · 2026.2

---

## O problema

A cidade tem uma flora que quem mora nela não enxerga: a pessoa passa todo dia pela mesma árvore e
não sabe o nome dela, nem se é nativa, nem se é uma espécie invasora tomando o lugar de outra. Do
outro lado, quem gere o verde urbano não tem levantamento atualizado — o inventário, quando existe,
é caro, pontual e envelhece rápido.

Há gente com celular na rua todo dia passando por essa informação. Ninguém está coletando.

## O que o sistema faz

O explorador fotografa uma planta, o sistema identifica a espécie com apoio de um modelo de visão,
o registro entra num catálogo pessoal e coletivo, e o conjunto vira um mapa de incidência que
distingue nativas de exóticas e invasoras. A gamificação existe para sustentar a coleta ao longo do
tempo — sem ela, a base morre na terceira semana.

## Quem usa

| Papel | O que precisa |
|---|---|
| Explorador (morador, estudante) | Descobrir o que tem na rua dele e ter motivo para voltar amanhã |
| Gestor ambiental / pesquisador | Ver onde há concentração de invasoras e como isso muda no tempo |
| Escola | Usar a coleta como atividade de campo |

## Fora de escopo (preliminar — o grupo fecha e justifica)

- Identificação de fauna: outro problema, outro modelo.
- Treinar um classificador botânico próprio: o sistema usa um identificador, não o produz.
- Laudo técnico ou valor legal da identificação: o resultado é indicativo e assumido como tal.
- Rede social completa: perfis, seguir, comentar.

## Módulos

Um repositório, quatro módulos independentes. Cada módulo tem persistência, API, componente
concorrente, desempenho medido e testes — os cinco, sozinho.

| # | Módulo | Responsável | O que faz |
|---|---|---|---|
| 1 | `captura` | *a definir* | Recebe foto geolocalizada, valida, comprime, enfileira e persiste o registro |
| 2 | `identificacao` | *a definir* | Consulta o identificador, aplica limiar de confiança e guarda o resultado com a evidência |
| 3 | `catalogo` | Lucas Gabriel | Catálogo pessoal e coletivo, missões, pontuação e progressão |
| 4 | `mapa` | Deivily Breno | Consultas geoespaciais, incidência por espécie e painel do gestor |

**Contrato principal:** o registro de observação — foto, coordenada, espécie sugerida e confiança.
Captura publica; identificação enriquece; catálogo e mapa leem.

**Confiança não é detalhe:** abaixo do limiar, o registro entra como *não identificado* e continua
valendo como ocorrência. Dizer a espécie errada com segurança é pior do que não dizer.

## Dados e privacidade

A foto é tirada na rua e **pode capturar o que não deveria**: fachada, janela, quintal de terceiro,
pessoa passando. A coordenada exata de um registro é, na prática, um endereço. Decisões preliminares:

- A camada pública mostra o registro agregado em célula, não o ponto exato.
- Coordenada precisa fica restrita a quem tem papel de gestão ou pesquisa.
- Fotos em armazenamento privado, com acesso assinado — nunca URL pública.
- Política de recorte ou borrão quando a foto captura pessoa ou residência: **em aberto**, a decidir
  antes de qualquer exposição pública de imagem.

**Dados:** gerados pelos usuários, com enriquecimento opcional de base botânica pública.

## Dados de referência (Trabalho 2)

Cada módulo coletou uma fonte pública, enriqueceu com um modelo local e entrega um seed para o próprio banco.
Detalhes, medições e limites no relatório de cada módulo.

| Módulo | Fonte | O que entrega | Relatório |
|---|---|---|---|
| `catalogo` | Flora e Funga do Brasil (REFLORA), espécies com ocorrência na PB | `especie_catalogo` (nome aceito, nome popular, família, bioma, origem) e a tabela proposta `especie_nome_popular` (nome popular → espécie) | [`modulos/catalogo/enriquecimento/RELATORIO.md`](modulos/catalogo/enriquecimento/RELATORIO.md) |
| `mapa` | GBIF, ocorrências georreferenciadas de plantas em João Pessoa | `ocorrencia_referencia` (4.573 ocorrências em células de 250 m) e `especie_equivalencia` (nomes que são a mesma espécie) | [`modulos/mapa/enriquecimento/RELATORIO.md`](modulos/mapa/enriquecimento/RELATORIO.md) |

## Estrutura do repositório

```
flora-explorer-jp/
├── README.md              # este arquivo — brief do projeto
├── CONTRATOS.md           # FI-02: módulos, contratos e duplos (ainda não criado)
├── pyproject.toml         # workspace uv (membros = os quatro módulos), ruff, deps de dev
├── uv.lock                # lock único do workspace (o CI exige que esteja atualizado)
├── .paul/                 # PROJECT, ROADMAP, STATE e planos por fase (PAUL)
├── .github/workflows/     # ci.yml: lint, formatação e testes por módulo (com PostGIS)
├── docker-compose.yml     # Postgres 17 + PostGIS 3.5 para desenvolvimento
├── .env.example           # variáveis de ambiente (copiar para .env)
├── infra/db/              # init de schemas/papéis, migrar.py, carregar_seeds.py
├── modulos/
│   ├── captura/        pyproject.toml  src/flora_captura/  db/migracoes/  tests/
│   ├── identificacao/  pyproject.toml  src/flora_identificacao/  db/migracoes/  tests/
│   ├── catalogo/       pyproject.toml  src/flora_catalogo/  db/migracoes/  tests/  FONTE.md  coleta/  enriquecimento/
│   └── mapa/           pyproject.toml  src/flora_mapa/  db/migracoes/  tests/  FONTE.md  coleta/  enriquecimento/
└── .gitignore             # .claude/ fora do versionamento
```

Cada módulo é um pacote Python próprio (`flora-<módulo>`) com app FastAPI. Nenhum módulo importa
código de outro: a comunicação entre eles passa pelos contratos.

Em `catalogo` e `mapa`: `coleta/` tem o coletor, o bruto datado, o corpus, os descartes e as regras de
normalização. `enriquecimento/` tem o enriquecedor com modelo local, as especificações, o gabarito, as
execuções medidas, o `dados.jsonl`, o `ESQUEMA.md`, o script de carga com os seeds e o relatório.

## Como rodar

Requer [uv](https://docs.astral.sh/uv/) e Python 3.12.

```bash
uv sync --all-packages                                    # instala o workspace e os quatro módulos
uv run --package flora-mapa pytest modulos/mapa/tests     # testes de um módulo
uv run pytest                                             # testes de todos os módulos
uv run ruff check . && uv run ruff format --check .       # lint e formatação
uv run --package flora-mapa fastapi dev modulos/mapa/src/flora_mapa/app.py   # sobe a API (GET /saude)
```

Troque `mapa` por `captura`, `identificacao` ou `catalogo`. O CI (`.github/workflows/ci.yml`) roda
os mesmos passos para os quatro módulos, e o job `ci-ok` só fica verde se todos passarem.

### Banco de dados local

Postgres 17 + PostGIS 3.5 no Docker Compose, com um schema e um papel de login por módulo
(`captura_app`, `identificacao_app`, `catalogo_app`, `mapa_app`); cada papel só enxerga o
próprio schema.

```bash
cp .env.example .env                              # senhas de desenvolvimento; .env não vai para o git
docker compose up -d db --wait                    # se a porta 5432 estiver ocupada, troque DB_PORTA no .env
uv run python infra/db/migrar.py                  # aplica modulos/<m>/db/migracoes/*.sql (idempotente)
uv run python infra/db/carregar_seeds.py          # seeds do Trabalho 2 em catalogo e mapa (idempotente)
uv run pytest                                     # inclui os testes de restrição do schema
```

Os testes de schema falham (não pulam) sem `DATABASE_URL`. O CI sobe o mesmo PostGIS como serviço.

## Artefatos de entrada do `/paul:init`

O init de cada módulo só roda depois que isto estiver no repositório:

- [ ] **FI-01 de cada integrante**, com as seções 7 e 8 escritas no nível do módulo
- [ ] **CONTRATOS.md** do grupo: os quatro módulos, os contratos entre pares que se tocam e o duplo de cada contrato
- [ ] **Teste de independência** respondido por cada integrante
- [ ] **Telas do sistema** (Trabalho 1): no mínimo dez, como mock, descrição detalhada ou desenho
- [ ] **Artefatos de arquitetura** (Trabalho 1): padrão de especificação escolhido, justificativa e os artefatos produzidos

## Como o trabalho é conduzido

Cada módulo roda o ciclo **Plan → Audit → Apply → Unify**: o plano declara critérios de aceitação
verificáveis, a auditoria revisa antes de qualquer código, a execução segue o plano aprovado e o
fechamento compara planejado com entregue.

A **Fase 1 (Fundação)** é a mesma para todos os projetos da turma: scaffold com CI que falha quando
deve, banco com as restrições de dados no schema, e deploy que só publica com o CI verde. A
diferença entre os projetos começa na Fase 2.

## Licença

MIT.
