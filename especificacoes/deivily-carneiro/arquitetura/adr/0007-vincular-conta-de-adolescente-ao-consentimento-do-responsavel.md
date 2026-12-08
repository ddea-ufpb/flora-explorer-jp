# ADR-0007 · Vincular a conta do adolescente ao consentimento de um responsável e minimizar os dados de identificação

- **Status:** proposta — depende de validação jurídica (ver "Em aberto")
- **Origem:** FI-01 §3.1 (público de 13–15 anos, "OAuth simples"); §8 do FI-01 ficou em branco — decidido aqui

## Contexto

- O sistema coleta de menores de idade foto, localização e horário — a combinação mais sensível do projeto.
- LGPD, art. 14: o tratamento de dados de crianças e adolescentes deve ocorrer no seu melhor interesse. O consentimento específico de um responsável é exigência expressa para **crianças** (§1º); para adolescentes, a ANPD (Enunciado CD/ANPD nº 1/2023) admite outras bases legais, desde que observado o melhor interesse.
- O ECA Digital (Lei 15.211/2025) está em vigor desde 17/03/2026 e é regulamentado pelo Decreto 12.880/2026; alcança aplicativos e jogos direcionados a crianças e adolescentes ou de acesso provável por eles — caso deste produto.
- "OAuth simples" (FI-01) resolve autenticação, mas traz do provedor nome, e-mail e foto que o sistema não precisa.

## Opções consideradas

1. Só OAuth, sem participação do responsável.
2. **OAuth + consentimento do responsável por link de e-mail, com envio de registros bloqueado até a concessão** (escolhida).
3. Conta criada pela escola/professor em nome do aluno (sem OAuth do adolescente).

## Decisão

- Login OIDC; do provedor só se guarda `oidc_provedor` + `oidc_sub` (REQ-04). O adolescente escolhe um `apelido` e informa só o `ano_nascimento`.
- Cadastro exige `email_responsavel`; o responsável recebe um link pessoal (X02). Enquanto o pedido está pendente, o link vale 7 dias para conceder ou negar; depois de uma concessão, o mesmo link serve **apenas** para revogar (transições permitidas: `pendente → concedido | negado`, `concedido → revogado`). Como o e-mail é apagado após a decisão, a página de confirmação orienta o responsável a guardar esse link.
- Enquanto não houver concessão, o app pode ser explorado (catálogo, perfis), mas `POST /registros` é recusado (REQ-03) — capturas ficam só no aparelho.
- Menores de 13 anos são recusados (REQ-06): estão fora do público e trariam a exigência mais forte do art. 14 §1º.
- O e-mail do responsável é apagado após a decisão; fica só o hash (REQ-05).

A opção 3 foi descartada porque o MVP (features 1–3) não inclui o painel do professor — o adolescente precisa conseguir entrar sozinho. A opção 1 foi descartada por adotar a leitura menos protetiva num produto que coleta localização de menores.

## Consequências

- **+** Postura conservadora e explicável na defesa; fornece canal de supervisão ao responsável.
- **+** Minimização real: um vazamento da tabela `usuario` não identifica civilmente ninguém.
- **−** Atrito no cadastro: parte dos adolescentes não terá o consentimento concedido a tempo da primeira saída de campo. Mitigação: capturas offline ficam guardadas e sobem quando a concessão chega.
- **−** Não há verificação de que o e-mail é mesmo de um responsável — limitação conhecida, registrada.

## Em aberto

- Confirmar com orientação jurídica da universidade a base legal adotada e o prazo de expurgo após revogação (15 dias, REQ-08, é hipótese de projeto).
- Verificar se o Decreto 12.880/2026 impõe aferição de idade ou ferramenta de supervisão parental específica para este tipo de aplicativo. **Prazo: antes do /paul:init.**
