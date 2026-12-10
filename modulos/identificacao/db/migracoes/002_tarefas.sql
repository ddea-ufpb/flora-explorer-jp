-- Fila de identificação (CONTRATOS C4; QUESTIONARIO 4.5, 4.7), orçamento diário do provedor,
-- saída de eventos (E1), eventos recebidos (E3) e nomes sem correspondência no catálogo (4.3).

-- Uma tarefa por pedido de identificação. registro_id é ligação lógica com a captura.
CREATE TABLE tarefa (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  registro_id uuid NOT NULL,
  -- Vêm na tarefa só para E1 repassá-los ao catálogo e ao mapa (C4).
  autor_id uuid NOT NULL,
  celula_publica varchar(32) NOT NULL CHECK (celula_publica ~ '^31985:[0-9]+:[0-9]+$'),
  capturado_em timestamptz NOT NULL,
  estado text NOT NULL DEFAULT 'pendente'
    CHECK (estado IN ('pendente', 'em_andamento', 'concluida', 'rejeitada')),
  tentativas int NOT NULL DEFAULT 0 CHECK (tentativas >= 0),
  -- pendente: quando pode ser pega; em_andamento: prazo da tomada (vencido, outro worker retoma).
  disponivel_em timestamptz NOT NULL DEFAULT now(),
  motivo text CHECK (char_length(motivo) <= 500),
  criada_em timestamptz NOT NULL DEFAULT now(),
  atualizada_em timestamptz NOT NULL DEFAULT now(),
  CHECK ((estado = 'rejeitada') = (motivo IS NOT NULL))
);

-- Contrato C4: no máximo uma tarefa aberta por registro (reenvio da captura é idempotente).
CREATE UNIQUE INDEX tarefa_aberta_por_registro ON tarefa (registro_id) WHERE estado <> 'concluida';
CREATE INDEX tarefa_fila_idx ON tarefa (disponivel_em) WHERE estado IN ('pendente', 'em_andamento');

-- Qual tarefa gerou a identificação (reidentificação gera outra tarefa e outra identificação).
ALTER TABLE identificacao ADD COLUMN tarefa_id uuid REFERENCES tarefa (id) ON DELETE SET NULL;

-- Orçamento diário de chamadas ao provedor (dia UTC, como a cota do Pl@ntNet). A reserva é um
-- UPDATE atômico que só passa enquanto usados < limite.
CREATE TABLE orcamento_diario (
  dia date PRIMARY KEY,
  usados int NOT NULL CHECK (usados >= 0),
  limite int NOT NULL CHECK (limite > 0),
  CHECK (usados <= limite)
);

-- Saída (outbox): eventos gravados na mesma transação do resultado, entregues pelo worker.
CREATE TABLE saida (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tipo text NOT NULL CHECK (tipo = 'evento'),
  destino text NOT NULL CHECK (destino IN ('captura', 'catalogo', 'mapa')),
  corpo jsonb NOT NULL,
  estado text NOT NULL DEFAULT 'pendente' CHECK (estado IN ('pendente', 'em_andamento', 'enviado')),
  tentativas int NOT NULL DEFAULT 0 CHECK (tentativas >= 0),
  disponivel_em timestamptz NOT NULL DEFAULT now(),
  criada_em timestamptz NOT NULL DEFAULT now(),
  enviada_em timestamptz,
  ultimo_erro text CHECK (char_length(ultimo_erro) <= 500),
  CHECK ((estado = 'enviado') = (enviada_em IS NOT NULL))
);

CREATE INDEX saida_fila_idx ON saida (disponivel_em) WHERE estado IN ('pendente', 'em_andamento');

-- Idempotência do consumo de eventos (E3): o mesmo evento_id só tem efeito uma vez.
CREATE TABLE evento_recebido (
  evento_id uuid PRIMARY KEY,
  tipo text NOT NULL,
  recebido_em timestamptz NOT NULL DEFAULT now()
);

-- Nomes do provedor sem espécie no catálogo: candidatos a entrar no catálogo (4.3).
CREATE TABLE nome_sem_correspondencia (
  nome text PRIMARY KEY CHECK (char_length(nome) BETWEEN 1 AND 300),
  vezes int NOT NULL DEFAULT 1 CHECK (vezes > 0),
  ultimo_em timestamptz NOT NULL DEFAULT now()
);
