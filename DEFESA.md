# Defesa de 17/12: roteiro, decisão e teste de aceitação

Material de apoio ao QUESTIONARIO 8.3. A apresentação tem 5 minutos mais arguição. **Os campos em branco
são do grupo:** nada aqui foi preenchido no lugar de vocês.

## 1. A decisão contra a sugestão do agente

A rubrica pede uma decisão em que o grupo recusou a sugestão do agente. O histórico tem três candidatas,
com a fonte. Escolham a que vocês de fato discutiram e conseguem defender na arguição.

### A. Foto no mesmo endereço do app, sem domínio próprio (recomendada)

- **O agente sugeriu:** Cloudflare Tunnel com domínio do grupo e dois endereços, um para o app e outro para
  as fotos.
- **O grupo respondeu:** não temos domínio. A foto passa pelo mesmo endereço do app: o nginx a repassa ao
  depósito preservando o `Host`, que entra na assinatura.
- **Resultado:** um endereço só serve ao túnel, ao cabo USB e à hospedagem, e o depósito continua privado.
  O teste `infra/e2e/fluxo.py` prova que sem assinatura a foto é recusada.
- **Custo aceito:** a assinatura depende do endereço. Aberto por `localhost`, o app não mostra a foto.
- **Fonte:** `QUESTIONARIO-FASE3.md`, 0.2; código em `pwa/nginx/default.conf.template`.

### B. Nada de simular autores para encher o mapa

- **O agente sugeriu:** coleta de campo do grupo mais dados sintéticos.
- **O grupo respondeu:** só dados sintéticos, identificados na tela. Com dois integrantes, a coleta só
  passaria do mínimo de 3 autores criando sessões extras, o que burlaria a própria regra de privacidade.
- **Resultado:** o mapa da demo mostra o aviso "inclui dados de demonstração", e a produção recusa esses
  dados.
- **Custo aceito:** a demo não mostra um mapa feito por pessoas reais.
- **Fonte:** `QUESTIONARIO-FASE3.md`, 3.4; código em `infra/demo/carga.py`.

### C. Gabarito com fotos públicas, em vez de fotos do grupo

- **O agente sugeriu:** calibrar o limiar com pelo menos 30 fotos tiradas e rotuladas pelo grupo.
- **O grupo respondeu:** 40 fotos públicas do iNaturalist, com a espécie conferida pela comunidade.
- **Resultado:** o limiar subiu de 0,50 para 0,75, com 94% de precisão e 42% de cobertura.
- **Custo aceito:** o Pl@ntNet pode ter visto essas fotos no treino, e o limiar pode estar otimista.
- **Cuidado:** a decisão foi tomada com o professor em 06/12, e o grupo aceitou o limiar inicial sugerido.
- **Fonte:** `QUESTIONARIO.md`, 4.2; `modulos/identificacao/gabarito/respostas/README.md`.

**Decisão escolhida:** A, foto no mesmo endereço do app, sem domínio próprio.

**Por que recusamos, nas nossas palavras:** A sugestão (a) partia de um recurso que não temos: um
domínio. Comprar um só para a apresentação prenderia a demo a um gasto e a um DNS que nenhum de nós
administra. E as opções sem domínio que o próprio questionário listava deixavam a foto sem carregar. Em vez
de abrir mão da foto ou da privacidade, mudamos o caminho: a URL assinada aponta para o mesmo endereço do
app, e o nginx repassa `/<bucket>/` ao depósito preservando o `Host`, só com `GET`. Assim a assinatura
continua valendo e o depósito continua privado. Na prática, a decisão também nos protegeu: o túnel
nomeado com DNS nem resolveu no teste (erro 1016), e com um endereço só o túnel rápido e o cabo USB
servem igualmente. O custo que aceitamos é que a foto depende do endereço configurado em
`S3_ENDPOINT_PUBLICO`: aberto por `localhost`, ou se o túnel mudar de endereço sem ajustar o `.env`, o
app não mostra a foto.

Depois da escolha, registrem-na em `.paul/ledger.toml`, como promete a resposta 8.3.

## 2. Roteiro de 5 minutos

| Tempo | O que falar | O que mostrar |
|---|---|---|
| 0:00–0:30 | A cidade não conhece a própria flora, e o inventário é caro e envelhece | capa ou o app aberto |
| 0:30–2:15 | Demo: aceitar o aviso, fotografar, confirmar, ver o resultado | celular espelhado |
| 2:15–2:45 | Catálogo e mapa. Dizer que o mapa inclui dados de demonstração e que na demo o atraso é 0, não 24 h | Meu catálogo, mapa |
| 2:45–3:30 | A decisão contra o agente: sugestão, recusa, consequência | seção 1 |
| 3:30–4:15 | Medição, com 20 usuários: envio em 19 ms, catálogo em 5 ms, mapa em até 160 ms (p95). Identificação medida com provedor simulado | tabela do README |
| 4:15–4:45 | O que a medição achou: o depósito parava de aceitar fotos depois de minutos parado, e foi corrigido | `.paul/phases/05-medicao/05-01-SUMMARY.md` |
| 4:45–5:00 | Limites e próximo passo: sem login, missões na Fase 4, limiar a rever com registros reais | — |

**Se a demo falhar**, passem ao vídeo em até 15 segundos.

**Antes de começar**
- [ ] `infra/operar.sh ps`: todos no ar; a instalação disse "Pl@ntNet real"
- [ ] Uma captura de teste feita no local da apresentação
- [ ] Celular carregado, cabo USB à mão, notificações desligadas
- [ ] Vídeo aberto em outra aba
- [ ] Uma planta, ou um lugar com planta, que já deu resultado antes

**Perguntas prováveis**
- *E se a identificação errar?* Abaixo de 0,75 de confiança o app diz que não identificou. No gabarito,
  16 das 17 identificadas estavam certas.
- *A localização da pessoa vaza?* O mapa recebe só a célula de 250 m e exige 3 autores e 24 h. O Pl@ntNet
  recebe a foto, não o local.
- *Onde está a concorrência?* Trabalhadores com `FOR UPDATE SKIP LOCKED`. Na captura, 918 fotos por minuto
  com 1 trabalhador e 2.170 com 4, sem repetir nenhuma.
- *Por que tão poucas identificadas?* Escolha do grupo: errar a espécie com segurança é pior que não dizer.

## 3. Vídeo de reserva (até 90 segundos)

Gravem a tela do celular, sem mostrar chave, `.env`, rosto, casa nem notificações:
1. aviso e aceite;
2. foto, confirmação e envio;
3. resultado com a espécie;
4. Meu catálogo e a página da espécie;
5. mapa, com o aviso de demonstração;
6. se der, modo avião: a foto espera em Envios e segue quando a rede volta.

O vídeo não vai para o repositório se mostrar pessoas ou endereço. **Onde está:** enviado ao professor por
mensagem privada (1min30, gravado no celular com o Pl@ntNet real). Na cópia enviada, a latitude, a longitude
e o endereço do túnel estão borrados; o original fica só com o grupo. Mostra os passos 1 a 5; o modo avião
(passo 6) ficou de fora.

## 4. Teste de aceitação com alguém de fora

**Situação:** combinado com o professor que o teste será aplicado presencialmente, com ele. A folha abaixo
fica em branco até lá: nenhum resultado foi preenchido antes do teste.

Entreguem o celular com o app aberto e leiam só a tarefa. Não ajudem: anotem onde a pessoa para. Digam antes
que o app guarda a foto e o local, e que ela pode apagar o registro. Usem só as iniciais.

**Pessoa (iniciais):** ____ **Data:** ____ **Aparelho e navegador:** ____ **Quem observou:** ____

| # | Tarefa lida em voz alta | Fez sozinha? (sim / com ajuda / não) | Onde travou |
|---|---|---|---|
| 1 | Descubra o nome desta planta | | |
| 2 | O app tem certeza da resposta? | | |
| 3 | Encontre as plantas que você já registrou | | |
| 4 | Esta espécie é nativa ou exótica? | | |
| 5 | Veja no mapa onde há mais plantas exóticas | | |
| 6 | Quem pode ver a sua foto e onde você estava? | | |

Perguntas finais: O que foi mais confuso? ____ Usaria de novo? Por quê? ____

**Aceito se** as tarefas 1 a 4 forem feitas sem ajuda. **Resultado:** ____ **O que vamos mudar:** ____
