# Questionário para as próximas fases

A Fase 1 (Fundação) está pronta: quatro módulos FastAPI, CI que falha quando deve, banco com as
regras de dados no schema e imagens publicadas no GHCR só com o CI verde. As fases 2 a 5 dependem de
decisões que só o grupo pode tomar. Este arquivo reúne essas decisões.

**Prazo:** responder antes da próxima sessão. Sem as respostas, o plano da Fase 2 trava ou vai ser
escrito com suposições que vocês depois vão ter que desfazer.

## Como responder

1. Crie um branch (`git checkout -b respostas/<seu-nome>`), escreva logo abaixo de cada pergunta,
   na linha **Resposta:**, e abra um PR. `main` está protegida: só entra por PR com o CI verde.
2. Cada seção diz quem responde. Seções do grupo: combinem entre si e um de vocês escreve.
3. Quando houver **Sugestão**, ela é o padrão que será usado se a pergunta ficar sem resposta.
   Concordar é uma resposta válida: escreva "de acordo".
4. "Não sei ainda" também vale, desde que venha com quem decide e até quando.

Prazos de referência: Fase 2 (Captura + Identificação) 06–09/12, Fase 3 (Catálogo + Mapa + PWA)
10–13/12, Fase 4 (Gamificação + Painel) 14–15/12, Fase 5 (Medição e fechamento) 16–17/12.

---

## 0. Tarefa pendente da Fase 1 (quem tiver admin na organização `ddea-ufpb`)

As quatro imagens foram publicadas, mas o GHCR as criou **privadas**. Tornem públicas, para combinar
com o repositório público e para o `docker pull` do README funcionar sem login:

- Em <https://github.com/orgs/ddea-ufpb/packages>, abrir `flora-captura`, `flora-identificacao`,
  `flora-catalogo` e `flora-mapa` → **Package settings** → **Change visibility** → **Public**.
- Conferir: `docker pull ghcr.io/ddea-ufpb/flora-mapa:latest` sem login funciona, e
  `docker run --rm -p 127.0.0.1:8004:8000 ghcr.io/ddea-ufpb/flora-mapa:latest` responde em
  `http://127.0.0.1:8004/saude`.

**Feito por / data:**

---

## 1. Grupo e processo (grupo)

**1.1** Quem é responsável por `captura` e por `identificacao`? Informe nome e usuário do GitHub dos
quatro responsáveis.

| Módulo | Responsável | Usuário GitHub |
|---|---|---|
| `captura` | | |
| `identificacao` | | |
| `catalogo` | Lucas Gabriel | |
| `mapa` | Deivily Breno | |

**1.2** Hoje um PR entra com o CI verde e **zero aprovações**. Querem exigir a aprovação de outro
integrante? E querem um `CODEOWNERS`, para o responsável de cada módulo revisar o que mexe nele?
*Sugestão:* 1 aprovação e `CODEOWNERS` por módulo, a partir da Fase 2.

**Resposta:**

**1.3** Quando estes artefatos, listados no README como entrada, entram no repositório? Para cada
um, informe data e responsável.

| Artefato | Data | Responsável |
|---|---|---|
| `CONTRATOS.md` (módulos, contratos entre pares, duplo de cada contrato) | | |
| FI-01 de cada integrante (seções 7 e 8) | | |
| Teste de independência | | |
| Telas do Trabalho 1 (no mínimo dez) | | |
| Arquitetura do Trabalho 1 (ADR-0003, ADR-0006, REQ-70..73, `modelo-dados.md`) | | |

**1.4** A proposta C4 (tabela `especie_nome_popular`: nome popular → espécie, 2.413 nomes, 292
ambíguos) foi aceita pelo grupo? Se foi, como a PWA trata um nome ambíguo?
*Sugestão:* aceita, e um nome ambíguo mostra a lista de espécies possíveis em vez de escolher uma.

**Resposta:**

---

## 2. Usuários, papéis e privacidade (grupo)

**2.1** Como o explorador entra no sistema?
(a) e-mail e senha próprios; (b) login Google ou GitHub (OAuth); (c) conta institucional UFPB;
(d) anônimo, com um identificador gerado no aparelho.
*Sugestão:* (d) na fatia mínima, para não travar a Fase 2, e (b) na Fase 4.

**Resposta:**

**2.2** Como alguém ganha o papel `gestor` ou `pesquisador`, que dá acesso à coordenada precisa? Quem
concede o papel e com que critério?
*Sugestão:* um administrador concede manualmente, a partir de uma lista fixa de e-mails.

**Resposta:**

**2.3** Política de borrão ou recorte quando a foto pega pessoa, fachada ou quintal. Hoje está **em
aberto** e bloqueia qualquer exposição pública de imagem. Escolham uma:
(a) foto nunca é pública (o mapa mostra só espécie e célula); (b) borrão automático de rostos antes
de publicar; (c) moderação humana antes de publicar; (d) outra.
*Sugestão:* (a) até o fim do semestre.

**Resposta:**

**2.4** Mandar a foto para o Pl@ntNet ou o iNaturalist é enviar dado a terceiro. O app precisa de
um aviso ou consentimento explícito antes do primeiro envio? Qual é o texto?
*Sugestão:* aviso na primeira captura, com aceite, e texto curto escrito pelo grupo.

**Resposta:**

**2.5** Na camada pública, uma célula de 250 m com um ou dois registros pode identificar o quintal
de alguém. Querem um mínimo de registros (*k*) para exibir uma célula, ou um atraso antes de
publicar?
*Sugestão:* exibir a célula só com k ≥ 3 registros de autores diferentes.

**Resposta:**

**2.6** Por quanto tempo guardar a foto original e a coordenada precisa? O usuário pode apagar os
próprios registros?
*Sugestão:* guardar até o fim do semestre; o usuário pode apagar, e apagar remove foto e ponto.

**Resposta:**

---

## 3. Captura: Fase 2 (responsável por `captura`)

**3.1** Quais formatos de foto são aceitos, qual o tamanho máximo do envio e para qual tamanho a
foto é comprimida antes de guardar (lado maior em pixels e qualidade)?
*Sugestão:* JPEG, PNG e HEIC; até 12 MB; JPEG com lado maior de 1600 px e qualidade 80.

**Resposta:**

**3.2** De onde vem a coordenada: da geolocalização do navegador, do EXIF da foto ou das duas? Se
vierem as duas e divergirem, qual vale?
*Sugestão:* navegador, com o EXIF como conferência; os metadados EXIF (inclusive o GPS) saem da foto
guardada.

**Resposta:**

**3.3** Acima de qual imprecisão (`precisao_m`) o registro é recusado? Registros fora de João Pessoa
são recusados ou aceitos sem entrar no mapa?
*Sugestão:* recusar acima de 100 m; fora do limite municipal, recusar.

**Resposta:**

**3.4** Onde fica o armazenamento privado das fotos? (a) MinIO no Docker Compose; (b) S3 ou
compatível na nuvem; (c) disco local do servidor.
*Sugestão:* (a), com URL assinada de curta duração.

**Resposta:**

**3.5** Qual é a fila entre a captura e a identificação?
(a) tabela no Postgres com `FOR UPDATE SKIP LOCKED`; (b) Redis; (c) RabbitMQ.
*Sugestão:* (a), que não acrescenta serviço e é fácil de medir.

**Resposta:**

**3.6** Qual é o **componente concorrente** da captura (exigência da disciplina) e como vocês vão
mostrar que ele funciona sob carga? Exemplo: workers de compressão em paralelo, consumidos da fila.

**Resposta:**

---

## 4. Identificação: Fase 2 (responsável por `identificacao`)

**4.1** Qual é o provedor principal na fatia mínima: Pl@ntNet ou iNaturalist? Quem cria a conta e
obtém a chave? Qual é a cota gratuita (requisições por dia)?
Chaves vão no `.env` e nos *secrets* do GitHub. **Nunca no repositório, que é público.**

**Resposta:**

**4.2** Qual é o limiar de confiança inicial e como ele vai ser calibrado? Existe um conjunto de
fotos com a espécie conhecida (gabarito) para medir acertos e erros?
*Sugestão:* limiar inicial de 0,50, calibrado com no mínimo 30 fotos rotuladas pelo grupo em JP.

**Resposta:**

**4.3** O provedor devolve um nome científico. Como ele vira um `especie_catalogo`? Pode usar a
`especie_equivalencia` do `mapa` e os sinônimos do REFLORA. E se o nome não estiver no catálogo da PB?
*Sugestão:* sem correspondência, o registro fica `nao_identificado`, com o nome guardado na evidência.

**Resposta:**

**4.4** Os termos de uso do provedor permitem guardar a resposta bruta como evidência? E exibi-la?
Citem o trecho dos termos.

**Resposta:**

**4.5** Se o provedor falhar (timeout, cota estourada ou erro), quantas tentativas e com que
espera? O registro fica em que estado?
*Sugestão:* 3 tentativas com espera crescente; depois disso, status `rejeitado` com o motivo,
reprocessável.

**Resposta:**

**4.6** Qual é o duplo (*double*) do provedor nos testes e no CI? Respostas gravadas, servidor
falso, outra opção? O CI não pode depender de cota nem de chave.

**Resposta:**

**4.7** Qual é o **componente concorrente** da identificação? Exemplo: N workers consumindo a fila
com limite de taxa para respeitar a cota.

**Resposta:**

---

## 5. Catálogo: Fases 3 e 4 (responsável por `catalogo`)

**5.1** Quando uma espécie entra no catálogo pessoal: só com resultado `identificado`, ou também com
a confirmação do próprio usuário?
*Sugestão:* só `identificado`; o `nao_identificado` aparece como "ocorrência sem espécie".

**Resposta:**

**5.2** O que o catálogo coletivo mostra? Exemplos: espécies já encontradas, quantos registros cada
uma tem, nativas contra exóticas, primeira pessoa a achar.

**Resposta:**

**5.3** Na Fase 4, quais missões e qual regra de pontuação? Deem pelo menos três missões concretas.
Exemplo: "registre 5 nativas diferentes no seu bairro".

**Resposta:**

**5.4** Como evitar pontos por repetição, como fotografar a mesma árvore dez vezes? Exemplos: mesma
espécie na mesma célula conta uma vez por dia, ou distância mínima entre registros.

**Resposta:**

**5.5** Qual é o **componente concorrente** do catálogo? Exemplo: atualizar pontuação e progresso
sem condição de corrida quando chegam registros simultâneos.

**Resposta:**

---

## 6. Mapa: Fases 3 e 4 (responsável por `mapa`)

**6.1** Qual biblioteca de mapa a PWA usa (Leaflet ou MapLibre) e de onde vêm os *tiles* (OSM ou
outro)? Considerem a política de uso do provedor de tiles.
*Sugestão:* Leaflet com tiles OSM, com a atribuição na tela.

**Resposta:**

**6.2** O mapa público mistura os registros dos usuários com as 4.573 ocorrências do GBIF
(`ocorrencia_referencia`), ou mostra as duas como camadas separadas?
*Sugestão:* camadas separadas, que o usuário liga e desliga.

**Resposta:**

**6.3** Quais indicadores o painel do gestor mostra na Fase 4? Exemplos: as células com mais
invasoras, a evolução no tempo, as espécies ameaçadas encontradas. Escolham no máximo cinco.

**Resposta:**

**6.4** Qual é o **componente concorrente** do mapa? Exemplo: recalcular os agregados por célula em
segundo plano enquanto as consultas são atendidas.

**Resposta:**

---

## 7. PWA (grupo)

**7.1** Quais telas da fatia mínima saem das dez telas do Trabalho 1? Listem na ordem do fluxo
captura → resultado → catálogo → mapa.

**Resposta:**

**7.2** O app precisa funcionar offline, guardando a foto e enviando quando a rede voltar?
*Sugestão:* sim para a captura (fila local), não para o mapa.

**Resposta:**

**7.3** Quais aparelhos e navegadores são o alvo mínimo? Quem testa em celular real?
*Sugestão:* Chrome Android e Safari iOS das duas últimas versões.

**Resposta:**

---

## 8. Deploy, medição e entrega (grupo)

**8.1** Onde a demonstração final roda? Hoje o deploy publica imagens; falta um servidor que as
rode. (a) Máquina do laboratório ou da UFPB; (b) VM na nuvem; (c) só local, no notebook do grupo.
Precisa de domínio e HTTPS? Quem tem acesso?

**Resposta:**

**8.2** Que latência alvo cada módulo vai medir e com quantos usuários simultâneos? Com qual
ferramenta (k6, Locust ou outra)?
*Sugestão:* p95 abaixo de 300 ms nas rotas de leitura e abaixo de 2 s no envio da foto, com 20
usuários simultâneos, medido com Locust.

**Resposta:**

**8.3** O que precisa estar pronto no dia 17/12? Exemplos: demo ao vivo, relatório, vídeo, slides.
Há um formato exigido pela disciplina?

**Resposta:**

---

*Gerado ao fechar a Fase 1. As respostas alimentam o `/paul:plan` da Fase 2.*
