#!/usr/bin/env bash
# Sobe o fluxo inteiro no Docker Compose a partir do código local (docker-compose.local.yml):
# banco e S3, migrações e seeds (no host, pela DB_PORTA), depois os apps com build.
#
#   infra/e2e/subir.sh            # sobe ou atualiza
#   infra/e2e/subir.sh --limpar   # antes, derruba ESTE projeto do Compose e apaga os volumes dele
#
# Depois: uv run python infra/e2e/fluxo.py
set -euo pipefail

cd "$(dirname "$0")/../.."
compose=(docker compose -f docker-compose.yml -f docker-compose.local.yml)

if [[ "${1:-}" == "--limpar" ]]; then
  # `down` age só no projeto deste diretório; containers de outros projetos não são tocados.
  "${compose[@]}" --profile apps down -v --remove-orphans
fi

"${compose[@]}" up -d db s3 --wait
uv run python infra/db/migrar.py
uv run python infra/db/carregar_seeds.py
"${compose[@]}" --profile apps up -d --build --wait
"${compose[@]}" --profile apps ps --format 'table {{.Service}}\t{{.Status}}'
