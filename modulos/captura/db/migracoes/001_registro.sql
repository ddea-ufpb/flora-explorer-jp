-- Registro de observação: foto geolocalizada recebida pela captura.
-- Coordenada precisa fica aqui; a camada pública usa só celula_publica (ADR-0003).
-- autor_id ainda sem FK: a tabela de usuários chega na Fase 2.
CREATE TABLE registro (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  autor_id uuid NOT NULL,
  foto_chave text NOT NULL
    -- Chave de objeto no storage privado, nunca URL: só [A-Za-z0-9/_.-], sem barra inicial,
    -- sem '//' e sem '..'.
    CHECK (foto_chave ~ '^[A-Za-z0-9_.-][A-Za-z0-9/_.-]*$' AND length(foto_chave) <= 512
           AND foto_chave !~ '//' AND foto_chave !~ '\.\.'),
  latitude double precision NOT NULL CHECK (latitude BETWEEN -90 AND 90),
  longitude double precision NOT NULL CHECK (longitude BETWEEN -180 AND 180),
  precisao_m real CHECK (precisao_m >= 0),
  celula_publica varchar(32) NOT NULL CHECK (celula_publica ~ '^31985:[0-9]+:[0-9]+$'),
  geom geometry(Point, 4326)
    GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)) STORED,
  capturado_em timestamptz NOT NULL,
  recebido_em timestamptz NOT NULL DEFAULT now(),
  status text NOT NULL DEFAULT 'recebido'
    CHECK (status IN ('recebido', 'processando', 'processado', 'rejeitado')),
  -- Tolerância de relógio do celular: a foto não pode ser do futuro.
  CHECK (capturado_em <= recebido_em + interval '5 minutes')
);

CREATE INDEX registro_geom_idx ON registro USING gist (geom);
CREATE INDEX registro_celula_idx ON registro (celula_publica);
CREATE INDEX registro_autor_idx ON registro (autor_id);
