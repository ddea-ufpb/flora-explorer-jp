# Design da PWA

Placa de trilha e etiqueta de coleta. A placa verde no topo diz onde você está; a foto vem montada
numa prancha, com uma etiqueta embaixo, como numa exsicata. Segue as diretrizes do Trabalho 1
(`especificacoes/deivily-carneiro/telas/diretrizes.md`).

## Cor
Os valores ficam em `src/estilo/tokens.css`, e `contraste.test.ts` confere os pares.

| Token | Uso |
|---|---|
| `--mata` | Placa do topo e ação principal |
| `--mata-funda` | Fundo da câmera |
| `--papel`, `--folha` | Fundo das telas; prancha |
| `--tinta`, `--tinta-suave` | Texto principal e de apoio (7:1 ou mais) |
| `--ambar` | Disparo e moldura da câmera |
| `--ambar-claro` | Faixa de alerta, sempre com ícone e texto |
| `--barro` | Ação que apaga |

Só tema claro: o app é usado ao sol. A câmera é escura para o visor aparecer.

## Tipografia
Atkinson Hyperlegible Next, servida pelo app. Foi desenhada para leitura difícil: letras parecidas não
se confundem. Corpo de 18 px. Nome científico em itálico, com `lang="la"`.

## Componentes
- **Tela:** placa, conteúdo e barra de ação fixa embaixo, ao alcance do polegar. Uma ação cheia por
  tela.
- **Prancha:** foto e etiqueta. Serve para confirmar e para o resultado.
- **Faixa:** alerta no fluxo da página, nunca modal.
- **Confirmar:** ação sem volta vira pergunta no próprio lugar, com o foco em Cancelar.
- **Ícones:** traço único de 2 px (`Icone.tsx`), sempre com texto ou nome acessível.

- **Barra principal:** Fotos, Catálogo e Mapa, só nessas três telas. A atual tem fundo e peso, além da
  cor.
- **Abas:** a aba aberta é da cor do papel e continua na página.
- **Escolha:** poucas opções exclusivas (origem, mapa ou lista), com botões de rádio por baixo.
- **Origem:** sempre ícone e rótulo (`Origem.tsx`). Na proporção, nativa é cheia e exótica, listrada.
- **Mapa:** exploradores em círculo cheio, GBIF só no contorno; o tamanho é a faixa de registros. Do
  zoom 15 em diante, o quadrado real de 250 m. O mapa base perde cor para as marcas aparecerem. Toda
  informação do mapa existe também na lista.

## Regras
- Controles de 48 × 48 px ou mais.
- Estado nunca só por cor. Mudança de estado em `aria-live`.
- Movimento só para estado: a barra de "Identificando" e a etiqueta revelada uma vez. Com "reduzir
  movimento", nenhum dos dois.
- Hover só com mouse: no toque ele fica preso.
