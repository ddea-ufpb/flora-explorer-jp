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

**Resposta:**

**0.2** (grupo) O celular só usa câmera e GPS em HTTPS, então a demo passa por um túnel. Há um
detalhe técnico: a foto que a PWA mostra vem do S3 por URL assinada, e a assinatura inclui o
endereço. Por isso o S3 também precisa de um endereço HTTPS, separado do app. Opções:
(a) Cloudflare Tunnel com um domínio de vocês (vários subdomínios: `app.` e `fotos.`);
(b) ngrok, que no plano grátis dá um endereço só, e a foto não carrega fora da rede local;
(c) outro.
*Sugestão:* (a). Se ninguém tiver domínio, digam e o plano propõe outra saída.

**Resposta:**

**0.3** (Lucas) A conta do Pl@ntNet já existe? A chave precisa ir para:
- o `.env` da máquina da demo;
- o secret `PLANTNET_CHAVE` do GitHub.

Com ela, rodar `modulos/identificacao/gabarito/gravar_respostas.py` e depois `calibrar.py`, que
grava as 40 respostas reais e escolhe o limiar (gasta 40 das 500 chamadas do dia). Quem faz, e até
quando? **A chave nunca vai para arquivo versionado: o repositório é público.**
*Sugestão:* Lucas, até 12/12.

**Resposta:**

**0.4** (grupo) Os consumidores de E1 e E3 (captura, catálogo, mapa) podem receber um E1 atrasado
depois do E3 do mesmo registro, porque a entrega não garante ordem. Proposta para o `CONTRATOS.md`:
*"o consumidor guarda o `registro_id` de cada E3 recebido e ignora E1 de registro já apagado"*.
A identificação já faz isso.
*Sugestão:* de acordo; a regra entra no CONTRATOS no primeiro plano da Fase 3.

**Resposta:**

---

## 1. Divisão do trabalho e ordem (grupo)

**1.1** Quem é responsável pelo quê na Fase 3? Catálogo é do Lucas e mapa do Deivily. A PWA é do
grupo: quem responde por cada parte?
*Sugestão:* cada um faz as telas que leem o próprio módulo.
- Deivily: telas 1–4 (aviso, câmera, confirmação, resultado), que usam a captura, e tela 7 (mapa).
- Lucas: telas 5–6 (meu catálogo, detalhe da espécie).
- Esqueleto da PWA (roteamento, sessão, fila offline, build e Compose): primeiro plano, revisado
  pelos dois.

**Resposta:**

**1.2** Proposta de ordem dos planos na janela 10–13/12:
1. **03-01 Catálogo:** consumo de E1/E3, catálogo pessoal e coletivo, detalhe da espécie, C8.
2. **03-02 Mapa:** consumo de E1/E3, agregados por célula com k e atraso, camada GBIF, consumo de
   C8.
3. **03-03 PWA, parte 1:** esqueleto, aviso, câmera, confirmação, fila offline e resultado.
4. **03-04 PWA, parte 2:** meu catálogo, detalhe e mapa, mais o e2e com navegador no CI.

Os dois primeiros podem andar em paralelo. Concordam? Querem outra ordem?
*Sugestão:* de acordo.

**Resposta:**

---

## 2. Catálogo: rotas e conteúdo (Lucas)

**2.1** **Meu catálogo** (tela 5): o que cada item mostra, e o que fazer com os registros
`nao_identificado`?
*Sugestão:* rota `GET /catalogo/meu` com o token de sessão. Para cada espécie: nome científico,
nome popular, família, origem, número de registros e data da primeira descoberta. Os
`nao_identificado` ficam numa contagem à parte ("3 plantas ainda sem espécie"), sem lista.

**Resposta:**

**2.2** **Catálogo coletivo:** a resposta 5.2 já define o conteúdo (espécies encontradas, registros,
exploradores, família, origem, filtro nativa/exótica e proporção). Ele aparece em qual tela da
fatia mínima? Nenhuma das 7 telas da resposta 7.1 é "catálogo coletivo".
(a) Uma aba dentro de "Meu catálogo"; (b) uma 8ª tela; (c) só a API na Fase 3, e a tela na Fase 4.
*Sugestão:* (a).

**Resposta:**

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

**Resposta:**

**2.4** **Nome popular:** `especie_catalogo.nome_popular` traz um nome por espécie (738 das 872). A
tabela `especie_nome_popular` tem 2.413 nomes, 292 deles ambíguos. Qual a PWA mostra?
*Sugestão:* `especie_catalogo.nome_popular`; sem ele, só o científico. A busca por nome popular fica
para a Fase 4.

**Resposta:**

**2.5** **Reidentificação:** se o mesmo registro receber um segundo E1 (reprocessamento), o
catálogo troca a espécie antiga pela nova?
*Sugestão:* sim, vale o E1 de `ocorrido_em` mais recente, como na captura. Se a espécie antiga não
tiver outro registro, ela sai do catálogo pessoal.

**Resposta:**

**2.6** O componente concorrente do catálogo (5.5) inclui a pontuação, que é da Fase 4. Na Fase 3,
os workers fazem só o catálogo pessoal e o coletivo, e a pontuação entra depois nos mesmos workers.
*Sugestão:* de acordo, mas o teste com 50 eventos simultâneos já entra na Fase 3, contando registros
e primeira descoberta.

**Resposta:**

---

## 3. Mapa: rotas e conteúdo (Deivily)

**3.1** **Camada de usuários:** o que a rota devolve e o que aparece ao tocar numa célula?
*Sugestão:* `GET /mapa/celulas?bbox=&origem=&especie_id=` devolve GeoJSON (polígono da célula em
4326) com: código da célula, número de registros, número de espécies, nativas, exóticas e a lista
das espécies com a contagem de cada uma. Só aparecem células com k ≥ 3 autores e registros com
mais de `ATRASO_PUBLICACAO_H` horas (resposta 2.5). Ao tocar, um painel mostra as espécies da
célula, sem foto e sem data exata.

**Resposta:**

**3.2** **Registros `nao_identificado` no mapa:** contam como ocorrência na célula (entram no total
e no k), mesmo sem espécie?
*Sugestão:* sim, como "planta sem espécie". Os `rejeitado` não contam.

**Resposta:**

**3.3** **Camada GBIF:** mesma rota com `fonte=gbif`, ou rota própria? Ela mostra as 4.573
ocorrências agregadas por célula, como a de usuários?
*Sugestão:* rota própria, `GET /mapa/referencia?bbox=`, no mesmo formato, agregada por célula e
sem k (resposta 2.5), com a atribuição da fonte e da licença na resposta.

**Resposta:**

**3.4** **Mapa vazio na demo:** com k = 3 e atraso de 24 h, a camada de usuários fica vazia até
haver coleta de campo (a própria resposta 2.5 reconhece). Como a demo mostra o mapa?
(a) Coleta de campo do grupo antes de 17/12 (quantos registros, onde, quando);
(b) um script de carga de demonstração, com registros sintéticos marcados como tal e apagáveis;
(c) as duas.
*Sugestão:* (c). O script de (b) só roda com uma variável explícita e nunca em produção.

**Resposta:**

**3.5** O seed não tem espécie `exotica_invasora` (resposta 6.3). Na Fase 3, a legenda do mapa e o
filtro mostram três categorias (nativa, exótica, invasora) ou duas?
*Sugestão:* duas na Fase 3. Invasora entra quando alguém enriquecer o seed: quem, com qual fonte,
até quando?

**Resposta:**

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

**Resposta:**

**4.2** **Onde a PWA mora e como é servida.**
*Sugestão:* pasta `pwa/` na raiz (não é um dos quatro módulos). No Compose, um container nginx
serve o build e faz proxy de `/api/captura`, `/api/catalogo` e `/api/mapa` para as APIs: mesma
origem, sem CORS, e o túnel da demo aponta só para ele (mais o endereço do S3, ver 0.2).

**Resposta:**

**4.3** **Visual.** Seguir as `especificacoes/deivily-carneiro/telas/diretrizes.md`, que tratam de
uso ao sol, uma mão livre, a cor nunca como única informação e o tom de voz? Já existem cores,
tipografia ou ícone do app definidos, ou o plano propõe? Nome na tela inicial: "Flora Explorer JP"?
*Sugestão:* seguir as diretrizes; o plano propõe a paleta e o ícone (verde de alto contraste, legível
ao sol), e o grupo aprova num checkpoint visual.

**Resposta:**

**4.4** **Sessão anônima no aparelho.** O token de 30 dias fica no `localStorage`. Se o usuário
limpar os dados do navegador ou trocar de aparelho, perde o catálogo até o login da Fase 4. A tela
"Meu catálogo" avisa?
*Sugestão:* sim: uma linha discreta, "Seu catálogo fica neste aparelho até você criar uma conta
(em breve)".

**Resposta:**

**4.5** **Espera do resultado** (tela 4). A identificação leva alguns segundos (4,3 s no e2e com o
duplo). No Pl@ntNet real pode levar mais, ou esperar a cota do dia seguinte. A tela consulta
`GET /registros/{id}` de quanto em quanto tempo, e até quando?
*Sugestão:* a cada 2 s, por até 60 s. Depois: "A identificação está demorando; o resultado aparece
em Meu catálogo quando ficar pronto." Sem notificação push na Fase 3.

**Resposta:**

**4.6** **Aceite do aviso** (resposta 2.4): "guardado com a data e a versão do texto", mas onde?
(a) Só no aparelho (`localStorage`); (b) também no servidor, numa rota da captura.
*Sugestão:* (a) na fatia mínima, porque a sessão é anônima; (b) na Fase 4, com o login e o
consentimento do responsável.

**Resposta:**

**4.7** **Acessibilidade:** qual o alvo verificável?
*Sugestão:* sem erros do axe-core no teste Playwright; contraste AA; todos os controles com nome
acessível; navegação por teclado no desktop.

**Resposta:**

---

## 5. Medição na Fase 3 (Lucas e Deivily)

**5.1** As respostas 5.5, 6.4 e 8.2 preveem Locust na Fase 5. O plano da Fase 3 já deixa pronto o
script de carga de cada módulo (catálogo e mapa), sem a medição final?
*Sugestão:* sim, um `locustfile.py` por módulo, rodado uma vez contra o Compose para registrar o
baseline. A medição oficial fica na Fase 5.

**Resposta:**

---

*Gerado ao fechar a Fase 2 (2026-12-10). As respostas alimentam o `/paul:plan` da Fase 3.*
