-- Processamento do registro (plano 02-02): compressão, saída (outbox), resultado da identificação
-- e idempotência dos eventos recebidos (CONTRATOS §1, regra 4; C4; E1; E3).

-- Chave da foto por estágio: bruta só antes da compressão; final em registros/<aaaa>/<mm>/ depois.
-- Rejeitado aceita as duas (pode ser rejeitado antes ou depois da compressão).
ALTER TABLE registro ADD CONSTRAINT registro_chave_por_estagio CHECK (
  (status = 'recebido' AND foto_chave ~ '^brutas/')
  OR (status IN ('processando', 'processado') AND foto_chave ~ '^registros/[0-9]{4}/[0-9]{2}/')
  OR (status = 'rejeitado' AND foto_chave ~ '^(brutas/|registros/[0-9]{4}/[0-9]{2}/)')
);

-- Saída: envios para outros módulos e remoções no S3, gravados na mesma transação da mudança e
-- entregues pelo worker de saída. Sem FK para registro: o E3 e a remoção de objeto sobrevivem
-- ao registro apagado.
CREATE TABLE saida (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  tipo text NOT NULL CHECK (tipo IN ('tarefa_identificacao', 'evento', 'apagar_objeto')),
  destino text NOT NULL CHECK (destino IN ('identificacao', 'catalogo', 'mapa', 's3')),
  corpo jsonb NOT NULL,
  estado text NOT NULL DEFAULT 'pendente'
    CHECK (estado IN ('pendente', 'em_andamento', 'enviado')),
  tentativas int NOT NULL DEFAULT 0 CHECK (tentativas >= 0),
  disponivel_em timestamptz NOT NULL DEFAULT now(),
  criada_em timestamptz NOT NULL DEFAULT now(),
  enviada_em timestamptz,
  ultimo_erro text CHECK (length(ultimo_erro) <= 500),
  CHECK ((estado = 'enviado') = (enviada_em IS NOT NULL)),
  CHECK ((tipo = 'apagar_objeto') = (destino = 's3'))
);

CREATE INDEX saida_pendente_idx ON saida (disponivel_em) WHERE estado <> 'enviado';

-- Último resultado da identificação aplicado ao registro (E1), para a consulta do autor (C2).
CREATE TABLE resultado_identificacao (
  registro_id uuid PRIMARY KEY REFERENCES registro (id) ON DELETE CASCADE,
  resultado text NOT NULL CHECK (resultado IN ('identificado', 'nao_identificado', 'rejeitado')),
  especie_id int,
  nome_sugerido text,
  confianca numeric(5, 4) CHECK (confianca BETWEEN 0 AND 1),
  ocorrido_em timestamptz NOT NULL,
  CHECK ((resultado = 'identificado') = (especie_id IS NOT NULL))
);

-- Eventos já recebidos: o mesmo evento_id entregue de novo não tem efeito (entrega pelo menos uma vez).
CREATE TABLE evento_recebido (
  evento_id uuid PRIMARY KEY,
  tipo text NOT NULL,
  recebido_em timestamptz NOT NULL DEFAULT now()
);
