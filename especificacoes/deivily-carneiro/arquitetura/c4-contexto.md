# C4 · Nível 1 — Contexto do sistema (arc42 §3)

O Flora Explorer JP e quem está ao redor dele: pessoas que o operam, sistemas externos dos quais depende e partes afetadas que nunca o operam.

```mermaid
flowchart TB
    adol["<b>Adolescente</b> (13–15 anos)<br/>[Pessoa]<br/>Explora praças e parques,<br/>fotografa plantas, acompanha o herbário"]
    prof["<b>Professor</b><br/>[Pessoa]<br/>Cria turmas e desafios,<br/>acompanha o progresso"]
    pesq["<b>Pesquisador / gestor ambiental</b><br/>[Pessoa]<br/>Consulta ocorrências agregadas,<br/>sobretudo de exóticas invasoras"]
    resp["<b>Responsável legal</b><br/>[Pessoa]<br/>Concede, nega ou revoga<br/>o consentimento"]

    sys["<b>Flora Explorer JP</b><br/>[Sistema de software]<br/>Jogo de exploração urbana que registra,<br/>identifica e cataloga a flora de João Pessoa"]

    oidc["<b>Provedor OIDC</b> (Google)<br/>[Sistema externo]<br/>Autenticação"]
    email["<b>Serviço de e-mail transacional</b><br/>[Sistema externo]<br/>Envia o link de consentimento"]
    flora["<b>Flora e Funga do Brasil</b> (JBRJ)<br/>[Sistema externo]<br/>Fonte do catálogo — só na importação"]
    ibge["<b>IBGE — malha municipal</b><br/>[Sistema externo]<br/>Limite de João Pessoa — só na importação"]
    osm["<b>OpenStreetMap</b><br/>[Sistema externo]<br/>Mapa base e polígonos de áreas públicas"]

    adol -- "Captura, consulta catálogo e progresso<br/>[app mobile, HTTPS]" --> sys
    prof -- "Gerencia turmas e desafios<br/>[painel web, HTTPS]" --> sys
    pesq -- "Consulta mapa e relatório agregados<br/>[painel web, HTTPS]" --> sys
    resp -- "Decide sobre o consentimento<br/>[página web via link, HTTPS]" --> sys

    sys -- "Valida id_token [OIDC]" --> oidc
    sys -- "Envia link [SMTP/API]" --> email
    email -. "E-mail com link" .-> resp
    sys -. "Importa recorte de espécies [lote]" .-> flora
    sys -. "Importa limite municipal [lote]" .-> ibge
    sys -. "Tiles e polígonos [HTTPS / lote]" .-> osm
```

## Limites (o que está dentro e fora)

| Dentro do sistema | Fora (vizinho) | Por quê |
|---|---|---|
| Contas, consentimento, captura, identificação, pontos, turmas, agregação | Autenticação de identidade | Delegada ao provedor OIDC (REQ-01) |
| Catálogo de espécies **persistido** | Catálogo de referência | Fonte é o JBRJ; a importação é em lote e o sistema funciona com a fonte fora do ar (ADR-0009) |
| Polígonos de `area_publica` e `limite_municipal` | Base cartográfica | Importados uma vez; tiles do mapa vêm do OSM |
| Envio do link | Entrega do e-mail | Serviço transacional externo |

Fora de escopo (FI-01 §5): rede social/chat, fauna, outros municípios/biomas, notas escolares.

## Partes afetadas que não operam o sistema

Não são atores do diagrama, mas são restrições de projeto:

| Parte afetada | Consequência | Onde a arquitetura responde |
|---|---|---|
| Frequentadores dos parques | Fluxo maior de jovens; rostos capturados por acidente nas fotos | Fotos visíveis só ao autor, sem EXIF (ADR-0006); destinos apenas em áreas públicas (REQ-51) |
| Estudantes sem smartphone | Exclusão em turmas que adotarem o app | Desafios por meta coletiva, sem ranking nominal (ADR-0012, REQ-45) |
| Responsáveis dos adolescentes | Dados do filho coletados por terceiro | Consentimento e revogação (ADR-0007) |
