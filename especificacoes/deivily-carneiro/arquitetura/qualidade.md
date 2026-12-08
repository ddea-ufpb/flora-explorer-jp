# Cenários de qualidade (arc42 §10)

Formato de seis partes de Bass, Clements e Kazman (*Software Architecture in Practice*, 4ª ed.): **fonte · estímulo · ambiente · artefato · resposta · medida**. Um cenário por item do envelope da disciplina.

**Regra sobre números.** Onde ainda não há *baseline*, a medida traz `[meta após baseline]` e a hipótese de partida com sua origem — como pede o FI-01 §7.2. Medidas de correção (zero duplicatas, zero perdas) não dependem de *baseline* e já são metas.

## Q1 · Persistência — nenhum registro aceito se perde

| Parte | Conteúdo |
|---|---|
| Fonte | Falha de infraestrutura |
| Estímulo | Processo do worker e do RabbitMQ encerrados à força (`docker kill`) durante o processamento de uma rajada; a API reiniciada logo após responder 202 |
| Ambiente | Operação sob carga do cenário Q4 |
| Artefato | `registro`, `outbox_evento`, filas `registro.identificar` / `registro.identificado` |
| Resposta | Ao voltar, a outbox republica o que faltava, o broker reentrega o que não teve *ack*, e todo registro aceito chega a estado terminal |
| Medida | Em 20 execuções com falha injetada em instante aleatório: **0** registros que receberam 202 ausentes do banco; **0** registros em `pendente` 10 min após a recuperação (REQ-22, REQ-30, REQ-36) |

## Q2 · API com contrato — cliente e servidor não divergem

| Parte | Conteúdo |
|---|---|
| Fonte | Desenvolvedor ou agente alterando a API |
| Estímulo | Mudança num controlador que altera nome, tipo ou obrigatoriedade de um campo de resposta, ou um novo código de erro |
| Ambiente | CI (pull request) |
| Artefato | `api-v1.openapi.yaml` e implementação Spring Boot |
| Resposta | A CI valida cada resposta dos testes de integração contra o OpenAPI e regenera os tipos TypeScript; a divergência quebra o *build* antes do merge |
| Medida | **100%** das operações do OpenAPI com ao menos um teste de integração validado contra o schema (sucesso e cada erro listado); **0** respostas fora do schema na suíte; mudança incompatível só sob `/api/v2` (REQ-80, REQ-81) |

## Q3 · Concorrência — rajada da turma com reenvios não duplica nada

| Parte | Conteúdo |
|---|---|
| Fonte | Fila offline de uma turma inteira voltando à rede ao mesmo tempo |
| Estímulo | 40 usuários × 5 capturas; cada captura enviada **3 vezes em paralelo** com a mesma `Idempotency-Key`; 4 workers consumindo; 10% dos resultados entregues duas vezes (reentrega forçada); pares de capturas do mesmo usuário com a mesma espécie (disputa pela "primeira descoberta") |
| Ambiente | Operação normal, identificador `mock` com espécie controlada pelo teste |
| Artefato | `POST /registros`, consumidor de `registro.identificado`, `lancamento_xp`, `descoberta` |
| Resposta | Um registro por chave; um resultado efetivo por registro; uma descoberta por (usuário, espécie); XP creditado uma vez por origem |
| Medida | Em 50 execuções: **0** registros duplicados; **0** `lancamento_xp` duplicados; **0** violações do invariante `pontuacao_total = Σ lancamento_xp.pontos`; **0** descobertas duplicadas; todas as 600 requisições respondidas com 200/202 e o mesmo `id` por chave (REQ-16, REQ-33, REQ-40, REQ-41) |

**Propriedade de segurança (nunca pode acontecer):** um mesmo registro gerar dois créditos, ou dois registros para a mesma captura.
**Propriedade de vivacidade (tem que acabar acontecendo):** todo registro aceito chega a `identificado`, `nao_identificado` ou `falhou` (REQ-36).

## Q4 · Desempenho medido — do envio ao resultado

| Parte | Conteúdo |
|---|---|
| Fonte | Turma em saída de campo |
| Estímulo | 40 usuários virtuais enviando 1 captura (JPEG ~1,5 MB) a cada 30 s por 10 min (≈ 800 envios), gerados por **k6** com fotos de amostra e coordenadas dentro de áreas públicas de JP |
| Ambiente | Docker Compose em máquina única especificada no relatório (CPU, RAM); worker `mock` com atraso artificial configurável; 1, 2 e 4 workers |
| Artefato | API + outbox + RabbitMQ + worker + consumidor de resultados |
| Resposta | Envios aceitos sem erro; resultado disponível para consulta |
| Medida | Medir e registrar: **p50/p95/p99** de `POST /registros`; p50/p95/p99 de `registro_ponta_a_ponta_segundos` (`finalizado_em − recebido_em`); vazão (registros/min) e profundidade máxima da fila por nº de workers; taxa de erro. **Meta:** `[meta após baseline]`. Hipótese de partida: p95 ponta a ponta < 4 s com o worker `mock` — número do FI-01 §10.1 (usuário sob sol perde o interesse se "identificando" demorar). A meta só é fixada depois da primeira medição. |

Segunda operação medida (mesmo relatório): `GET /areas-publicas` com lon/lat aleatórios em JP, 50 req/s por 5 min — p95 registrado; índice GIST obrigatório.

## Q5 · Testes — a suíte pega a regra quebrada

| Parte | Conteúdo |
|---|---|
| Fonte | Desenvolvedor/agente na fase APPLY do PAUL |
| Estímulo | Injeção de falha: remover ou afrouxar, uma de cada vez, cada regra marcada **[C]** em `requisitos.md` (ex.: tirar a UNIQUE de `lancamento_xp`; desligar o trigger de limite municipal; mudar k de 3 para 1; não remover EXIF) |
| Ambiente | Execução local e CI |
| Artefato | Suíte em camadas: unitários (JUnit 5; pytest no worker; Jest + React Native Testing Library no app), integração (Testcontainers com PostgreSQL/PostGIS, RabbitMQ e MinIO), banco (pgTAP para restrições, trigger e papéis), contrato (Q2), carga (k6, Q4) |
| Resposta | Para cada regra violada, pelo menos um teste falha e aponta o requisito |
| Medida | **100%** das regras [C] (10 hoje: REQ-03, 11, 16, 18, 22, 33, 40, 41, 70, 71) com ≥ 1 teste que falha sob injeção — registrado no SUMMARY de cada plano; nomes de teste contêm o id (`REQ-40_*`) |
