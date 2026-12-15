-- Camada dos exploradores (plano 03-02): fila dos eventos E1 e E3, contribuição de cada registro e o
-- agregado público por célula. Nenhuma tabela guarda coordenada: só a celula_publica.

CREATE TABLE evento (
  evento_id uuid PRIMARY KEY,
  tipo text NOT NULL CHECK (tipo IN ('identificacao.concluida', 'registro.apagado')),
  ocorrido_em timestamptz NOT NULL,
  dados jsonb NOT NULL,
  estado text NOT NULL DEFAULT 'pendente'
    CHECK (estado IN ('pendente', 'em_andamento', 'concluido')),
  tentativas int NOT NULL DEFAULT 0 CHECK (tentativas >= 0),
  disponivel_em timestamptz NOT NULL DEFAULT now(),
  recebido_em timestamptz NOT NULL DEFAULT now(),
  ultimo_erro text CHECK (length(ultimo_erro) <= 500)
);

CREATE INDEX evento_por_fazer_idx ON evento (disponivel_em) WHERE estado <> 'concluido';

-- especie_id é ligação lógica com o catálogo (outro módulo), sem REFERENCES.
CREATE TABLE contribuicao (
  registro_id uuid PRIMARY KEY,
  autor_id uuid NOT NULL,
  celula_publica varchar(32) NOT NULL CHECK (celula_publica ~ '^31985:[0-9]{1,5}:[0-9]{1,5}$'),
  resultado text NOT NULL CHECK (resultado IN ('identificado', 'nao_identificado')),
  especie_id int CHECK (especie_id > 0),
  capturado_em timestamptz NOT NULL,
  ocorrido_em timestamptz NOT NULL,
  sintetico boolean NOT NULL DEFAULT false,
  CHECK ((resultado = 'identificado') = (especie_id IS NOT NULL))
);

CREATE INDEX contribuicao_celula_idx ON contribuicao (celula_publica);

-- Lápide do E3, sem prazo: um E1 que chegue depois não traz de volta um registro apagado.
CREATE TABLE registro_apagado (
  registro_id uuid PRIMARY KEY,
  apagado_em timestamptz NOT NULL DEFAULT now()
);

-- Cópia das espécies do catálogo (C8), renovada a cada hora pelo worker.
CREATE TABLE especie (
  id int PRIMARY KEY CHECK (id > 0),
  nome_cientifico text NOT NULL,
  origem text NOT NULL CHECK (origem IN ('nativa', 'exotica', 'exotica_invasora')),
  copiada_em timestamptz NOT NULL DEFAULT now()
);

-- Atraso de publicação em vigor (ATRASO_PUBLICACAO_H), gravado pelo worker. A view não recebe
-- parâmetro, então lê daqui.
CREATE TABLE parametro (
  unico boolean PRIMARY KEY DEFAULT true CHECK (unico),
  atraso_h int NOT NULL DEFAULT 24 CHECK (atraso_h >= 0)
);
INSERT INTO parametro DEFAULT VALUES;

-- O que o público pode ver (QUESTIONARIO 2.5): só registros mais velhos que o atraso e só células
-- com 3 ou mais autores distintos. O mínimo é fixo aqui: célula abaixo dele não chega ao agregado.
-- especie_id 0 = planta sem espécie (o índice único do recálculo concorrente não aceita expressão).
CREATE MATERIALIZED VIEW agregado_celula AS
WITH publicavel AS (
  SELECT c.celula_publica, c.autor_id, c.especie_id, c.sintetico
  FROM contribuicao c CROSS JOIN parametro p
  WHERE c.capturado_em <= now() - make_interval(hours => p.atraso_h)
),
visivel AS (
  SELECT celula_publica FROM publicavel
  GROUP BY celula_publica HAVING count(DISTINCT autor_id) >= 3
)
SELECT celula_publica, coalesce(especie_id, 0) AS especie_id,
  count(*)::int AS registros, bool_or(sintetico) AS sintetico
FROM publicavel JOIN visivel USING (celula_publica)
GROUP BY celula_publica, coalesce(especie_id, 0);

CREATE UNIQUE INDEX agregado_celula_idx ON agregado_celula (celula_publica, especie_id);

-- Polígono da célula de 250 m em 4326, para o GeoJSON.
CREATE FUNCTION celula_poligono(celula text) RETURNS geometry
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE AS $$
  SELECT ST_Transform(
    ST_MakeEnvelope(
      split_part(celula, ':', 2)::float8 * 250,
      split_part(celula, ':', 3)::float8 * 250,
      (split_part(celula, ':', 2)::float8 + 1) * 250,
      (split_part(celula, ':', 3)::float8 + 1) * 250,
      31985
    ),
    4326
  )
$$;
