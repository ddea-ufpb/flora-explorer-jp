-- Camada de referência do mapa (seed do Trabalho 2: enriquecimento/seed/).
-- DDL de seed/schema.sql, com formato de célula verificado e geometria PostGIS derivada.
-- especie_catalogo_id aponta para o catalogo (outro módulo): ligação lógica, sem REFERENCES.
CREATE TABLE ocorrencia_referencia (
  gbif_id bigint PRIMARY KEY,
  binomio text NOT NULL,
  nome_publicado text NOT NULL,
  familia text,
  especie_catalogo_id int,
  latitude double precision NOT NULL CHECK (latitude BETWEEN -90 AND 90),
  longitude double precision NOT NULL CHECK (longitude BETWEEN -180 AND 180),
  celula_publica varchar(32) NOT NULL CHECK (celula_publica ~ '^31985:[0-9]+:[0-9]+$'),
  data_evento date,
  licenca text NOT NULL CHECK (licenca IN ('CC0_1_0', 'CC_BY_4_0')),
  fonte text NOT NULL,
  geom geometry(Point, 4326)
    GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)) STORED
);

CREATE INDEX ocorrencia_referencia_geom_idx ON ocorrencia_referencia USING gist (geom);
CREATE INDEX ocorrencia_referencia_celula_idx ON ocorrencia_referencia (celula_publica);
CREATE INDEX ocorrencia_referencia_especie_idx ON ocorrencia_referencia (especie_catalogo_id);

CREATE TABLE especie_equivalencia (
  binomio_a text NOT NULL,
  binomio_b text NOT NULL,
  mesma_especie boolean NOT NULL,
  metodo text NOT NULL CHECK (metodo IN ('regra', 'modelo')),
  confianca text NOT NULL CHECK (confianca IN ('alta', 'media', 'baixa')),
  PRIMARY KEY (binomio_a, binomio_b),
  CHECK (binomio_a < binomio_b COLLATE "C")
);
