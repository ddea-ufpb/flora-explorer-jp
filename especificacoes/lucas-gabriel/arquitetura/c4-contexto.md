# C4 · Nível 1 — Contexto (arc42 §3)

```mermaid
C4Context
  title Flora Explorer JP — Contexto

  Person(adolescente, "Adolescente (13–15 anos)", "Explora praças e parques, fotografa plantas, completa o catálogo e ganha pontos")
  Person(professor, "Professor", "Cria turmas, lança desafios e acompanha o progresso dos alunos")
  Person(pesquisador, "Pesquisador / gestor ambiental", "Consulta ocorrências agregadas de espécies nativas e invasoras")

  System(flora, "Flora Explorer JP", "Registra fotos geolocalizadas, identifica a espécie, mantém catálogo e gamificação, agrega ocorrências")

  System_Ext(google, "Google OAuth 2.0 / OIDC", "Autenticação dos três atores")
  System_Ext(reflora, "Reflora / JBRJ — Flora do Brasil", "Dados abertos das espécies (importação única no setup)")
  System_Ext(ibge, "IBGE — malha municipal", "Polígono do município de João Pessoa (importação única)")
  System_Ext(mapas, "Provedor de mapas (OpenStreetMap tiles)", "Fundo cartográfico das telas de mapa")

  Rel(adolescente, flora, "Captura e consulta", "App mobile, HTTPS")
  Rel(professor, flora, "Gerencia turmas e desafios", "Painel web, HTTPS")
  Rel(pesquisador, flora, "Consulta e exporta ocorrências", "Painel web, HTTPS")
  Rel(flora, google, "Valida id_token", "OIDC")
  Rel(flora, reflora, "Importa recorte do catálogo", "CSV/DwC-A, no setup")
  Rel(flora, ibge, "Importa polígono da área atendida", "GeoJSON, no setup")
  Rel(adolescente, mapas, "Carrega tiles do mapa", "HTTPS")
```

## Limites

| Dentro do sistema | Fora do sistema (vizinho) | Fronteira |
|---|---|---|
| Registros, catálogo local, pontos, turmas, relatórios | Google (identidade) | O sistema guarda só `oauth_sub` e e-mail; nunca senha |
| Cópia local do recorte do catálogo | Reflora | Se o Reflora cair, o sistema continua (ADR-0006) |
| Polígono de JP gravado no banco | IBGE | Importado uma vez; validação de área é local (REQ-11) |
| — | Escola / SIGAA | Sem integração; notas ficam fora (FI-01 §5) |

## Partes afetadas que não operam o sistema (FI-01 §3.2)

- **Frequentadores dos parques** — mais jovens circulando e fotografando. Mitigação: o app orienta a não fotografar pessoas (A03) e nenhuma foto é pública (REQ-29).
- **Estudantes sem smartphone** — excluídos das mecânicas. Mitigação: o professor pode registrar o aluno em dupla/grupo; o progresso do grupo aparece em P02 (questão para consolidação).
