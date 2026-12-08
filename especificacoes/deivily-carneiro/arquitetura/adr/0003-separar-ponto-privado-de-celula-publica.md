# ADR-0003 · Separar o ponto exato (privado) da célula pública de 250 m, com k-anonimato e atraso de publicação

- **Status:** aceita (2026-10-27)
- **Origem:** FI-01 §3 (usuários de 13–15 anos), §4.1 (dados úteis para gestão pública) e §8 (em branco no FI-01 — decidido aqui)

## Contexto

- Cada registro é, ao mesmo tempo, um dado científico (onde ocorre a espécie) e um rastro de onde um adolescente esteve, e quando.
- O pesquisador precisa de distribuição espacial (feature 5); não precisa saber quem esteve onde, nem a posição ao metro.
- Uma camada pública "ao vivo" e precisa permitiria inferir o paradeiro de um menor (ex.: registros recorrentes perto da escola ou de casa, no mesmo horário).

## Opções consideradas

1. Guardar só a coordenada arredondada (perder o ponto exato para sempre).
2. Ponto exato visível a pesquisadores autenticados.
3. **Ponto exato guardado mas nunca exposto a terceiros; camada pública por célula de grade, com limiar de usuários distintos e atraso** (escolhida).
4. Ruído aleatório (privacidade diferencial) sobre o ponto.

## Decisão

- `registro.geom` guarda o ponto exato (necessário para conferir área de desafio e limite municipal) e só é devolvido ao autor.
- Trigger preenche `registro.celula_publica` com a célula de 250 m × 250 m da grade em SIRGAS 2000 / UTM 25S (SRID 31985).
- Agregações para pesquisador: só células com ≥ k = 3 usuários distintos no filtro (REQ-71), só registros finalizados há mais de 24 h (REQ-72).

**Origem dos números.** 250 m: menor que uma praça média de bairro não distingue sub-áreas úteis; maior que um quarteirão típico (~100 m) evita apontar uma casa. k = 3: o mínimo que impede que uma célula exiba a trajetória de uma única pessoa ou de um par. 24 h: elimina o uso "onde está o adolescente agora". Os três são hipóteses de partida, revisáveis com o pesquisador usuário — mas só para **mais** proteção sem novo ADR.

A opção 4 foi descartada por ser difícil de explicar e testar no prazo; a opção 1, por impedir a checagem de área de desafio.

## Consequências

- **+** Mitigação que preserva a função: o pesquisador continua tendo mapa de distribuição de exóticas invasoras.
- **+** Testável de forma binária (REQ-70 a REQ-72; qualidade.md Q5).
- **−** Espécies raras em áreas pouco visitadas podem nunca aparecer (célula com < 3 usuários). Aceito; registrado como consequência não pretendida na seção de dados.
- **−** O banco ainda guarda dado sensível (ponto exato de menor): exige expurgo na revogação (REQ-08) e papéis de banco distintos.
