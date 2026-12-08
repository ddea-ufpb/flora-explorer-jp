# Diretrizes globais de interface — Flora Explorer JP

> Camada 1. Valem para todas as telas; as fichas não as repetem.
> Contrato de dados e de ações: `../arquitetura/` (modelo de dados, OpenAPI, requisitos).

## 1. Público e situação de uso

| Ator | Quem é | Onde, quando, como | Superfície |
|---|---|---|---|
| Adolescente | 13–15 anos, estudante do ensino fundamental II em João Pessoa | Ao ar livre em praças e parques, **sol forte**, sessões curtas (15–30 min), uma mão livre (a outra segura a folha ou o caderno), 4G instável ou ausente, às vezes em grupo com a turma | App mobile |
| Professor | Docente de Ciências/Biologia | Em sala ou em casa, preparando a aula; PC ou tablet | Painel web |
| Pesquisador / gestor ambiental | Técnico de órgão ambiental, pesquisador universitário | Escritório, desktop, sessões longas de análise | Painel web |
| Responsável | Pai, mãe ou responsável legal do adolescente | Abre um link recebido por e-mail, quase sempre no celular, uma única vez | Página web (X02) |

Contexto que molda as escolhas: o adolescente **não está olhando a tela** a maior parte do tempo — está olhando a planta. A interface precisa ser legível de relance, ao sol, e tolerante a interrupções.

## 2. Plataforma e orientação

- **App mobile** (A01–A10, X01): Android e iOS, React Native; **somente retrato**; alvo de referência 360 × 800 dp; funciona offline para capturar (ADR-0002).
- **Painel web** (P01–P03, R01–R02, X01): desktop ≥ 1280 px como alvo principal; tablet em paisagem ≥ 1024 px suportado; abaixo disso, layout em coluna única, sem perder função.
- **Página do responsável** (X02): web *mobile-first*, sem login, carrega em rede 3G.

## 3. Tom de voz e de interface

**Para o adolescente:** curioso, direto, de igual para igual. Segunda pessoa ("você"). Frases curtas. Explica o porquê em uma linha. Não infantiliza, não usa gíria datada, não usa sarcasmo. Celebra a descoberta, não o vício ("Nova espécie no seu herbário!", nunca "Não perca sua sequência!"). Erro nunca culpa o usuário ("Não achamos sinal de GPS", não "Você não ativou o GPS").

**Para professor e pesquisador:** sóbrio, informativo, preciso. Números com unidade e período. Explica as limitações dos dados junto dos dados (ex.: anonimato por célula).

**Para o responsável:** claro, sem jargão jurídico, completo sobre o que é coletado e quem vê.

**Vocabulário:** usar os termos do `../arquitetura/glossario.md` (herbário, descoberta, desafio, área pública). "Registro" é o termo técnico; na interface do adolescente, "foto" ou "planta registrada".

## 4. Princípios verificáveis

1. **Da câmera ao envio em no máximo 3 toques.** Disparar (A02) → usar esta foto (A02) → confirmar local (A03). Verificação: contar toques no teste de usabilidade e no teste E2E.
2. **Nunca mentir sobre o envio.** A interface só diz "enviada" depois de 200/202 do servidor; antes disso, diz "guardada no aparelho". XP e níveis exibidos vêm sempre do servidor, nunca de cálculo local. Verificação: teste E2E com servidor fora do ar não mostra "enviada" nem pontos.
3. **Uma intenção por tela.** Cada ficha declara um único objetivo; ações secundárias são navegação. Verificação: revisão das fichas.
4. **Nenhuma tela mostra onde outra pessoa esteve.** Não existe mapa de colegas, nem foto de outro usuário, nem ponto exato de terceiro — no app ou no painel (REQ-61, REQ-70). Verificação: teste de contrato das respostas.
5. **Cor nunca é a única informação.** Nativa / exótica / invasora, estados de envio e conquistas sempre têm rótulo textual ou ícone com nome acessível. Verificação: revisão em escala de cinza + leitor de tela.

## 5. Referência visual

**Inspira:**
- Caderno de campo de naturalista e pranchas de ilustração botânica: fundo claro tipo papel, traço fino, etiquetas com nome científico em itálico.
- Paleta ancorada na Mata Atlântica: verdes profundos para ação primária, terra/âmbar para alerta, sem depender de verde × vermelho para distinguir estados.
- Sinalização de trilha de parque: ícones simples, legíveis de longe, grande contraste.

**Evitar:**
- Estética de cassino ou de jogo de recompensa aleatória: moedas girando, roletas, baús, confete contínuo, contadores piscando (ADR-0011).
- Placares e rankings com nomes (REQ-45).
- Modo escuro com baixo contraste como padrão no app: ao sol, o tema padrão é **claro e de alto contraste**; tema escuro opcional, seguindo o sistema.
- Mapas de calor de pessoas ou "quem está perto".
- Ilustrações infantis demais (o público tem 13–15 anos).

## 6. Idioma e acessibilidade

- **Idioma:** pt-BR em toda a interface. Nomes científicos em itálico e marcados como latim para leitores de tela (WCAG 3.1.2 — *Language of Parts*).
- **Piso:** WCAG 2.2 nível **AA** em todas as telas (REQ-90). Destaques que todas as fichas herdam:

| Critério | Como se aplica aqui |
|---|---|
| 1.4.3 / 1.4.11 Contraste | Texto ≥ 4,5:1; componentes e ícones informativos ≥ 3:1. Meta interna no app: ≥ 7:1 para texto principal, por causa do sol |
| 1.4.4 / 1.4.10 Redimensionar e refluxo | Texto até 200% sem perda; painel funciona a 320 px de largura CSS |
| 1.4.1 Uso de cor | Princípio 5 |
| 2.5.8 Tamanho do alvo (mínimo) | AA exige 24 × 24 px; **adotamos 48 × 48 dp no app** (uso com uma mão, em movimento) e 32 × 32 px no painel |
| 2.5.7 Movimentos de arrastar | Todo arraste (pino no mapa, *pan*) tem alternativa por toque ou botões |
| 2.4.7 / 2.4.11 Foco visível e não encoberto | Teclados e leitores no painel; barras fixas não cobrem o foco |
| 3.3.1 / 3.3.3 Erros | Mensagem em texto, junto ao campo, com sugestão de correção |
| 3.3.8 Autenticação acessível | Login OIDC, sem CAPTCHA nem quebra-cabeça |
| 4.1.3 Mensagens de status | "Guardada", "Enviada", "Identificada" anunciadas sem mover o foco |
| 2.3.1 Três flashes | Animações de conquista sem flash; respeitam "reduzir movimento" do sistema |

- **Leitores de tela:** TalkBack e VoiceOver no app; NVDA e VoiceOver no painel.
- **Mapas:** todo mapa tem uma lista ou tabela equivalente com a mesma informação (1.1.1, 1.3.1).
- **Permissões do sistema** (câmera, localização): pedidas só no momento do uso, depois de uma tela explicando para quê.
