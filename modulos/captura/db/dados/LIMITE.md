# Limite municipal de João Pessoa

| Campo | Valor |
|---|---|
| Município | João Pessoa (PB), código IBGE `2507507` |
| Fonte | API de malhas do IBGE, v3: `https://servicodados.ibge.gov.br/api/v3/malhas/municipios/2507507?formato=application/vnd.geo%2Bjson&qualidade=maxima` |
| Coletado em | 2026-12-08 |
| Qualidade | `maxima` (272 vértices; a `intermediaria` tem 53 e corta bairros da borda) |
| Referência | SIRGAS 2000, longitude/latitude; gravado como SRID 4326, mesma convenção de `registro.geom` |
| Licença | Dado público do IBGE, uso livre com citação da fonte: "Fonte: IBGE, Malha Municipal" |

A migração `migracoes/003_limite_municipal.sql` é gerada por `../gerar_limite.py` e versionada.
O polígono é o limite político-administrativo; a faixa de praia e o estuário seguem o desenho do
IBGE, então um ponto na areia pode cair fora. Se isso recusar registros legítimos na coleta de
campo, a correção é um buffer pequeno na consulta, não editar o polígono.
