# Questionário da Fase 3 (Catálogo + Mapa + PWA)

A Fase 2 está pronta. A captura e a identificação rodam ponta a ponta no Docker Compose, e o CI
prova isso a cada PR (job `e2e`):
1. a foto chega e é comprimida sem EXIF;
2. o `plantnet-falso` identifica a espécie;
3. o catálogo resolve o nome (C5);
4. o resultado volta à captura (E1);
5. o DELETE apaga tudo (E3).

Os eventos E1 e E3 para o catálogo e o mapa já esperam na fila, até esses módulos os consumirem.

As respostas do `QUESTIONARIO.md` (seções 5, 6 e 7) já fecham boa parte da Fase 3. **Este arquivo
pergunta só o que ainda falta** para escrever os planos: as rotas que a PWA vai ler, o que aparece
em cada tela, a stack da PWA, a divisão do trabalho e algumas pendências que ficaram abertas.

**Prazo:** a janela da Fase 3 é 10–13/12. Respondam até **11/12, 12h**. Sem as respostas, os planos
usam as sugestões.

## Como responder

Igual ao questionário anterior:
1. Crie um branch (`git checkout -b respostas-fase3/<seu-nome>`), escreva na linha **Resposta:** de
   cada pergunta e abra um PR.
2. Cada seção diz quem responde. Seções do grupo: combinem entre si e um de vocês escreve.
3. Quando houver **Sugestão**, ela é o padrão. "De acordo" é uma resposta válida.
4. "Não sei ainda" vale, desde que venha com quem decide e até quando.

---

## 0. Pendências da Fase 2 (quem está indicado)

**0.1** (Deivily) A demo roda numa máquina do laboratório (8.1), e a confirmação com o professor
estava prevista para 10/12. Já está acertado:
- qual é a máquina;
- quem tem acesso;
- se dá para instalar o Docker;
- se dá para abrir um túnel HTTPS?

Se não, vale o plano B (notebook do Deivily)?

**Resposta:** Não sei ainda: depende do professor, que não confirmou a máquina, o acesso, a instalação
do Docker nem o túnel. Quem decide: o professor; Deivily acompanha e registra a resposta aqui. Prazo:
12/12. Se até lá o laboratório não estiver acertado nos quatro itens, vale o plano B: o notebook do
Deivily, com Docker Compose e saída para a internet (túnel e Pl@ntNet). Nos dois casos, ensaiamos a
demo completa na máquina escolhida até 15/12, para sobrar tempo de trocar se algo falhar.

**0.2** (grupo) O celular só usa câmera e GPS em HTTPS, então a demo passa por um túnel. Há um
detalhe técnico: a foto que a PWA mostra vem do S3 por URL assinada, e a assinatura inclui o
endereço. Por isso o S3 também precisa de um endereço HTTPS, separado do app. Opções:
(a) Cloudflare Tunnel com um domínio de vocês (vários subdomínios: `app.` e `fotos.`);
(b) ngrok, que no plano grátis dá um endereço só, e a foto não carrega fora da rede local;
(c) outro.
*Sugestão:* (a). Se ninguém tiver domínio, digam e o plano propõe outra saída.

**Resposta:** Não temos domínio próprio, então (c), sem precisar de domínio: a foto passa pela **mesma origem** do app. O cliente S3 da
captura assina em estilo de caminho (`<host>/<bucket>/<chave>`), então basta:
- `S3_ENDPOINT_PUBLICO` apontar para o endereço HTTPS do túnel, o mesmo do app;
- o nginx da PWA (4.2) encaminhar `/<bucket>/` ao SeaweedFS **preservando o cabeçalho `Host`**, para
  a assinatura conferir, e aceitar só `GET` nesse caminho.

Assim um endereço só basta, e serve tanto o túnel rápido do Cloudflare (`trycloudflare.com`, grátis e
sem domínio) quanto o ngrok grátis. O bucket continua privado (2.3): sem assinatura válida, o S3
recusa. Limite: o endereço do túnel rápido muda a cada reinício, então `S3_ENDPOINT_PUBLICO` é
ajustado no `.env` antes da demo. Se a assinatura não conferir atrás do proxy (testar no 03-03),
caímos para dois túneis rápidos do Cloudflare, um para o app e outro para as fotos, também sem
domínio.

**0.3** (Lucas) A conta do Pl@ntNet já existe? A chave precisa ir para:
- o `.env` da máquina da demo;
- o secret `PLANTNET_CHAVE` do GitHub.

Com ela, rodar `modulos/identificacao/gabarito/gravar_respostas.py` e depois `calibrar.py`, que
grava as 40 respostas reais e escolhe o limiar (gasta 40 das 500 chamadas do dia). Quem faz, e até
quando? **A chave nunca vai para arquivo versionado: o repositório é público.**
*Sugestão:* Lucas, até 12/12.

**Resposta:** Feito por Lucas em 11/12, com a conta que já existia:
1. a chave está no `.env` local de Lucas e no secret `PLANTNET_CHAVE` do GitHub;
2. `gravar_respostas.py` gravou as 40 respostas (todas com status 200), e nenhum arquivo contém a
   chave;
3. `calibrar.py` escolheu **0,75**, o menor limiar com precisão ≥ 90% (critério da 4.2): precisão de
   94% e cobertura de 42%, contra 82% e 70% com 0,50. O grupo aprovou o valor.

As respostas e o novo `LIMIAR` padrão estão no **PR #18**, com o CI verde, aguardando o merge do
professor. A tabela completa e os limites da medição ficam em
`modulos/identificacao/gabarito/respostas/README.md`. Falta só pôr a chave no `.env` da máquina da
demo, quando ela for definida (0.1). O CI continua sem depender da chave (4.6).

**0.4** (grupo) Os consumidores de E1 e E3 (captura, catálogo, mapa) podem receber um E1 atrasado
depois do E3 do mesmo registro, porque a entrega não garante ordem. Proposta para o `CONTRATOS.md`:
*"o consumidor guarda o `registro_id` de cada E3 recebido e ignora E1 de registro já apagado"*.
A identificação já faz isso.
*Sugestão:* de acordo; a regra entra no CONTRATOS no primeiro plano da Fase 3.

**Resposta:** De acordo. Duas precisões para o texto do CONTRATOS:
- a lápide do E3 fica guardada **sem prazo**: é só um `registro_id` por linha, e um E1 em reentrega
  pode chegar dias depois;
- o consumidor responde `2xx` ao E1 ignorado. Se responder erro, a saída da identificação tenta para
  sempre (pendência da 02-02). Vale para os três consumidores de E1, inclusive a `captura`, quando o
  registro já não existe.

---

## 1. Divisão do trabalho e ordem (grupo)

**1.1** Quem é responsável pelo quê na Fase 3? Catálogo é do Lucas e mapa do Deivily. A PWA é do
grupo: quem responde por cada parte?
*Sugestão:* cada um faz as telas que leem o próprio módulo.
- Deivily: telas 1–4 (aviso, câmera, confirmação, resultado), que usam a captura, e tela 7 (mapa).
- Lucas: telas 5–6 (meu catálogo, detalhe da espécie).
- Esqueleto da PWA (roteamento, sessão, fila offline, build e Compose): primeiro plano, revisado
  pelos dois.

**Resposta:** De acordo com a divisão das telas, com um ajuste para equilibrar a carga: na sugestão,
Deivily fica com o mapa e cinco telas, e Lucas com o catálogo e duas. Proposta:
- Deivily: mapa (03-02), telas 1–4 e tela 7.
- Lucas: catálogo (03-01), telas 5–6, **esqueleto da PWA** (roteamento, sessão, fila offline em
  IndexedDB, build, nginx e Compose) e o e2e com Playwright no CI.
- Revisão cruzada: o esqueleto e a fila offline são revisados pelo Deivily, porque as telas 1–4
  dependem deles; as telas 1–4 e 7, pelo Lucas.

**1.2** Proposta de ordem dos planos na janela 10–13/12:
1. **03-01 Catálogo:** consumo de E1/E3, catálogo pessoal e coletivo, detalhe da espécie, C8.
2. **03-02 Mapa:** consumo de E1/E3, agregados por célula com k e atraso, camada GBIF, consumo de
   C8.
3. **03-03 PWA, parte 1:** esqueleto, aviso, câmera, confirmação, fila offline e resultado.
4. **03-04 PWA, parte 2:** meu catálogo, detalhe e mapa, mais o e2e com navegador no CI.

Os dois primeiros podem andar em paralelo. Concordam? Querem outra ordem?
*Sugestão:* de acordo.

**Resposta:** De acordo com a ordem, com duas observações:
- Hoje já é 11/12 e a janela fecha em 13/12. Para caber, 03-01 e 03-02 andam em paralelo, um por
  pessoa, e o esqueleto da PWA (início do 03-03) começa junto, com MSW no lugar das APIs: ele só
  depende da captura, que já existe.
- Se o 03-04 não fechar em 13/12, ele entra no início da Fase 4 (14/12), e a Fase 4 corta primeiro as
  missões, nunca a fatia mínima.

---

## 2. Catálogo: rotas e conteúdo (Lucas)

**2.1** **Meu catálogo** (tela 5): o que cada item mostra, e o que fazer com os registros
`nao_identificado`?
*Sugestão:* rota `GET /catalogo/meu` com o token de sessão. Para cada espécie: nome científico,
nome popular, família, origem, número de registros e data da primeira descoberta. Os
`nao_identificado` ficam numa contagem à parte ("3 plantas ainda sem espécie"), sem lista.

**Resposta:** De acordo, com três acréscimos:
- Ordem: primeira descoberta mais recente primeiro, como na A06, com filtro opcional `?origem=`.
- Cada item leva também o `especie_id`, para abrir a tela 6, e o `registro_id` da primeira
  descoberta, para a PWA abrir a tela 4 com a foto do próprio usuário (C2). O catálogo não guarda nem
  devolve foto.
- No topo, o total: "N espécies descobertas". A contagem de `nao_identificado` considera só os
  registros cujo E1 mais recente é `nao_identificado`: se um reprocessamento identificar a espécie, o
  registro sai da contagem e entra na lista (5.1).

Sem paginação na Fase 3: um usuário da demo não passa de algumas dezenas de espécies.

**2.2** **Catálogo coletivo:** a resposta 5.2 já define o conteúdo (espécies encontradas, registros,
exploradores, família, origem, filtro nativa/exótica e proporção). Ele aparece em qual tela da
fatia mínima? Nenhuma das 7 telas da resposta 7.1 é "catálogo coletivo".
(a) Uma aba dentro de "Meu catálogo"; (b) uma 8ª tela; (c) só a API na Fase 3, e a tela na Fase 4.
*Sugestão:* (a).

**Resposta:** De acordo: (a). "Meu catálogo" tem duas abas, "Minhas espécies" e "Todas da cidade". Rota
`GET /catalogo/coletivo?origem=`, com o token de sessão (só para restringir ao app; a resposta é a
mesma para todos). Cada espécie traz nome científico, nome popular, família, origem, número de
registros e de exploradores distintos. No topo, o total de espécies e a proporção nativas × exóticas,
em número e em texto, não só em cor. Não aparece autor, data de registro nem lugar, então o k da 2.5
não se aplica a esta lista.

**2.3** **Detalhe da espécie** (tela 6): no seed, `descricao`, `curiosidade` e
`foto_referencia_url` estão vazios nas 872 espécies, e 134 não têm nome popular. O que a tela
mostra?
(a) Só o que o seed tem: nome científico, nome popular, família, origem e bioma, mais quantas vezes
a espécie foi registrada (por você e por todos).
(b) (a) mais uma foto de referência de fonte aberta, como o Wikimedia Commons, com autor e licença
na tela. Alguém precisa levantar as fotos, pelo menos para as espécies do gabarito.
(c) (a) mais um texto curto escrito pelo grupo para as espécies mais comuns.
*Sugestão:* (a) na Fase 3; (b) ou (c) na Fase 4, se sobrar tempo. Lembrete (resposta 2.3): a foto
do usuário nunca aparece fora do catálogo dele.

**Resposta:** De acordo: (a) na Fase 3. Rota `GET /catalogo/especies/{id}`, com token, que devolve os
dados do seed mais `registros_meus` e `registros_todos`. Casos do seed que a tela trata:
- sem nome popular (134): o nome científico vira o título, em itálico;
- sem bioma (119, quase todas exóticas): a linha do bioma some; a origem sempre aparece com rótulo e
  uma linha de explicação ("Exótica: não é nativa do Brasil");
- crédito no rodapé: "Fonte: Flora e Funga do Brasil (REFLORA)".

(b), com o Wikimedia Commons, fica para a Fase 4, começando pelas 31 espécies do gabarito. Responsável:
Lucas, se sobrar tempo.

**2.4** **Nome popular:** `especie_catalogo.nome_popular` traz um nome por espécie (738 das 872). A
tabela `especie_nome_popular` tem 2.413 nomes, 292 deles ambíguos. Qual a PWA mostra?
*Sugestão:* `especie_catalogo.nome_popular`; sem ele, só o científico. A busca por nome popular fica
para a Fase 4.

**Resposta:** De acordo. A tabela `especie_nome_popular` não aparece na Fase 3; ela volta com a busca
na Fase 4, com a regra de nome ambíguo da resposta 1.4.

**2.5** **Reidentificação:** se o mesmo registro receber um segundo E1 (reprocessamento), o
catálogo troca a espécie antiga pela nova?
*Sugestão:* sim, vale o E1 de `ocorrido_em` mais recente, como na captura. Se a espécie antiga não
tiver outro registro, ela sai do catálogo pessoal.

**Resposta:** De acordo. Detalhes:
- a comparação usa o `ocorrido_em` do E1; um E1 mais antigo que chega depois é ignorado;
- a data da primeira descoberta pessoal é recalculada como o menor `capturado_em` entre os registros
  que restaram da espécie. O mesmo recálculo vale para o E3;
- um `rejeitado` posterior não apaga um resultado anterior, porque o catálogo ignora `rejeitado`
  (CONTRATOS, E1).

**2.6** O componente concorrente do catálogo (5.5) inclui a pontuação, que é da Fase 4. Na Fase 3,
os workers fazem só o catálogo pessoal e o coletivo, e a pontuação entra depois nos mesmos workers.
*Sugestão:* de acordo, mas o teste com 50 eventos simultâneos já entra na Fase 3, contando registros
e primeira descoberta.

**Resposta:** De acordo. O teste da Fase 3 tem duas rodadas:
1. 50 E1 simultâneos do mesmo autor e da mesma espécie, em registros diferentes: o catálogo termina
   com 50 registros e exatamente uma primeira descoberta pessoal (`UNIQUE (autor_id, especie_id)`);
2. E1 repetidos (mesmo `evento_id`) misturados com E3: o total final bate com o esperado.

A primeira descoberta coletiva, com apelido (5.2), fica para a Fase 4, junto com a pontuação.

---

## 3. Mapa: rotas e conteúdo (Deivily)

**3.1** **Camada de usuários:** o que a rota devolve e o que aparece ao tocar numa célula?
*Sugestão:* `GET /mapa/celulas?bbox=&origem=&especie_id=` devolve GeoJSON (polígono da célula em
4326) com: código da célula, número de registros, número de espécies, nativas, exóticas e a lista
das espécies com a contagem de cada uma. Só aparecem células com k ≥ 3 autores e registros com
mais de `ATRASO_PUBLICACAO_H` horas (resposta 2.5). Ao tocar, um painel mostra as espécies da
célula, sem foto e sem data exata.

**Resposta:** De acordo, com quatro precisões:
- o k (≥ 3 autores distintos) é contado na célula inteira, com todos os registros publicáveis, e não
  depois do filtro de `origem` ou `especie_id`. O filtro só escolhe quais células e contagens
  aparecem;
- o atraso conta a partir do `capturado_em`;
- sem `bbox`, a rota devolve o município inteiro (são poucas centenas de células);
- a tela tem uma lista equivalente ao mapa, com as mesmas células e espécies, para leitor de tela
  (diretrizes, seção 6).

**3.2** **Registros `nao_identificado` no mapa:** contam como ocorrência na célula (entram no total
e no k), mesmo sem espécie?
*Sugestão:* sim, como "planta sem espécie". Os `rejeitado` não contam.

**Resposta:** De acordo. Na lista da célula aparecem como "Planta sem espécie (N)". Entram no total
de registros e no k, mas não em nativas, exóticas nem no número de espécies.

**3.3** **Camada GBIF:** mesma rota com `fonte=gbif`, ou rota própria? Ela mostra as 4.573
ocorrências agregadas por célula, como a de usuários?
*Sugestão:* rota própria, `GET /mapa/referencia?bbox=`, no mesmo formato, agregada por célula e
sem k (resposta 2.5), com a atribuição da fonte e da licença na resposta.

**Resposta:** De acordo. Mesmos filtros (`origem`, `especie_id`) e mesmo formato da 3.1, para a PWA
usar o mesmo componente. A resposta traz a atribuição ("GBIF.org, ocorrências CC0 1.0 e CC-BY 4.0",
com o link da consulta do `FONTE.md`), que aparece na tela sempre que a camada estiver ligada. Como os
dados são estáticos, a resposta pode ir com cache longo (`Cache-Control`).

**3.4** **Mapa vazio na demo:** com k = 3 e atraso de 24 h, a camada de usuários fica vazia até
haver coleta de campo (a própria resposta 2.5 reconhece). Como a demo mostra o mapa?
(a) Coleta de campo do grupo antes de 17/12 (quantos registros, onde, quando);
(b) um script de carga de demonstração, com registros sintéticos marcados como tal e apagáveis;
(c) as duas.
*Sugestão:* (c). O script de (b) só roda com uma variável explícita e nunca em produção.

**Resposta:** (b), sem coleta de campo. O k ≥ 3 exige 3 autores diferentes na mesma célula, e o grupo
tem só 2 integrantes, sem um terceiro autor disponível. Criar sessões extras para simular autores
seria burlar o k (o limite já citado na 2.5), então a camada de usuários da demo vem do script:
- **Script de carga:** só roda com `DEMO_CARGA_SINTETICA=1` e recusa rodar se `AMBIENTE=producao`.
  Ele usa os próprios contratos: envia E1 sintéticos ao `POST /eventos` do catálogo e do mapa, com um
  campo opcional `dados.sintetico: true` (campo novo e opcional não quebra o contrato, regra 7), e
  apaga mandando o E3 de cada registro. Não há caminho especial no código, e a tela mostra "inclui
  dados de demonstração" enquanto houver registro sintético.
- O script gera células com ≥ 3 autores sintéticos (para aparecerem) e algumas com 1 ou 2 (para
  mostrar que o k as esconde).
- Na demo ao vivo, com `ATRASO_PUBLICACAO_H=0` (2.5): os registros que fizermos entram no catálogo
  pessoal na hora; no mapa, só aparecem se caírem numa célula que já tem ≥ 3 autores, contando os
  sintéticos. A apresentação declara as duas coisas.

**3.5** O seed não tem espécie `exotica_invasora` (resposta 6.3). Na Fase 3, a legenda do mapa e o
filtro mostram três categorias (nativa, exótica, invasora) ou duas?
*Sugestão:* duas na Fase 3. Invasora entra quando alguém enriquecer o seed: quem, com qual fonte,
até quando?

**Resposta:** Duas na Fase 3, sem fechar a porta: a API já devolve as três contagens (invasora = 0
hoje), e a PWA só mostra "Exótica invasora" na legenda e no filtro quando houver alguma no catálogo.
Enriquecimento: Lucas, dono do `especie_catalogo`, na Fase 4 se sobrar tempo, cruzando as 872
espécies com a Base de Dados Nacional de Espécies Exóticas Invasoras (Instituto Hórus), depois de
conferir a licença da fonte. Sem isso, fica como limite declarado na defesa.

---

## 4. PWA (grupo)

**4.1** **Stack.** As fichas do Trabalho 1 falam em React Native, mas o projeto decidiu por PWA
React (PROJECT.md).
*Sugestão:*
- Vite + React + TypeScript, com `react-router` e TanStack Query;
- `vite-plugin-pwa` (Workbox) para instalação e cache;
- Leaflet (resposta 6.1) e CSS com tokens próprios, sem framework de UI;
- testes com Vitest + Testing Library, MSW para os duplos (como no CONTRATOS) e um teste Playwright
  ponta a ponta no CI, contra o Compose.

Alguém tem experiência ou preferência diferente?

**Resposta:** De acordo; Deivily já tinha concordado com essa stack. Duas observações:
- versões fixadas no `package-lock.json`, com `npm ci` no CI;
- um job `pwa` próprio no CI (lint, `tsc`, Vitest e build), exigido pelo `ci-ok`. O Playwright roda
  dentro do job `e2e`, que já sobe o Compose.

**4.2** **Onde a PWA mora e como é servida.**
*Sugestão:* pasta `pwa/` na raiz (não é um dos quatro módulos). No Compose, um container nginx
serve o build e faz proxy de `/api/captura`, `/api/catalogo` e `/api/mapa` para as APIs: mesma
origem, sem CORS, e o túnel da demo aponta só para ele (mais o endereço do S3, ver 0.2).

**Resposta:** De acordo. O nginx também:
- serve o `index.html` para qualquer rota da SPA;
- encaminha `/<bucket>/` ao S3 (ver 0.2);
- **não** encaminha `/interno/*` nem `/eventos`: elas já exigem o `INTERNO_TOKEN`, mas não precisam
  ficar expostas no túnel;
- envia `Permissions-Policy: camera=(self), geolocation=(self)` e um CSP que libera só a mesma origem
  e os tiles do OSM.

O mapeamento exato dos prefixos fica para o plano, sem mudar as rotas que já existem nas APIs.

**4.3** **Visual.** Seguir as `especificacoes/deivily-carneiro/telas/diretrizes.md`, que tratam de
uso ao sol, uma mão livre, a cor nunca como única informação e o tom de voz? Já existem cores,
tipografia ou ícone do app definidos, ou o plano propõe? Nome na tela inicial: "Flora Explorer JP"?
*Sugestão:* seguir as diretrizes; o plano propõe a paleta e o ícone (verde de alto contraste, legível
ao sol), e o grupo aprova num checkpoint visual.

**Resposta:** De acordo. Não há paleta, tipografia nem ícone definidos: as diretrizes dão só a direção
(fundo claro tipo papel, verdes da Mata Atlântica, âmbar para alerta, sem depender de verde ×
vermelho). O plano propõe tokens com contraste ≥ 7:1 no texto principal (meta das diretrizes para
uso ao sol) e alvos de toque de 48 × 48 px, e o grupo aprova num checkpoint visual. Nome: "Flora
Explorer JP" na tela inicial e no manifesto, com nome curto "Flora JP". Duas adaptações das
diretrizes, que foram escritas para React Native:
- o manifesto fixa `orientation: portrait`;
- o vocabulário segue o glossário, exceto "herbário": a tela se chama "Meu catálogo", como nas rotas
  e nas respostas anteriores.

**4.4** **Sessão anônima no aparelho.** O token de 30 dias fica no `localStorage`. Se o usuário
limpar os dados do navegador ou trocar de aparelho, perde o catálogo até o login da Fase 4. A tela
"Meu catálogo" avisa?
*Sugestão:* sim: uma linha discreta, "Seu catálogo fica neste aparelho até você criar uma conta
(em breve)".

**Resposta:** De acordo. A linha fica fixa no fim da aba "Minhas espécies", sem modal. Acréscimo: o
token vence em 30 dias e o C1 não tem renovação; ao vencer, a PWA cria outra sessão e o catálogo
"some" do mesmo jeito. Para a demo (até 17/12) não faz diferença; a renovação, ou o vínculo com o
login, entra na Fase 4.

**4.5** **Espera do resultado** (tela 4). A identificação leva alguns segundos (4,3 s no e2e com o
duplo). No Pl@ntNet real pode levar mais, ou esperar a cota do dia seguinte. A tela consulta
`GET /registros/{id}` de quanto em quanto tempo, e até quando?
*Sugestão:* a cada 2 s, por até 60 s. Depois: "A identificação está demorando; o resultado aparece
em Meu catálogo quando ficar pronto." Sem notificação push na Fase 3.

**Resposta:** De acordo, com o ritmo da A05: primeira consulta em 1 s, depois a cada 2 s, até 60 s.
- A consulta pausa quando a aba vai para segundo plano (`visibilitychange`) e retoma ao voltar.
- Estados finais: `identificado`, `nao_identificado` e `rejeitado` ("Não conseguimos analisar esta
  foto. Tente fotografar de novo.").
- A mudança de estado é anunciada em `aria-live` (4.7).
- Cota esgotada aparece como demora, com o texto da sugestão.

**4.6** **Aceite do aviso** (resposta 2.4): "guardado com a data e a versão do texto", mas onde?
(a) Só no aparelho (`localStorage`); (b) também no servidor, numa rota da captura.
*Sugestão:* (a) na fatia mínima, porque a sessão é anônima; (b) na Fase 4, com o login e o
consentimento do responsável.

**Resposta:** De acordo: (a). O aparelho guarda `{versao_texto, aceito_em}`; se a versão do texto
mudar, o aviso volta. "Agora não" não grava nada e não abre a câmera.

**4.7** **Acessibilidade:** qual o alvo verificável?
*Sugestão:* sem erros do axe-core no teste Playwright; contraste AA; todos os controles com nome
acessível; navegação por teclado no desktop.

**Resposta:** De acordo, com os alvos das diretrizes:
- zero violações do axe-core (regras WCAG 2.2 A e AA) em cada uma das 7 telas, no Playwright;
- contraste AA garantido, com meta de 7:1 no texto principal;
- alvos de toque de 48 × 48 px;
- nomes científicos com `lang="la"`;
- mudanças de estado (enviada, identificada) em `aria-live`;
- lista equivalente ao mapa (3.1) e navegação por teclado no desktop.

Mais um teste manual com o TalkBack, no Android de cada integrante, uma vez antes da demo.

---

## 5. Medição na Fase 3 (Lucas e Deivily)

**5.1** As respostas 5.5, 6.4 e 8.2 preveem Locust na Fase 5. O plano da Fase 3 já deixa pronto o
script de carga de cada módulo (catálogo e mapa), sem a medição final?
*Sugestão:* sim, um `locustfile.py` por módulo, rodado uma vez contra o Compose para registrar o
baseline. A medição oficial fica na Fase 5.

**Resposta:** De acordo. Um `locustfile.py` em `modulos/catalogo/carga/` (Lucas) e outro em
`modulos/mapa/carga/` (Deivily), com as rotas de leitura que a PWA usa (`/catalogo/meu`,
`/catalogo/coletivo` e o detalhe; `/mapa/celulas` e `/mapa/referencia`). O baseline usa a
configuração da 8.2 (20 usuários, 1 min de aquecimento e 5 de medição), com o hardware anotado e uma
carga de dados conhecida (o script da 3.4), e fica registrado num `BASELINE.md` de cada módulo. Sem
tiles nem Pl@ntNet real.

---

*Gerado ao fechar a Fase 2 (2026-12-10). As respostas alimentam o `/paul:plan` da Fase 3.*
