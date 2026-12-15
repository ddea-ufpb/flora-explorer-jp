-- Catálogo pessoal e coletivo (plano 03-01): fila dos eventos recebidos (E1 e E3), contribuição de
-- cada registro, descoberta pessoal e lápide dos registros apagados (CONTRATOS §4).

-- Fila e idempotência: o mesmo evento_id entregue de novo não entra duas vezes. `dados` guarda só
-- o que o catálogo usa e é esvaziado quando o evento é aplicado.
CREATE TABLE evento (
  evento_id uuid PRIMARY KEY,
  tipo text NOT NULL CHECK (tipo IN ('identificacao.concluida', 'registro.apagado')),
  ocorrido_em timestamptz NOT NULL,
  dados jsonb NOT NULL,
  estado text NOT NULL DEFAULT 'pendente'
    CHECK (estado IN ('pendente', 'em_andamento', 'concluido', 'falhou')),
  tentativas int NOT NULL DEFAULT 0 CHECK (tentativas >= 0),
  disponivel_em timestamptz NOT NULL DEFAULT now(),
  recebido_em timestamptz NOT NULL DEFAULT now(),
  ultimo_erro text CHECK (length(ultimo_erro) <= 500)
);

CREATE INDEX evento_por_fazer_idx ON evento (disponivel_em)
  WHERE estado IN ('pendente', 'em_andamento');
CREATE INDEX evento_falhou_idx ON evento ((dados ->> 'registro_id')) WHERE estado = 'falhou';

-- Último resultado de cada registro. Os totais do catálogo saem daqui por consulta: sem contador.
CREATE TABLE contribuicao (
  registro_id uuid PRIMARY KEY,
  autor_id uuid NOT NULL,
  resultado text NOT NULL CHECK (resultado IN ('identificado', 'nao_identificado')),
  especie_id int REFERENCES especie_catalogo (id),
  capturado_em timestamptz NOT NULL,
  ocorrido_em timestamptz NOT NULL,
  sintetico boolean NOT NULL DEFAULT false,
  CHECK ((resultado = 'identificado') = (especie_id IS NOT NULL))
);

CREATE INDEX contribuicao_autor_idx ON contribuicao (autor_id, especie_id, capturado_em);
CREATE INDEX contribuicao_especie_idx ON contribuicao (especie_id, autor_id);

-- Primeira descoberta de cada espécie por explorador: só uma por par, garantida no banco.
CREATE TABLE descoberta_pessoal (
  autor_id uuid NOT NULL,
  especie_id int NOT NULL REFERENCES especie_catalogo (id),
  registro_id uuid NOT NULL REFERENCES contribuicao (registro_id)
    DEFERRABLE INITIALLY DEFERRED,
  descoberta_em timestamptz NOT NULL,
  PRIMARY KEY (autor_id, especie_id)
);

CREATE INDEX descoberta_pessoal_registro_idx ON descoberta_pessoal (registro_id);

-- Lápide do E3, sem prazo: um E1 que chegue depois não traz de volta um registro apagado.
CREATE TABLE registro_apagado (
  registro_id uuid PRIMARY KEY,
  apagado_em timestamptz NOT NULL DEFAULT now()
);
