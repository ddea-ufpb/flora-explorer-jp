# C4 · Nível 2 — Contêineres (arc42 §5)

```mermaid
flowchart TB
    adol["Adolescente"]
    prof["Professor"]
    pesq["Pesquisador"]
    resp["Responsável"]

    subgraph sistema["Flora Explorer JP"]
        app["<b>App mobile</b><br/>[React Native / Expo, TypeScript]<br/>Câmera, GPS, fila local SQLite,<br/>telas A01–A10"]
        painel["<b>Painel web</b><br/>[React + Vite, TypeScript]<br/>Telas P01–P03, R01–R02, X01, X02"]
        api["<b>API</b><br/>[Java 21, Spring Boot]<br/>REST /api/v1, regras de negócio,<br/>relay da outbox, consumidor de resultados"]
        worker["<b>Worker de identificação</b><br/>[Python]<br/>Consome pedidos; mock no MVP,<br/>modelo real depois (Semana 4)"]
        importador["<b>Job de importação</b><br/>[Python, execução manual/agendada]<br/>Catálogo, limite municipal, áreas"]
        mq[("<b>RabbitMQ</b><br/>[broker AMQP]<br/>registro.identificar,<br/>registro.identificado, DLQ")]
        db[("<b>PostgreSQL + PostGIS</b><br/>[banco relacional]<br/>esquema flora")]
        obj[("<b>Armazenamento de objetos</b><br/>[MinIO / S3, bucket privado]<br/>fotos dos registros")]
        obs["<b>Prometheus + Grafana</b><br/>[observabilidade]<br/>métricas e painéis de benchmark"]
    end

    oidc["Provedor OIDC"]
    email["Serviço de e-mail"]
    fontes["Flora e Funga do Brasil,<br/>IBGE, OpenStreetMap"]

    adol --> app
    prof --> painel
    pesq --> painel
    resp --> painel

    app -- "JSON + multipart [HTTPS]" --> api
    painel -- "JSON, GeoJSON, CSV [HTTPS]" --> api
    app -- "GET foto via URL pré-assinada [HTTPS]" --> obj
    api -- "SQL [JDBC]" --> db
    api -- "PUT foto, assina URLs [S3]" --> obj
    api -- "publica pedidos / consome resultados e DLQ [AMQP]" --> mq
    worker -- "consome pedidos / publica resultados [AMQP]" --> mq
    worker -- "GET foto, somente leitura [S3]" --> obj
    importador -- "upsert especie_catalogo, area_publica,<br/>limite_municipal [SQL]" --> db
    importador -. "lote" .-> fontes
    api -- "valida id_token" --> oidc
    api -- "envia link" --> email
    obs -- "scrape /actuator/prometheus,<br/>métricas do worker e do broker" --> api
    obs --> worker
    obs --> mq
```

## Responsabilidades e contratos

| Contêiner | Responsável por | Não faz | Contrato |
|---|---|---|---|
| App mobile | Capturar, remover EXIF, enfileirar localmente, enviar com `Idempotency-Key`, consultar resultado | Decidir espécie, calcular pontos | consome `api-v1.openapi.yaml` |
| Painel web | Professor, pesquisador, decisão do responsável (X02), login web (X01) | Ver fotos ou pontos exatos | consome `api-v1.openapi.yaml` |
| API | Autorização, validações (área, precisão, janela, limite), transação registro + outbox, aplicação do resultado (status, descoberta, XP, conquistas, desafios), agregação k-anônima | Inferência de imagem | expõe `api-v1.openapi.yaml`; produz/consome `eventos.asyncapi.yaml` |
| Worker | Ler a foto e devolver hipótese + confiança | Escrever no banco; decidir limiar | consome/produz `eventos.asyncapi.yaml` |
| Job de importação | Popular tabelas de referência de forma idempotente | Rodar em tempo de requisição | `modelo-dados.md` §2.3, §2.11 |
| PostgreSQL + PostGIS | Fonte da verdade; restrições únicas e trigger *fail-closed* | — | `modelo-dados.md` |
| RabbitMQ | Fila durável, reentrega, DLQ | Guardar estado de negócio | `eventos.asyncapi.yaml` |

## Papéis de banco (privilégio mínimo)

| Papel | Pode | Não pode |
|---|---|---|
| `flora_api` | CRUD nas tabelas de negócio | escrever em `especie_catalogo`, `limite_municipal`, `area_publica` (REQ-86) |
| `flora_importador` | escrever nas tabelas de referência | ler `registro`, `usuario`, `consentimento` |
| `flora_leitura_pesquisa` | ler a *view* `ocorrencia_celula` (já k-anônima) | ler `registro` diretamente (REQ-70) |

O worker **não** tem credencial de banco.

## Implantação (MVP)

Ambiente local e de demonstração em **Docker Compose**: `api`, `worker`, `rabbitmq`, `postgres` (imagem com PostGIS), `minio`, `prometheus`, `grafana`; o app roda no Expo Go / emulador e o painel no Vite. Hospedagem pública fica fora do MVP — a ser decidida quando houver piloto com escola (preferência por região no Brasil, para simplificar a análise de transferência internacional de dados de menores).
