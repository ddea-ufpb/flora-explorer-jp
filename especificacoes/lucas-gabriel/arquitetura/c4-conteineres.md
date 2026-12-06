# C4 · Nível 2 — Contêineres (arc42 §5)

```mermaid
C4Container
  title Flora Explorer JP — Contêineres

  Person(adolescente, "Adolescente")
  Person(professor, "Professor")
  Person(pesquisador, "Pesquisador")

  System_Boundary(flora, "Flora Explorer JP") {
    Container(app, "App mobile", "React Native (Expo), TypeScript, SQLite local", "Câmera, fila offline, catálogo, progresso")
    Container(painel, "Painel web", "React Native Web, TypeScript", "Turmas, desafios, mapa de ocorrências")
    Container(api, "API Core", "Java 21, Spring Boot 3", "Regras de negócio, contratos REST, outbox, aplicação de resultados")
    Container(worker, "Worker de identificação", "Python 3.12", "Consome registros, devolve espécie + confiança (simulada no MVP)")
    ContainerDb(db, "Banco", "PostgreSQL 16 + PostGIS 3", "Usuários, registros, catálogo, gamificação, outbox, área atendida")
    ContainerQueue(mq, "Broker", "RabbitMQ 3.13", "registro.recebido · identificacao.resultado · DLQs")
    ContainerDb(obj, "Armazenamento de fotos", "MinIO (S3)", "Fotos dos registros, privadas")
    Container(obs, "Observabilidade", "Prometheus + Grafana", "Métricas de latência, fila e erros")
  }

  System_Ext(google, "Google OIDC")

  Rel(adolescente, app, "Usa")
  Rel(professor, painel, "Usa")
  Rel(pesquisador, painel, "Usa")
  Rel(app, api, "REST/JSON + multipart", "HTTPS")
  Rel(painel, api, "REST/JSON", "HTTPS")
  Rel(api, google, "Valida id_token", "HTTPS")
  Rel(api, db, "Lê/grava", "JDBC")
  Rel(api, obj, "Grava foto; gera URL assinada", "S3 API")
  Rel(api, mq, "Publica registro.recebido (via outbox); consome identificacao.resultado", "AMQP 0-9-1")
  Rel(worker, mq, "Consome registro.recebido; publica identificacao.resultado", "AMQP 0-9-1")
  Rel(worker, obj, "Lê foto", "S3 API")
  Rel(obs, api, "Coleta /actuator/prometheus")
  Rel(obs, worker, "Coleta /metrics")
  Rel(obs, mq, "Coleta métricas do broker")
```

## Responsabilidades e decisões por contêiner

| Contêiner | Responsabilidade | Não faz | ADR |
|---|---|---|---|
| App mobile | Captura, grava localmente antes de enviar, reenvia com `client_uuid`, consulta status | Não decide espécie nem pontos | 0003, 0005 |
| Painel web | Telas do professor e do pesquisador | Não acessa fotos nem coordenadas exatas | 0004 |
| API Core | Único escritor do banco; valida, persiste, publica pela outbox, aplica resultado com efeitos atômicos | Não roda inferência | 0001, 0002, 0007 |
| Worker | Identificação (simulada no MVP); idempotente por `registro_id` | Não grava no banco | 0001 |
| Banco | Fonte da verdade; PostGIS para área atendida e células | — | 0004, 0006 |
| Broker | Desacopla picos de envio da inferência | Não é fonte da verdade | 0001, 0002 |

## Fluxo principal (captura → resultado)

```mermaid
sequenceDiagram
  autonumber
  participant App
  participant API as API Core
  participant DB as PostgreSQL
  participant MQ as RabbitMQ
  participant W as Worker
  App->>App: grava registro local (client_uuid) — REQ-06
  App->>API: POST /registros (multipart)
  API->>DB: INSERT registro (pendente) + outbox_evento, mesma transação — REQ-09
  API-->>App: 202 {id, status: pendente}
  loop publicador da outbox
    API->>MQ: registro.recebido — REQ-15
  end
  MQ->>W: registro.recebido
  W->>MQ: identificacao.resultado {especie_id, confianca}
  MQ->>API: identificacao.resultado
  API->>DB: status, descoberta, pontos, conquistas (atômico, uma vez) — REQ-17, REQ-21, REQ-22
  App->>API: GET /registros/{id} (recuo 1s, 2s, 4s…) — ADR-0005
  API-->>App: status identificado + pontos_concedidos
```
