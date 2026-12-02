#!/bin/bash
# Cria extensões, um schema e um papel de login por módulo.
# Roda no init do container (depois do 10_postgis.sh da imagem) e no CI.
# Senhas vêm do ambiente: DB_SENHA_CAPTURA, DB_SENHA_IDENTIFICACAO, DB_SENHA_CATALOGO, DB_SENHA_MAPA.
set -euo pipefail

psql -v ON_ERROR_STOP=1 \
  --username "${POSTGRES_USER:-postgres}" --dbname "${POSTGRES_DB:-flora}" \
  -v senha_captura="${DB_SENHA_CAPTURA:?}" \
  -v senha_identificacao="${DB_SENHA_IDENTIFICACAO:?}" \
  -v senha_catalogo="${DB_SENHA_CATALOGO:?}" \
  -v senha_mapa="${DB_SENHA_MAPA:?}" <<'EOSQL'
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;

CREATE ROLE captura_app LOGIN PASSWORD :'senha_captura';
CREATE ROLE identificacao_app LOGIN PASSWORD :'senha_identificacao';
CREATE ROLE catalogo_app LOGIN PASSWORD :'senha_catalogo';
CREATE ROLE mapa_app LOGIN PASSWORD :'senha_mapa';

CREATE SCHEMA captura AUTHORIZATION captura_app;
CREATE SCHEMA identificacao AUTHORIZATION identificacao_app;
CREATE SCHEMA catalogo AUTHORIZATION catalogo_app;
CREATE SCHEMA mapa AUTHORIZATION mapa_app;

REVOKE ALL ON SCHEMA captura, identificacao, catalogo, mapa FROM PUBLIC;

ALTER ROLE captura_app SET search_path = captura, public;
ALTER ROLE identificacao_app SET search_path = identificacao, public;
ALTER ROLE catalogo_app SET search_path = catalogo, public;
ALTER ROLE mapa_app SET search_path = mapa, public;
EOSQL
