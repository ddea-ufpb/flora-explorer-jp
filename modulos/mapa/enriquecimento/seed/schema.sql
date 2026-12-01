-- Gerado por carregar.py. Tabelas do módulo mapa (Trabalho 2). Idempotente.
-- especie_catalogo_id é o id do especie_catalogo do módulo catalogo (= fonte_reflora_id); FK lógica,
-- sem REFERENCES, para que o módulo mapa carregue sem depender da ordem de carga do catalogo.
CREATE TABLE IF NOT EXISTS ocorrencia_referencia (
  gbif_id bigint PRIMARY KEY,
  binomio text NOT NULL,
  nome_publicado text NOT NULL,
  familia text,
  especie_catalogo_id int,
  latitude double precision NOT NULL CHECK (latitude BETWEEN -90 AND 90),
  longitude double precision NOT NULL CHECK (longitude BETWEEN -180 AND 180),
  celula_publica varchar(32) NOT NULL,
  data_evento date,
  licenca text NOT NULL CHECK (licenca IN ('CC0_1_0', 'CC_BY_4_0')),
  fonte text NOT NULL
);
CREATE TABLE IF NOT EXISTS especie_equivalencia (
  binomio_a text NOT NULL,
  binomio_b text NOT NULL,
  mesma_especie boolean NOT NULL,
  metodo text NOT NULL CHECK (metodo IN ('regra', 'modelo')),
  confianca text NOT NULL CHECK (confianca IN ('alta', 'media', 'baixa')),
  PRIMARY KEY (binomio_a, binomio_b),
  CHECK (binomio_a < binomio_b)
);
