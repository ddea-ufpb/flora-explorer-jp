-- Ajustes da revisão do 02-03.

-- Palpite do provedor guardado assim que chega: se a resolução (C5/C6) ou a conclusão falhar, a
-- nova tentativa só resolve de novo, sem outra chamada ao provedor (cota) nem outro download.
-- {nome, confianca, bruta, provedor}; apagado com a tarefa.
ALTER TABLE tarefa ADD COLUMN palpite jsonb;

-- Registros apagados (E3). Só o identificador, sem dado do autor: um C4 que chega depois do E3
-- (a saída da captura não garante ordem) não recria a tarefa.
CREATE TABLE registro_apagado (
  registro_id uuid PRIMARY KEY,
  apagado_em timestamptz NOT NULL DEFAULT now()
);
