#!/usr/bin/env bash
# Docker Compose com os arquivos do modo instalado por infra/implantar.sh (demo ou producao):
#
#   infra/operar.sh ps                        # estado de cada serviço
#   infra/operar.sh logs -f --tail 50 captura # registros (logs) de um serviço
#   infra/operar.sh restart identificacao-trabalhadores
#   infra/operar.sh stop                      # para tudo, sem apagar dados
#
# Para subir ou atualizar, use infra/implantar.sh: ele aplica as migrações e as regras de cada modo.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .implantacao ] || { echo "Nada instalado nesta pasta. Rode antes infra/implantar.sh" >&2; exit 1; }
[ $# -gt 0 ] || { sed -n '2,9s/^# \{0,1\}//p' "$0"; exit 1; }
arquivos=(-f docker-compose.yml -f docker-compose.local.yml)
[ "$(cat .implantacao)" != producao ] || arquivos+=(-f docker-compose.producao.yml)
case "$1" in
  up | create) echo "Use infra/implantar.sh $(cat .implantacao)" >&2; exit 1 ;;
  run) exec docker compose "${arquivos[@]}" --profile apps --profile tarefas "$@" ;;
  *) exec docker compose "${arquivos[@]}" --profile apps "$@" ;;
esac
