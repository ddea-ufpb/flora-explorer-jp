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

> **Respostas do grupo:** rascunho de Lucas Gabriel, revisado e completado por Deivily Breno. Os itens
> que estavam marcados como **[confirmar]** foram preenchidos.

---

## 0. Tarefa pendente da Fase 1 (quem tiver admin na organização `ddea-ufpb`)

As quatro imagens foram publicadas, mas o GHCR as criou **privadas**. Tornem públicas, para combinar
com o repositório público e para o `docker pull` do README funcionar sem login:

- Em <https://github.com/orgs/ddea-ufpb/packages>, abrir `flora-captura`, `flora-identificacao`,
  `flora-catalogo` e `flora-mapa` → **Package settings** → **Change visibility** → **Public**.
- Conferir: `docker pull ghcr.io/ddea-ufpb/flora-mapa:latest` sem login funciona, e
  `docker run --rm -p 127.0.0.1:8004:8000 ghcr.io/ddea-ufpb/flora-mapa:latest` responde em
  `http://127.0.0.1:8004/saude`.

**Feito por / data:** ainda não feito. Conferido em 04/12/2026: o GHCR continua pedindo
autenticação para as quatro imagens. Tentamos fazer: os pacotes herdam o acesso do repositório, do
qual somos administradores, e a tela de *Package settings* abre para nós. Mas a opção **Public**
aparece desabilitada, com o aviso "Setting is disabled by organization administrators". A
organização `ddea-ufpb` não permite pacotes públicos. Pedimos ao professor, dono da organização, que
libere a visibilidade pública de pacotes nas configurações da organização (ou torne as quatro imagens
públicas); depois disso, um de nós faz a troca e confere o `docker pull` sem login.

---

## 1. Grupo e processo (grupo)

**1.1** Quem é responsável por `captura` e por `identificacao`? Informe nome e usuário do GitHub dos
quatro responsáveis.

| Módulo | Responsável | Usuário GitHub |
|---|---|---|
| `captura` | Deivily Breno | `dbreno` |
| `identificacao` | Lucas Gabriel | `LucasGabrielFontes` |
| `catalogo` | Lucas Gabriel | `LucasGabrielFontes` |
| `mapa` | Deivily Breno | `dbreno` |

Critério: cada um assume o módulo vizinho do que já tem. `identificacao` fica com quem cuida do
`catalogo`, porque a parte difícil dela é transformar o nome científico do provedor em
`especie_catalogo` (4.3): sinônimos do REFLORA, nomes populares e o gabarito de espécies, tudo
trabalho do Trabalho 2 do catálogo. `captura` fica com quem cuida do `mapa`, porque a parte difícil
dela é geográfica: coordenada, precisão, limite municipal e cálculo da `celula_publica` em SRID
31985, que o mapa já faz com o GBIF. Com dois responsáveis, a aprovação da 1.2 é sempre do outro.

**1.2** Hoje um PR entra com o CI verde e **zero aprovações**. Querem exigir a aprovação de outro
integrante? E querem um `CODEOWNERS`, para o responsável de cada módulo revisar o que mexe nele?
*Sugestão:* 1 aprovação e `CODEOWNERS` por módulo, a partir da Fase 2.

**Resposta:** De acordo. A partir da Fase 2: 1 aprovação obrigatória e `CODEOWNERS` com
`modulos/<m>/` apontando para o responsável do módulo. `infra/`, `.github/`, `docker-compose.yml` e
os arquivos da raiz ficam com os dois, e qualquer um pode aprovar. Quando o autor do PR é o
próprio dono do módulo, basta a aprovação de outro integrante.

**1.3** Quando estes artefatos, listados no README como entrada, entram no repositório? Para cada
um, informe data e responsável.

| Artefato | Data | Responsável |
|---|---|---|
| `CONTRATOS.md` (módulos, contratos entre pares, duplo de cada contrato) | 06/12 | Grupo: cada responsável escreve os contratos que o módulo dele publica; Lucas consolida |
| FI-01 de cada integrante (seções 7 e 8) | 06/12 | Cada integrante, o seu |
| Teste de independência | 06/12 | Cada integrante, o seu |
| Telas do Trabalho 1 (no mínimo dez) | 07/12 | Cada integrante sobe a própria especificação em `especificacoes/<aluno>/`, como o Trabalho 1 pedia: Deivily em `especificacoes/deivily-carneiro/`, Lucas em `especificacoes/lucas-gabriel/` |
| Arquitetura do Trabalho 1 (ADR-0003, ADR-0006, REQ-70..73, `modelo-dados.md`) | 07/12 | Junto com as telas, no mesmo PR de cada um. ADR-0003, ADR-0006, REQ-70..73 e `modelo-dados.md` estão na especificação de Deivily |

**1.4** A proposta C4 (tabela `especie_nome_popular`: nome popular → espécie, 2.413 nomes, 292
ambíguos) foi aceita pelo grupo? Se foi, como a PWA trata um nome ambíguo?
*Sugestão:* aceita, e um nome ambíguo mostra a lista de espécies possíveis em vez de escolher uma.

**Resposta:** De acordo: aceita. Um nome ambíguo mostra a lista de espécies possíveis, cada uma com
nome científico, família e origem. A tabela serve só para **busca** no catálogo. A identificação
nunca passa por nome popular: ela usa apenas o nome científico devolvido pelo provedor. Os itens de
`revisao_pendente.jsonl` só entram na tabela depois de revisão humana.

---

## 2. Usuários, papéis e privacidade (grupo)

**2.1** Como o explorador entra no sistema?
(a) e-mail e senha próprios; (b) login Google ou GitHub (OAuth); (c) conta institucional UFPB;
(d) anônimo, com um identificador gerado no aparelho.
*Sugestão:* (d) na fatia mínima, para não travar a Fase 2, e (b) na Fase 4.

**Resposta:** De acordo: (d) na fatia mínima e (b) na Fase 4, só com Google, porque o público
(moradores, escolas) quase não tem conta GitHub. Um detalhe no (d): o identificador é emitido pelo
servidor (`POST /sessao` devolve um UUID e um token assinado), e o aparelho só o guarda. Se o
identificador fosse gerado no aparelho, qualquer pessoa poderia escolher o `autor_id` de outra. Na
Fase 4, o login vincula o UUID anônimo à conta e os registros anteriores são mantidos.

Consentimento do responsável (ADR-0007 do Trabalho 1): o público previsto inclui adolescentes de 13
a 15 anos, e a ADR-0007 exige que um responsável autorize antes de qualquer envio de foto e
localização (telas A10 e X02). Como a fatia mínima não tem login nem cadastro, esse fluxo entra na
**Fase 4**, junto com o login. Até lá, a demonstração e os testes de campo são feitos só por adultos
(os integrantes e o professor). Responsável: Deivily Breno. A validação jurídica que a ADR-0007 deixa
em aberto (base legal e Decreto 12.880/2026) é pendência para antes da Fase 4.

**2.2** Como alguém ganha o papel `gestor` ou `pesquisador`, que dá acesso à coordenada precisa? Quem
concede o papel e com que critério?
*Sugestão:* um administrador concede manualmente, a partir de uma lista fixa de e-mails.

**Resposta:** De acordo. A lista fica numa variável de ambiente (`PAPEIS_GESTOR`,
`PAPEIS_PESQUISADOR`), fora do repositório, e quem edita é quem administra o deploy. Critério: o
professor, os integrantes (para a demo) e pessoas com vínculo institucional que peçam por escrito.
Até existir login (Fase 4), o painel do gestor usa um token fixo do `.env`, só em ambiente local.

**2.3** Política de borrão ou recorte quando a foto pega pessoa, fachada ou quintal. Hoje está **em
aberto** e bloqueia qualquer exposição pública de imagem. Escolham uma:
(a) foto nunca é pública (o mapa mostra só espécie e célula); (b) borrão automático de rostos antes
de publicar; (c) moderação humana antes de publicar; (d) outra.
*Sugestão:* (a) até o fim do semestre.

**Resposta:** De acordo: (a). A foto é vista só pelo próprio autor e por `gestor`/`pesquisador`,
sempre por URL assinada. Catálogo e mapa públicos mostram a espécie, a célula e a
`foto_referencia_url` do catálogo, nunca a foto do usuário.

**2.4** Mandar a foto para o Pl@ntNet ou o iNaturalist é enviar dado a terceiro. O app precisa de
um aviso ou consentimento explícito antes do primeiro envio? Qual é o texto?
*Sugestão:* aviso na primeira captura, com aceite, e texto curto escrito pelo grupo.

**Resposta:** De acordo: aviso com aceite antes da primeira captura. O aceite é guardado com a data e
a versão do texto. Antes do envio, a foto perde os metadados EXIF, e a localização não vai para o
provedor. Texto proposto:

> "Para identificar a planta, sua foto é enviada ao Pl@ntNet, um serviço de pesquisa externo com
> servidores na Europa. Sua localização não é enviada. Evite fotografar pessoas, placas de carro ou o
> interior de casas. Sua foto não aparece no mapa público. **[Aceito]** **[Agora não]**"

**2.5** Na camada pública, uma célula de 250 m com um ou dois registros pode identificar o quintal
de alguém. Querem um mínimo de registros (*k*) para exibir uma célula, ou um atraso antes de
publicar?
*Sugestão:* exibir a célula só com k ≥ 3 registros de autores diferentes.

**Resposta:** k ≥ 3 registros de autores diferentes **e** um atraso de publicação configurável,
como na ADR-0003 e no REQ-72 do Trabalho 1. O atraso é a variável `ATRASO_PUBLICACAO_H`, com padrão
de 24 h, para que um registro não revele onde alguém está agora. Na demo ao vivo ela vai a 0, e isso
fica declarado na apresentação. A regra vale só para a
camada de usuários. A camada GBIF já é pública na origem e não tem autor guardado. Na camada de
usuários, o próprio autor vê os registros dele no catálogo pessoal mesmo abaixo de k. Dois limites
a registrar:
- Com identificador anônimo, "autores diferentes" pode ser burlado por quem cria várias sessões. É
  aceitável na fatia mínima e melhora com o login da Fase 4.
- Na referência do GBIF, 257 das 341 células (75%) têm só 1 ou 2 ocorrências. Ou seja, com k = 3 a
  camada de usuários vai ficar rala na demo, e o grupo precisa fazer coleta de campo.

**2.6** Por quanto tempo guardar a foto original e a coordenada precisa? O usuário pode apagar os
próprios registros?
*Sugestão:* guardar até o fim do semestre; o usuário pode apagar, e apagar remove foto e ponto.

**Resposta:** De acordo. Guardamos só a foto comprimida, sem EXIF; a original é descartada logo
depois da compressão. Ao apagar um registro, somem a foto no storage, o registro com a coordenada e
as identificações dele. Os agregados do mapa e a pontuação são recalculados sem ele.

---

## 3. Captura: Fase 2 (responsável por `captura`)

**3.1** Quais formatos de foto são aceitos, qual o tamanho máximo do envio e para qual tamanho a
foto é comprimida antes de guardar (lado maior em pixels e qualidade)?
*Sugestão:* JPEG, PNG e HEIC; até 12 MB; JPEG com lado maior de 1600 px e qualidade 80.

**Resposta:** De acordo, com WebP a mais, porque vários Android salvam nesse formato. O formato é
conferido pelos bytes iniciais do arquivo, não pela extensão. HEIC precisa de `pillow-heif`. Acima
de 12 MB, a API responde 413.

**3.2** De onde vem a coordenada: da geolocalização do navegador, do EXIF da foto ou das duas? Se
vierem as duas e divergirem, qual vale?
*Sugestão:* navegador, com o EXIF como conferência; os metadados EXIF (inclusive o GPS) saem da foto
guardada.

**Resposta:** De acordo. Vale sempre a coordenada do navegador. Se o GPS do EXIF divergir mais de
200 m, o registro é aceito e recebe a marcação `divergencia_exif`, para análise. Sem geolocalização
do navegador (permissão negada), o registro é recusado: o EXIF não traz precisão confiável.

**3.3** Acima de qual imprecisão (`precisao_m`) o registro é recusado? Registros fora de João Pessoa
são recusados ou aceitos sem entrar no mapa?
*Sugestão:* recusar acima de 100 m; fora do limite municipal, recusar.

**Resposta:** De acordo: acima de 100 m ou sem precisão informada, recusa. Fora do limite municipal
também recusa, e o limite vem do polígono do IBGE de João Pessoa (código 2507507), versionado no
módulo. A mensagem de recusa diz o motivo, por exemplo "vá para céu aberto e tente de novo".

**3.4** Onde fica o armazenamento privado das fotos? (a) MinIO no Docker Compose; (b) S3 ou
compatível na nuvem; (c) disco local do servidor.
*Sugestão:* (a), com URL assinada de curta duração.

**Resposta:** De acordo: (a). Bucket privado, chave `registros/<aaaa>/<mm>/<uuid>.jpg`, que já
satisfaz o CHECK de `foto_chave`, e URL assinada com validade de 5 minutos.

**3.5** Qual é a fila entre a captura e a identificação?
(a) tabela no Postgres com `FOR UPDATE SKIP LOCKED`; (b) Redis; (c) RabbitMQ.
*Sugestão:* (a), que não acrescenta serviço e é fácil de medir.

**Resposta:** De acordo: (a). Para respeitar a regra de que cada papel só vê o próprio schema, a
tabela da fila fica no schema `identificacao`. A captura não escreve direto no banco de outro
módulo: ela chama `POST /interno/tarefas` da identificação (C4 do `CONTRATOS.md`), que insere na fila. Esse é o contrato, e o duplo
dele nos testes da captura é um servidor HTTP falso. A captura também tem uma fila própria, para a
compressão (3.6).

**3.6** Qual é o **componente concorrente** da captura (exigência da disciplina) e como vocês vão
mostrar que ele funciona sob carga? Exemplo: workers de compressão em paralelo, consumidos da fila.

**Resposta:** Um pool de N workers de compressão que consomem `captura.fila_compressao` com
`FOR UPDATE SKIP LOCKED`. O envio guarda a foto bruta numa área temporária do MinIO e responde
`202` com o registro em `recebido`. Cada worker:
1. comprime e remove o EXIF;
2. grava a versão final e apaga a bruta;
3. muda o status para `processando` e chama a identificação.

Como mostrar que funciona: Locust com 20 usuários enviando fotos, medindo o p95 do `202`, a vazão
(fotos/min) com 1, 2 e 4 workers e o tempo na fila. Um teste automatizado com workers simultâneos
confirma que cada tarefa é processada exatamente uma vez.

---

## 4. Identificação: Fase 2 (responsável por `identificacao`)

**4.1** Qual é o provedor principal na fatia mínima: Pl@ntNet ou iNaturalist? Quem cria a conta e
obtém a chave? Qual é a cota gratuita (requisições por dia)?
Chaves vão no `.env` e nos *secrets* do GitHub. **Nunca no repositório, que é público.**

**Resposta:** Pl@ntNet. O iNaturalist não oferece API pública do modelo de visão: segundo a
equipe, o acesso é restrito e negociado caso a caso. O adaptador configurável continua existindo,
mas só com o Pl@ntNet implementado. Quem cria a conta em my.plantnet.org é Lucas Gabriel, responsável por
`identificacao`. Cota gratuita: 500 identificações por dia, zerada às 00:00 UTC.
Acima disso, a API responde HTTP 429. Os termos também limitam a 20 requisições simultâneas por
cliente e permitem uma conta gratuita por pessoa, proibindo várias contas a partir do mesmo IP.
Por isso, o grupo usa **uma** conta só. (Corrigido em 06/12: a versão anterior dizia 10
simultâneas; os termos atuais dizem 20.)

**4.2** Qual é o limiar de confiança inicial e como ele vai ser calibrado? Existe um conjunto de
fotos com a espécie conhecida (gabarito) para medir acertos e erros?
*Sugestão:* limiar inicial de 0,50, calibrado com no mínimo 30 fotos rotuladas pelo grupo em JP.

**Resposta:** De acordo com o limiar inicial de 0,50. Gabarito: **40 fotos públicas de 31 espécies
de plantas de JP**, em [`modulos/identificacao/gabarito/`](modulos/identificacao/gabarito/), em vez
de fotos tiradas à mão pelo grupo (decisão do grupo com o professor em 06/12). São observações do
iNaturalist com a espécie conferida pela comunidade (grau de pesquisa), obtidas pelo GBIF, com
licença CC0 ou CC-BY 4.0, crédito do autor e link da observação. Todas foram conferidas a olho, sem
pessoas nem fachadas. 34 são de espécies do catálogo da PB e 6 de fora (caminho `nao_identificado`,
4.3). Limite declarado: o Pl@ntNet pode ter visto fotos do iNaturalist no treino, o que deixaria o
limiar otimista; ele é revisto com os primeiros registros reais. Calibração: para cada limiar de 0,30 a 0,90, medir a precisão entre os identificados e a
cobertura (fração identificada). Escolhemos o menor limiar com precisão ≥ 90%, porque dizer a
espécie errada com segurança é pior do que não dizer. As respostas do Pl@ntNet ao gabarito ficam
gravadas e viram fixtures (4.6).

**4.3** O provedor devolve um nome científico. Como ele vira um `especie_catalogo`? Pode usar a
`especie_equivalencia` do `mapa` e os sinônimos do REFLORA. E se o nome não estiver no catálogo da PB?
*Sugestão:* sem correspondência, o registro fica `nao_identificado`, com o nome guardado na evidência.

**Resposta:** De acordo. A busca segue esta ordem:
1. Binômio exato, sem o autor, em `especie_catalogo`.
2. Pares de `especie_equivalencia` com `mesma_especie` e confiança alta.
3. Sinônimos do REFLORA. O seed atual só tem nomes aceitos, então isso exige carregar os sinônimos
   do arquivo bruto, que já está no repositório.

Sem correspondência, o registro fica `nao_identificado`, com o nome em `nome_sugerido` e na
evidência. Como `especie_catalogo` pertence ao `catalogo`, a identificação consulta pela API do
catálogo (`GET /especies?nome_cientifico=`), nunca direto no schema dele. Os nomes sem
correspondência vão para uma lista de candidatos a entrar no catálogo.

**4.4** Os termos de uso do provedor permitem guardar a resposta bruta como evidência? E exibi-la?
Citem o trecho dos termos.

**Resposta:** Guardar, sim; exibir, só o resumo. Lido em 06/12 por Lucas Gabriel em
<https://my.plantnet.org/terms_of_use> e na FAQ de <https://my.plantnet.org/pricing>.

- **Guardar:** os termos **não tratam** de o cliente guardar as respostas. Não há proibição. O que
  eles descrevem é o conteúdo da resposta: "The API returns the most likely species with a
  confidence score and the URLs of the most similar pictures in Pl@ntNet database." Guardamos a
  resposta bruta em `identificacao.evidencia`, como evidência interna.
- **Exibir:** o resultado pode ser mostrado. O plano gratuito permite inclusive uso comercial
  ("Commercial use is allowed as long as you stay within 500 identifications per day."). A
  atribuição é pedida, mas não exigida no plano gratuito: "Any free use of Pl@ntNet API might
  acknowledge Pl@ntNet with the following sentence: The image-based plant species identification
  service used, is based on the Pl@ntNet recognition API, regularly updated and accessible through
  the site https://my.plantnet.org/". A página de preços confirma, no plano gratuito:
  “"Powered by Pl@ntNet" mention appreciated, not required”. Mesmo assim, a PWA mostra a frase de atribuição na tela de resultado.
- **O que não exibimos:** as imagens de referência que vêm na resposta. Os termos proíbem
  reproduzir o conteúdo do site sem permissão escrita ("All reproductions other than for the
  personal use of visitors to the site [...] are strictly forbidden without the express written
  permission of Pl@ntNet") e não esclarecem se isso vale para essas imagens. Na dúvida, ficam fora.
  Ao usuário aparecem espécie, confiança e a atribuição.
- **Fotos enviadas:** "The photos sent by the user are not stored in the database. They are only
  kept in our server volatile memory during the identification process." Isso entra no aviso da
  2.4.

**4.5** Se o provedor falhar (timeout, cota estourada ou erro), quantas tentativas e com que
espera? O registro fica em que estado?
*Sugestão:* 3 tentativas com espera crescente; depois disso, status `rejeitado` com o motivo,
reprocessável.

**Resposta:** De acordo, com três casos à parte:
- Timeout de 10 s e erro 5xx: 3 tentativas, com espera de 2 s, 8 s e 30 s (mais uma variação
  aleatória). Esgotadas as tentativas, o registro fica `rejeitado`, com o motivo, e pode ser
  reprocessado.
- 429 (cota): não gasta tentativa. A tarefa volta para a fila agendada para depois das 00:00 UTC.
- 404 (o Pl@ntNet não reconheceu planta): não é falha. O registro fica `nao_identificado`.

Isso exige uma coluna de motivo em `registro`, que entra numa migração da Fase 2.

**4.6** Qual é o duplo (*double*) do provedor nos testes e no CI? Respostas gravadas, servidor
falso, outra opção? O CI não pode depender de cota nem de chave.

**Resposta:** As duas coisas, ambas feitas com as respostas reais gravadas do gabarito (4.2), sem
chave:
- Nos testes unitários, um transporte HTTP falso (`httpx.MockTransport`).
- Nos testes de integração e de carga, um serviço `plantnet-falso` (FastAPI) no Compose, com
  latência configurável.

Cenários cobertos: confiança alta, confiança baixa, 404, 429, timeout e 500.

**4.7** Qual é o **componente concorrente** da identificação? Exemplo: N workers consumindo a fila
com limite de taxa para respeitar a cota.

**Resposta:** De acordo com o exemplo: N workers assíncronos consumindo a fila com
`FOR UPDATE SKIP LOCKED`, com dois limites:
- um semáforo de no máximo 10 chamadas simultâneas, metade do limite de 20 do Pl@ntNet;
- um orçamento diário no banco, de 450 por dia, com margem. Cada worker reserva com um `UPDATE`
  atômico antes de chamar o provedor.

Como mostrar que funciona: teste de carga contra o `plantnet-falso` com 1 a 3 s de latência,
mostrando que a vazão cresce com N, que nunca passa de 10 chamadas simultâneas nem do orçamento, e
que nenhuma tarefa é processada duas vezes.

---

## 5. Catálogo: Fases 3 e 4 (responsável por `catalogo`)

**5.1** Quando uma espécie entra no catálogo pessoal: só com resultado `identificado`, ou também com
a confirmação do próprio usuário?
*Sugestão:* só `identificado`; o `nao_identificado` aparece como "ocorrência sem espécie".

**Resposta:** De acordo. Sem confirmação do usuário: ela abriria uma porta para gravar espécie
errada com segurança. Se um registro for reidentificado mais tarde como `identificado`, a espécie
entra no catálogo nesse momento.

**5.2** O que o catálogo coletivo mostra? Exemplos: espécies já encontradas, quantos registros cada
uma tem, nativas contra exóticas, primeira pessoa a achar.

**Resposta:**
- Na Fase 3, as espécies já encontradas, cada uma com o número de registros e de exploradores, a
  família e a origem, filtráveis por nativa/exótica.
- Também na Fase 3, a proporção de nativas contra exóticas.
- Na Fase 4, a primeira descoberta de cada espécie, com data e apelido (só quando o usuário optar
  por mostrar; sem isso, aparece "explorador anônimo").
- Na Fase 4, a lista "ainda não encontradas": espécies do catálogo da PB com ocorrência no GBIF em
  JP que ninguém registrou ainda, vinda da API do `mapa`.

**5.3** Na Fase 4, quais missões e qual regra de pontuação? Deem pelo menos três missões concretas.
Exemplo: "registre 5 nativas diferentes no seu bairro".

**Resposta:** Pontuação: registro `identificado`, 10 pts; espécie nova para o usuário, +20; espécie
nativa, +5; primeira descoberta no sistema, +50; registro `nao_identificado`, 2 pts (a ocorrência
continua valendo). Níveis: Broto (0), Muda (100), Arvoreta (300), Árvore (700). Missões:
1. **Primeiros passos:** registre 3 espécies diferentes (+30).
2. **Raízes do Brasil:** registre 5 espécies nativas diferentes (+50).
3. **Explorador de quadras:** faça registros identificados em 5 células diferentes (+40).
4. **Mesma família:** registre 3 espécies diferentes da mesma família (+30).
5. **Terra nova:** registre numa célula em que ninguém registrou ainda (+25).

**5.4** Como evitar pontos por repetição, como fotografar a mesma árvore dez vezes? Exemplos: mesma
espécie na mesma célula conta uma vez por dia, ou distância mínima entre registros.

**Resposta:** Vale a regra do exemplo, garantida no banco: `UNIQUE (usuario, especie, celula, dia)`
na tabela de eventos de pontuação. A repetição é guardada como ocorrência e vale 0 pts. O bônus de
espécie nova vale uma vez por espécie por usuário. As missões contam espécies e células distintas,
então a repetição não as faz avançar. Há também um teto de 30 registros pontuáveis por usuário por
dia.

**5.5** Qual é o **componente concorrente** do catálogo? Exemplo: atualizar pontuação e progresso
sem condição de corrida quando chegam registros simultâneos.

**Resposta:** De acordo com o exemplo: workers que consomem os eventos de "registro identificado" e
atualizam catálogo, pontuação e missões numa transação, com três garantias:
- idempotência por `UNIQUE (evento_id)` com `ON CONFLICT DO NOTHING`;
- pontos somados por `UPDATE ... SET pontos = pontos + x`, nunca lendo, somando e gravando;
- primeira descoberta decidida por `UNIQUE (especie_id)`, de modo que só um vence.

Como mostrar que funciona: um teste com 50 eventos simultâneos do mesmo usuário e da mesma espécie
confere que o total bate e que existe exatamente uma primeira descoberta, mais Locust com 20
usuários.

---

## 6. Mapa: Fases 3 e 4 (responsável por `mapa`)

**6.1** Qual biblioteca de mapa a PWA usa (Leaflet ou MapLibre) e de onde vêm os *tiles* (OSM ou
outro)? Considerem a política de uso do provedor de tiles.
*Sugestão:* Leaflet com tiles OSM, com a atribuição na tela.

**Resposta:** De acordo: Leaflet com tiles OSM e "© OpenStreetMap contributors" na tela. A política
do OSM proíbe uso pesado e download em massa. Por isso, o mapa não funciona offline (7.2) e os
testes de carga não pedem tiles. As células vêm da API como GeoJSON, já em 4326.

**6.2** O mapa público mistura os registros dos usuários com as 4.573 ocorrências do GBIF
(`ocorrencia_referencia`), ou mostra as duas como camadas separadas?
*Sugestão:* camadas separadas, que o usuário liga e desliga.

**Resposta:** De acordo. A camada de usuários aparece ligada e a "Referência GBIF" aparece
desligada, com cor própria e atribuição da fonte e da licença, que é obrigatória para CC-BY 4.0.

**6.3** Quais indicadores o painel do gestor mostra na Fase 4? Exemplos: as células com mais
invasoras, a evolução no tempo, as espécies ameaçadas encontradas. Escolham no máximo cinco.

**Resposta:** Uma ressalva antes: o seed atual não tem **nenhuma** espécie marcada como
`exotica_invasora`, e as 872 estão com `status_ameaca = 'nao_avaliada'`. "Invasoras" e "ameaçadas"
só viram indicadores se alguém enriquecer esses campos, por exemplo com uma lista de invasoras e o
CNCFlora. Sem isso, os cinco são:
1. As células com maior proporção de exóticas.
2. A evolução semanal de registros, nativas contra exóticas.
3. As 10 espécies mais registradas, com a origem de cada uma.
4. A cobertura: células com registro de usuário, células só com GBIF e células sem nada.
5. A taxa de `nao_identificado` por semana, que mede a qualidade da identificação.

**6.4** Qual é o **componente concorrente** do mapa? Exemplo: recalcular os agregados por célula em
segundo plano enquanto as consultas são atendidas.

**Resposta:** De acordo com o exemplo: uma tarefa em segundo plano recalcula a materialized view
`agregado_celula` (célula, espécie, origem, contagem, autores distintos para o k da 2.5) com
`REFRESH MATERIALIZED VIEW CONCURRENTLY`. Ela roda a cada 60 s ou quando chega um evento, e as
leituras nunca são bloqueadas. Como mostrar que funciona: Locust lendo o mapa com e sem recálculo
rodando, comparando o p95, mais um teste mostrando que nenhuma leitura vê estado parcial.

---

## 7. PWA (grupo)

**7.1** Quais telas da fatia mínima saem das dez telas do Trabalho 1? Listem na ordem do fluxo
captura → resultado → catálogo → mapa.

**Resposta:** Sete telas, na ordem do fluxo:
1. Aviso e consentimento (2.4).
2. Câmera / captura.
3. Confirmação do envio, com a foto, a localização e a precisão.
4. Aguardando / resultado da identificação, nos casos identificado e não identificado.
5. Meu catálogo.
6. Detalhe da espécie.
7. Mapa público.

Correspondência com as telas do Trabalho 1 (especificação de Deivily, `telas/`):

| # | Tela da fatia mínima | Tela do Trabalho 1 |
|---|---|---|
| 1 | Aviso e consentimento | A10 · Cadastro e autorização, acrescida do aviso de envio ao Pl@ntNet (2.4), que não existia no Trabalho 1 |
| 2 | Câmera / captura | A02 · Câmera |
| 3 | Confirmação do envio | A03 · Confirmar local |
| — | Fila de envios offline (7.2) | A04 · Envios |
| 4 | Aguardando / resultado | A05 · Resultado do registro |
| 5 | Meu catálogo | A06 · Meu herbário |
| 6 | Detalhe da espécie | A07 · Perfil da espécie |
| 7 | Mapa público | A01 · Explorar (mapa base) com a camada de células públicas da R01 · Mapa de ocorrências |

Ficam fora da fatia mínima: A08 (progresso) e A09 (turma), que vão para a Fase 4; P01 a P03 e R02
(painéis); X01 e X02, que dependem do login da Fase 4 (2.1).

**7.2** O app precisa funcionar offline, guardando a foto e enviando quando a rede voltar?
*Sugestão:* sim para a captura (fila local), não para o mapa.

**Resposta:** De acordo. A fila local fica no IndexedDB, com no máximo 20 fotos. Coordenada,
precisão e `capturado_em` são gravadas no momento da foto. O envio usa Background Sync no Chrome
Android; no Safari iOS, que não tem esse recurso, o app reenvia ao ser aberto.

**7.3** Quais aparelhos e navegadores são o alvo mínimo? Quem testa em celular real?
*Sugestão:* Chrome Android e Safari iOS das duas últimas versões.

**Resposta:** De acordo com o Chrome Android, que cada integrante testa no próprio celular,
anotando modelo e versão. **Nenhum de nós tem iPhone:** o Safari iOS não será testado em aparelho
real. Fica como risco declarado, e testamos num iPhone emprestado se aparecer até a demo. Câmera e
geolocalização no celular exigem HTTPS (ver 8.1).

---

## 8. Deploy, medição e entrega (grupo)

**8.1** Onde a demonstração final roda? Hoje o deploy publica imagens; falta um servidor que as
rode. (a) Máquina do laboratório ou da UFPB; (b) VM na nuvem; (c) só local, no notebook do grupo.
Precisa de domínio e HTTPS? Quem tem acesso?

**Resposta:** (c): o Docker Compose roda no notebook de um integrante, exposto por um túnel HTTPS
(Cloudflare Tunnel ou ngrok). HTTPS é obrigatório, porque o celular só libera câmera e
geolocalização em contexto seguro. O domínio é o subdomínio gratuito do túnel. Se alguém conseguir
VM ou crédito de nuvem até 13/12, migramos para (b), com as mesmas imagens. Acesso: os dois
integrantes. A chave do Pl@ntNet fica só no `.env` da máquina da demo e nos secrets do GitHub.
Qual máquina roda a demo: uma **máquina do laboratório** (a), preferência de Deivily Breno, já que o
notebook de Lucas Gabriel está fora. Falta confirmar com o professor qual máquina e como é o acesso
(instalar Docker e abrir o túnel HTTPS). Responsável: Deivily Breno, até 10/12, antes do fim da Fase
3. Se o laboratório não for possível, o plano B é o notebook de Deivily Breno.

**8.2** Que latência alvo cada módulo vai medir e com quantos usuários simultâneos? Com qual
ferramenta (k6, Locust ou outra)?
*Sugestão:* p95 abaixo de 300 ms nas rotas de leitura e abaixo de 2 s no envio da foto, com 20
usuários simultâneos, medido com Locust.

**Resposta:** De acordo: Locust (Python, a mesma stack), 20 usuários, 1 minuto de aquecimento e 5
de medição, com o hardware registrado. Por módulo:

| Módulo | O que medir | Alvo |
|---|---|---|
| `captura` | p95 do envio até o `202` | < 2 s |
| `captura` | tempo na fila de compressão | medido, sem alvo fixo |
| `identificacao` | contra o `plantnet-falso`: vazão e p95 da fila até o resultado | medido, sem alvo fixo |
| `catalogo` | p95 das leituras | < 300 ms |
| `mapa` | p95 da consulta por área, durante o recálculo (6.4) | < 300 ms |

**8.3** O que precisa estar pronto no dia 17/12? Exemplos: demo ao vivo, relatório, vídeo, slides.
Há um formato exigido pela disciplina?

**Resposta:** Pelo plano de ensino (DINF00071, 2026.2), 17/12 é o **Checkpoint 3: Validação,
Desempenho e Defesa do portfólio**, com a rodada de apresentação **P4 · Defesa do portfólio**: 5 min por
equipe + arguição, com corte de tempo e rubrica divulgada antes. O que a rodada avalia: justificação
de decisões, medição com baseline e uma decisão de qualificação contra a sugestão do agente. O
checkpoint também cobre medições, UAT e empacotamento/implantação. O portfólio é o repositório com o
sistema e o `.paul/` (PROJECT, ROADMAP, STATE, PLANs, SUMMARYs e ledger).

O que vamos ter pronto:
- a defesa de 5 min, com a demo ponta a ponta ao vivo e um vídeo curto de reserva caso a demo falhe;
- o relatório de medição de cada módulo no repositório, com baseline (8.2);
- um teste de aceitação (UAT) com pelo menos um usuário de fora do grupo;
- a decisão de qualificação que vamos defender: um ponto em que recusamos a sugestão do agente,
  registrado no ledger.

Se o formato tiver mudado em relação ao plano de ensino, ajustamos.

---

*Gerado ao fechar a Fase 1. As respostas alimentam o `/paul:plan` da Fase 2.*
