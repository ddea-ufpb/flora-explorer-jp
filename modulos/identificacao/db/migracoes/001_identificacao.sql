-- Resultado de uma consulta ao identificador para um registro (1 registro -> N identificações).
-- registro_id (captura) e especie_id (catalogo) são ligações lógicas com outros módulos.
CREATE TABLE identificacao (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  registro_id uuid NOT NULL,
  provedor text NOT NULL CHECK (provedor ~ '^[a-z0-9_]{2,32}$'),
  especie_id int,
  nome_sugerido text,
  confianca numeric(5, 4) NOT NULL CHECK (confianca BETWEEN 0 AND 1),
  limiar numeric(5, 4) NOT NULL CHECK (limiar BETWEEN 0 AND 1),
  resultado text NOT NULL CHECK (resultado IN ('identificado', 'nao_identificado')),
  -- Resposta bruta do provedor, guardada como evidência.
  evidencia jsonb NOT NULL,
  criado_em timestamptz NOT NULL DEFAULT now(),
  -- Regra central: só é "identificado" com espécie e confiança no limiar ou acima.
  -- Abaixo do limiar o registro continua valendo como ocorrência, mas não identificado.
  CHECK ((resultado = 'identificado') = (especie_id IS NOT NULL AND confianca >= limiar))
);

CREATE INDEX identificacao_registro_idx ON identificacao (registro_id);
