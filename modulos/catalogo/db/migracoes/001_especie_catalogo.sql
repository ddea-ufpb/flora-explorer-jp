-- Catálogo de espécies (seed do Trabalho 2: enriquecimento/seed/especie_catalogo.sql).
-- Colunas e chaves seguem o seed, que exige UNIQUE (nome_cientifico) para o ON CONFLICT.
CREATE TABLE especie_catalogo (
  id int PRIMARY KEY,
  nome_cientifico text NOT NULL UNIQUE CHECK (length(btrim(nome_cientifico)) > 0),
  nome_popular text,
  familia text,
  bioma text,
  origem text NOT NULL CHECK (origem IN ('nativa', 'exotica', 'exotica_invasora')),
  status_ameaca text NOT NULL DEFAULT 'nao_avaliada'
    CHECK (status_ameaca IN ('nao_avaliada', 'LC', 'NT', 'VU', 'EN', 'CR', 'EW', 'EX', 'DD')),
  descricao text,
  curiosidade text,
  foto_referencia_url text,
  fonte_reflora_id text NOT NULL UNIQUE
);

-- Proposta C4 (ESQUEMA.md do catalogo): nome popular -> espécie. DDL idêntico ao do seed,
-- cujo CREATE TABLE IF NOT EXISTS passa a ser no-op.
CREATE TABLE especie_nome_popular (
  nome_popular text NOT NULL,
  especie_id int NOT NULL REFERENCES especie_catalogo(id),
  metodo text NOT NULL CHECK (metodo IN ('regra', 'modelo')),
  confianca text NOT NULL CHECK (confianca IN ('alta', 'media')),
  PRIMARY KEY (nome_popular)
);

CREATE INDEX especie_nome_popular_especie_idx ON especie_nome_popular (especie_id);
