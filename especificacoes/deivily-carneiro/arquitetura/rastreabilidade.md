# Rastreabilidade — tela ↔ contrato ↔ requisito

> Gerada a partir das fichas (`../telas/*.md`), de `requisitos.md` e de `contratos/api-v1.openapi.yaml`. Se uma ficha mudar, regenere esta tabela; a verificação de consistência (ids inexistentes, operações sem tela, estados ausentes) roda no mesmo script.

## 1. Por tela

| Tela | Requisitos | Contratos (operationId · rota) |
|---|---|---|
| [A01 · Explorar](../telas/A01-explorar.md) | REQ-13, REQ-24, REQ-46, REQ-50, REQ-51 | `listarAreasPublicas` · GET /areas-publicas<br>`obterMe` · GET /me |
| [A02 · Câmera](../telas/A02-camera.md) | REQ-10, REQ-11, REQ-15 | `criarRegistro` · POST /registros |
| [A03 · Confirmar local](../telas/A03-confirmar-local.md) | REQ-12, REQ-18, REQ-19, REQ-24 | `criarRegistro` · POST /registros |
| [A04 · Envios](../telas/A04-envios.md) | REQ-03, REQ-12, REQ-13, REQ-14, REQ-15, REQ-16, REQ-17, REQ-18, REQ-19, REQ-20, REQ-21, REQ-22 | `criarRegistro` · POST /registros<br>`listarRegistros` · GET /registros<br>`obterFotoRegistro` · GET /registros/{id}/foto |
| [A05 · Resultado do registro](../telas/A05-resultado.md) | REQ-23, REQ-32, REQ-34, REQ-35, REQ-36, REQ-40, REQ-41, REQ-42, REQ-43, REQ-44, REQ-53, REQ-55 | `obterFotoRegistro` · GET /registros/{id}/foto<br>`obterRegistro` · GET /registros/{id} |
| [A06 · Meu herbário](../telas/A06-herbario.md) | REQ-09, REQ-23, REQ-41 | `listarDescobertas` · GET /descobertas<br>`obterFotoRegistro` · GET /registros/{id}/foto |
| [A07 · Perfil da espécie](../telas/A07-especie.md) | REQ-52, REQ-53, REQ-85, REQ-86 | `obterEspecie` · GET /especies/{id} |
| [A08 · Meu progresso](../telas/A08-progresso.md) | REQ-42, REQ-43, REQ-44, REQ-45, REQ-46 | `obterProgresso` · GET /progresso |
| [A09 · Turma e desafios](../telas/A09-turma-desafios.md) | REQ-45, REQ-51, REQ-54, REQ-55 | `entrarTurma` · POST /matriculas<br>`listarDesafios` · GET /desafios<br>`listarTurmas` · GET /turmas<br>`obterDesafio` · GET /desafios/{id} |
| [A10 · Cadastro e autorização](../telas/A10-cadastro.md) | REQ-02, REQ-03, REQ-04, REQ-06, REQ-07 | `criarContaAdolescente` · POST /contas/adolescente<br>`obterMe` · GET /me<br>`reenviarConsentimento` · POST /contas/adolescente/consentimento/reenvio |
| [X01 · Entrar](../telas/X01-entrar.md) | REQ-01, REQ-04, REQ-07a | `criarContaProfessor` · POST /contas/professor<br>`criarSessao` · POST /auth/sessao<br>`obterMe` · GET /me |
| [X02 · Decisão do responsável](../telas/X02-decisao-responsavel.md) | REQ-05, REQ-07, REQ-08 | `decidirConsentimento` · POST /consentimentos/{token}/decisao<br>`obterConsentimento` · GET /consentimentos/{token} |
| [P01 · Minhas turmas](../telas/P01-turmas.md) | REQ-09, REQ-60, REQ-63 | `atualizarTurma` · PATCH /turmas/{id}<br>`criarTurma` · POST /turmas<br>`listarDesafios` · GET /desafios<br>`listarTurmas` · GET /turmas |
| [P02 · Progresso da turma](../telas/P02-progresso-turma.md) | REQ-09, REQ-45, REQ-61 | `listarDesafios` · GET /desafios<br>`obterProgressoTurma` · GET /turmas/{id}/alunos |
| [P03 · Desafio](../telas/P03-desafio.md) | REQ-51, REQ-55, REQ-62 | `atualizarDesafio` · PATCH /desafios/{id}<br>`buscarEspecies` · GET /especies<br>`criarDesafio` · POST /turmas/{id}/desafios<br>`listarAreasPublicas` · GET /areas-publicas<br>`obterDesafio` · GET /desafios/{id} |
| [R01 · Mapa de ocorrências](../telas/R01-mapa-ocorrencias.md) | REQ-70, REQ-71, REQ-72 | `buscarEspecies` · GET /especies<br>`listarOcorrenciasCelulas` · GET /ocorrencias/celulas |
| [R02 · Relatório por espécie](../telas/R02-relatorio-especies.md) | REQ-70, REQ-71, REQ-72, REQ-73 | `buscarEspecies` · GET /especies<br>`obterRelatorioEspecies` · GET /ocorrencias/relatorio |

## 2. Por operação da API

| operationId | Rota | Telas que usam |
|---|---|---|
| `criarSessao` | POST /auth/sessao | X01 |
| `obterMe` | GET /me | A01, A10, X01 |
| `criarContaAdolescente` | POST /contas/adolescente | A10 |
| `criarContaProfessor` | POST /contas/professor | X01 |
| `reenviarConsentimento` | POST /contas/adolescente/consentimento/reenvio | A10 |
| `obterConsentimento` | GET /consentimentos/{token} | X02 |
| `decidirConsentimento` | POST /consentimentos/{token}/decisao | X02 |
| `criarRegistro` | POST /registros | A02, A03, A04 |
| `listarRegistros` | GET /registros | A04 |
| `obterRegistro` | GET /registros/{id} | A05 |
| `obterFotoRegistro` | GET /registros/{id}/foto | A04, A05, A06 |
| `listarDescobertas` | GET /descobertas | A06 |
| `buscarEspecies` | GET /especies | P03, R01, R02 |
| `obterEspecie` | GET /especies/{id} | A07 |
| `obterProgresso` | GET /progresso | A08 |
| `listarAreasPublicas` | GET /areas-publicas | A01, P03 |
| `entrarTurma` | POST /matriculas | A09 |
| `listarDesafios` | GET /desafios | A09, P01, P02 |
| `obterDesafio` | GET /desafios/{id} | A09, P03 |
| `atualizarDesafio` | PATCH /desafios/{id} | P03 |
| `listarTurmas` | GET /turmas | A09, P01 |
| `criarTurma` | POST /turmas | P01 |
| `atualizarTurma` | PATCH /turmas/{id} | P01 |
| `obterProgressoTurma` | GET /turmas/{id}/alunos | P02 |
| `criarDesafio` | POST /turmas/{id}/desafios | P03 |
| `listarOcorrenciasCelulas` | GET /ocorrencias/celulas | R01 |
| `obterRelatorioEspecies` | GET /ocorrencias/relatorio | R02 |

Toda operação do contrato é usada por ao menos uma tela; nenhuma tela chama operação inexistente.

## 3. Requisitos sem tela (transversais ou de bastidor)

| Requisito | Onde é verificado |
|---|---|
| REQ-30, REQ-31, REQ-33 | Outbox, worker e consumidor de resultados — `eventos.asyncapi.yaml`; qualidade Q1 e Q3 |
| REQ-80, REQ-81 | Todas as rotas — teste de contrato (Q2) |
| REQ-82 | Métricas — `/actuator/prometheus`; Q4 |
| REQ-90 | Todas as telas — `../telas/diretrizes.md` §6 |

## 4. Requisitos críticos [C] × cenário de qualidade

| Requisito | Cenário |
|---|---|
| REQ-03 | Q5 |
| REQ-11 | Q5 |
| REQ-16 | Q3, Q5 |
| REQ-18 | Q5 |
| REQ-22 | Q1, Q5 |
| REQ-33 | Q3, Q5 |
| REQ-40 | Q3, Q5 |
| REQ-41 | Q3, Q5 |
| REQ-70 | Q5 |
| REQ-71 | Q5 |
