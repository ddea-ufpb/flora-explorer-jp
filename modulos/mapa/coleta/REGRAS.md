# REGRAS.md — normalização do corpus (gerado por `coletor.py`, não editar à mão)

Fonte: GBIF Occurrence API, bruto `bruto/gbif-ocorrencias-jp_2026-12-01.jsonl.gz` (7746 registros), coletado em 2026-12-01. Licença por registro (CC0 1.0 / CC-BY 4.0).
Resultado: **4573 itens** no corpus · 3173 descartados (todos em `descartes.jsonl`, com motivo).

Uma regra por linha. *Afetou* = registros do bruto em que a regra disparou.

| Regra | Tipo | O que faz | Item do bruto que motivou | Afetou |
|---|---|---|---|---|
| R01 | descarte | Licença CC-BY-NC (ou outra fora de CC0/CC-BY 4.0) fica fora: o projeto é MIT e a carga é pública | gbifID 5938201187 (bruto L1, CC_BY_NC_4_0) | 627 |
| R02 | descarte | Identificação acima de espécie (`taxonRank` GENUS, FAMILY, ORDER…) fica fora: a incidência do mapa é por espécie | gbifID 6510416803 `Ocotea Aubl.` (GENUS) e 6510530257 `Lauraceae` (FAMILY) | 1205 |
| R03 | descarte | Ocorrência marcada como ausente (`occurrenceStatus` = ABSENT) fica fora | regra de proteção; a API pode devolver registros de ausência | 0 |
| R04 | descarte | Município declarado é outro (vizinho que o bbox pega, ou cidade distante = coordenada incoerente). Vazio, `-`, `Paraíba`, bairro de JP ou grafia quebrada de João Pessoa ficam | `municipality` = `Santa Rita` (590 no bruto); gbifID 2464788161 `Taperoá` (L7015); mantidos: `Cabo Branco`, `Jo  o Pessoa`, `Municipio Joäo Pessoa` | 557 |
| R05 | transformação | `eventDate` → AAAA-MM-DD (intervalos `a/b` ficam com a data inicial; ausente → null) | gbifID 6510285883 `2013-01-11T00:00` | 5319 |
| R06 | transformação | Coordenadas → float com 5 casas (~1 m); datum inválido assumido WGS84 pelo GBIF é mantido e sinalizado | gbifID 6510285883 `-7.134133 -34.863142`, issue GEODETIC_DATUM_ASSUMED_WGS84 | 5357 |
| R07 | transformação | Nome identificado = `scientificName` (a API de busca não devolve `verbatimScientificName`): espaços colapsados; binômio sem autoria extraído para a Etapa 2 | gbifID 6510368356: `Ziziphus platyphylla Reissek` (nome identificado) ≠ `Sarcomphalus platyphyllus` (aceito GBIF) | 5357 |
| R08 | transformação | Campos pessoais (`recordedBy`, `identifiedBy`, `rightsHolder`, `recordEnteredBy`, IDs, `media`, `extensions`) são removidos já no `obter`: nem o bruto os guarda | registros de herbário trazem o nome do coletor em `recordedBy`; fotos do iNaturalist trazem o autor em `media` | 5357 |
| R09 | dedup | Mesma ocorrência física publicada por dois datasets (mesmo nome, coordenada de 5 casas e data) entra uma vez | gbifID 2976122503 (L1006) repete gbifID 2975758911 | 784 |
