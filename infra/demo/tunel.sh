#!/usr/bin/env bash
# Abre a PWA num endereço HTTPS público, para testar no celular (câmera e GPS exigem HTTPS).
#
#   infra/demo/tunel.sh        # Ctrl+C fecha o túnel e volta ao endereço local
#
# Usa o túnel rápido do Cloudflare (sem conta nem domínio; o endereço muda a cada vez). ENQUANTO ELE
# RODA, QUALQUER PESSOA COM O ENDEREÇO ACESSA O APP NESTA MÁQUINA. Só o nginx da PWA fica exposto:
# banco, S3, rotas internas e os outros serviços não têm caminho por ele.
#
# O stack precisa estar de pé (infra/e2e/subir.sh), e com o mesmo ambiente (DB_PORTA etc.). A captura é
# recriada com o endereço do túnel, porque a assinatura da foto inclui o host. Nada vai para o .env.
set -euo pipefail

cd "$(dirname "$0")/../.."
compose=(docker compose -f docker-compose.yml -f docker-compose.local.yml --profile apps)
nome="flora-tunel-$$"

recriar_captura() {
  "${compose[@]}" up -d --no-build --pull never --no-deps --force-recreate --wait \
    captura captura-trabalhadores >/dev/null
}

pwa=$("${compose[@]}" ps -q pwa)
[ -n "$pwa" ] || { echo "A PWA não está no ar. Rode antes infra/e2e/subir.sh" >&2; exit 1; }
rede=$(docker inspect -f '{{range $n, $_ := .NetworkSettings.Networks}}{{$n}}{{end}}' "$pwa")

fechar() {
  trap - EXIT INT TERM
  echo "Fechando o túnel..."
  docker rm -f "$nome" >/dev/null 2>&1 || true
  unset S3_ENDPOINT_PUBLICO
  recriar_captura
  echo "Túnel fechado; fotos de volta ao endereço local."
}
trap fechar EXIT
trap 'exit 130' INT TERM

docker run -d --rm --name "$nome" --network "$rede" cloudflare/cloudflared:2026.11.1 \
  tunnel --no-autoupdate --url http://pwa:8000 >/dev/null

endereco=""
for _ in $(seq 1 60); do
  endereco=$(docker logs "$nome" 2>&1 | grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' | head -1 || true)
  [ -n "$endereco" ] && break
  sleep 1
done
[ -n "$endereco" ] || { docker logs "$nome" 2>&1 | tail -20 >&2; exit 1; }

export S3_ENDPOINT_PUBLICO="$endereco"
recriar_captura

echo
echo "  $endereco"
echo
uv run --with segno python -c 'import sys, segno; segno.make(sys.argv[1]).terminal(compact=True)' \
  "$endereco"
echo "Aberto. Ctrl+C fecha."
docker wait "$nome" >/dev/null
