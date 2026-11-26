# Critérios de rotulagem do gabarito (módulo `mapa`)

Escritos antes da rotulagem e antes de qualquer execução do enriquecedor. Quem rotula é uma pessoa,
item por item, com `rotular.py`. Nenhum modelo sugere rótulo.

**Pergunta:** as ocorrências registradas com o nome A e as registradas com o nome B são da mesma espécie?

**Referência taxonômica do projeto:** *Flora e Funga do Brasil* (REFLORA), a mesma base do `especie_catalogo`
(módulo `catalogo`). Quando o GBIF e o REFLORA divergirem, vale o REFLORA, porque o mapa agrega por
`especie_catalogo`.

| Rótulo | Quando usar |
|---|---|
| `sim` | No REFLORA, um nome é sinônimo do outro, ou os dois são sinônimos do mesmo nome aceito. Variedade ou subespécie conta como a espécie (a incidência do mapa é por espécie): *X y* × *X y* var. *z* → `sim`. Grafia variante do mesmo epíteto (gênero gramatical, erro de digitação) → `sim`. |
| `nao` | No REFLORA, os dois nomes são espécies aceitas diferentes (mesmo que o GBIF os junte), ou o par só se parece na grafia. |
| `indeterminado` | Não dá para decidir com a evidência disponível: nome ausente no REFLORA e sem sinonímia clara, ou a própria fonte trata o caso como dúvida taxonômica. |

**Como verificar:** abrir a ficha do REFLORA (link na tela, quando o nome está no catálogo da PB) ou buscar
o nome em https://floradobrasil.jbrj.gov.br/consulta/ e ler a seção de sinônimos. O link do GBIF mostra a
opinião do GBIF, que serve de pista e não de resposta.

**Regra de ordem:** o `gabarito.jsonl` é commitado sozinho, antes do primeiro commit que contenha qualquer
arquivo de `execucoes/`.
