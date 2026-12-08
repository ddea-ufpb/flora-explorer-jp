# Diretrizes globais — Flora Explorer JP

Valem para todas as fichas. Não são repetidas em cada tela.

## Público

| Ator | Situação de uso |
|---|---|
| **Adolescente (13–15 anos)** | Ao ar livre em praças e parques de João Pessoa, sob sol forte, muitas vezes em grupo, em sessões curtas (15–30 min), com 4G falho. Uma mão no celular, atenção dividida. |
| **Professor** | Em sala ou em casa, no PC ou tablet; quer configurar uma turma em poucos minutos e ver quem participou. |
| **Pesquisador / gestor ambiental** | No escritório, em desktop; quer filtrar e exportar dados confiáveis, sem enfeite. |

## Plataforma e orientação

- **App mobile** (adolescente): Android e iOS, **retrato**; largura de referência 360–430 px. Câmera e mapa em tela cheia.
- **Painel web** (professor e pesquisador): desktop e tablet, paisagem; largura de referência ≥ 1024 px, responsivo até 768 px.

## Tom de voz e de interface

- **App:** explorador curioso, encorajador, direto. Frases curtas, verbos no imperativo ("Fotografe a folha de perto"), sem infantilizar (o público tem 13–15 anos, não 8). Erros explicam o que fazer em seguida, sem culpar ("Não achamos sinal de GPS. Vá para um lugar aberto e tente de novo.").
- **Painel:** sóbrio e informativo; linguagem de escola (professor) e de dados (pesquisador). Sem gamificação no painel.
- Nomes científicos sempre em itálico, junto do nome popular.

## Princípios verificáveis

1. **Uma intenção por tela.** Cada tela tem um único botão primário (verificável: no máximo um botão de estilo primário por estado de tela).
2. **Nunca mentir sobre o envio.** O app sempre distingue "salvo no aparelho", "enviado — identificando" e "identificado"; espécie e pontos só aparecem após `status = identificado` (REQ-07).
3. **Funciona sem rede.** Capturar e salvar nunca dependem de conexão; toda tela do app tem estado *offline* explícito.
4. **Legível sob o sol.** Contraste de texto ≥ 7:1 no app (acima do AA, nível AAA de contraste) e alvos de toque ≥ 48 × 48 px.
5. **Privacidade visível.** Nenhuma tela de terceiros mostra ponto exato, foto ou nome real de um aluno; mapas de terceiros só mostram células (REQ-28).

## Referência visual

- **Inspira:** cadernos de campo de naturalistas e pranchas botânicas (ilustração, papel, verde da Mata Atlântica, ocre); a clareza de apps de trilha (mapa limpo, um botão grande de ação); a progressão leve de apps de idioma (barra de XP, medalhas).
- **Evitar:** visual "infantil" (mascotes fofos, cores saturadas demais), excesso de animação que distrai ao ar livre, confete a cada toque, padrões escuros de retenção (contagens regressivas, culpa por não jogar), dashboards carregados no painel.
- Paleta sugerida: verde-mata como primária, ocre como destaque, vermelho-alerta reservado a **espécie invasora** e erros. Cor nunca é o único sinal (sempre ícone + texto).

## Idioma e acessibilidade

- Idioma: **pt-BR**. Datas `dd/mm/aaaa`, horas 24 h, números com vírgula decimal.
- Piso: **WCAG 2.2 nível AA**, mais:
  - alvos ≥ 48 px no app (acima do 2.5.8 de 24 px);
  - todo elemento interativo com rótulo acessível (VoiceOver/TalkBack);
  - fotos de espécie com texto alternativo = nome popular + científico;
  - suporte a fonte do sistema até 200% sem perda de conteúdo;
  - respeitar `prefers-reduced-motion` (sem animação de recompensa quando ativo);
  - foco visível e ordem de foco lógica no painel; navegação total por teclado;
  - mapas sempre acompanhados de alternativa em lista (mapa não é o único meio de acesso à informação).

## Convenções comuns a todas as fichas

- **Estados:** toda ficha especifica carregando · vazio · erro · sucesso · offline · sem permissão. "Sem permissão" genérico (401/403, REQ-04) leva ao login (A01/W01) com a mensagem "Sua sessão expirou. Entre de novo."
- **Erros da API** chegam como `problem+json` com `codigo` (REQ-42); a ficha diz qual mensagem mostrar por `codigo`.
- **Barra inferior do app** (A02, A07, A09, A10): Explorar · Catálogo · Progresso · Turma, e botão central de câmera.
