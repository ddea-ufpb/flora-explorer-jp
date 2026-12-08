-- Envio de registro pela API (C2 em CONTRATOS.md) e fila de compressão (QUESTIONARIO 3.5, 3.6).

-- Idempotência do envio offline: o aparelho gera client_uuid; reenvio do mesmo autor com o mesmo
-- valor devolve o mesmo registro (ADR-0002 de Deivily). A tabela ainda não tem dado real, então
-- a coluna nasce NOT NULL sem valor padrão.
ALTER TABLE registro ADD COLUMN client_uuid uuid NOT NULL;
ALTER TABLE registro ADD CONSTRAINT registro_autor_client_uuid_key UNIQUE (autor_id, client_uuid);

-- Precisão obrigatória e no máximo 100 m (QUESTIONARIO 3.3): a regra fica no schema, não só na API.
ALTER TABLE registro ALTER COLUMN precisao_m SET NOT NULL;
ALTER TABLE registro ADD CONSTRAINT registro_precisao_max CHECK (precisao_m <= 100);

-- GPS do EXIF a mais de 200 m da coordenada do navegador: aceito, mas marcado (QUESTIONARIO 3.2).
ALTER TABLE registro ADD COLUMN divergencia_exif boolean NOT NULL DEFAULT false;

-- Motivo da rejeição (QUESTIONARIO 4.5): existe se, e só se, o registro está rejeitado.
ALTER TABLE registro ADD COLUMN motivo text;
ALTER TABLE registro ADD CONSTRAINT registro_motivo_rejeitado
  CHECK ((status = 'rejeitado') = (motivo IS NOT NULL));

-- Fila de compressão: uma tarefa por registro, consumida pelos workers com FOR UPDATE SKIP LOCKED
-- (plano 02-02). Criada na mesma transação do registro.
CREATE TABLE fila_compressao (
  registro_id uuid PRIMARY KEY REFERENCES registro (id) ON DELETE CASCADE,
  estado text NOT NULL DEFAULT 'pendente'
    CHECK (estado IN ('pendente', 'em_andamento', 'concluida', 'falhou')),
  tentativas int NOT NULL DEFAULT 0 CHECK (tentativas >= 0),
  disponivel_em timestamptz NOT NULL DEFAULT now(),
  criada_em timestamptz NOT NULL DEFAULT now(),
  atualizada_em timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX fila_compressao_pendente_idx ON fila_compressao (disponivel_em)
  WHERE estado = 'pendente';
