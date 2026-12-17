#!/usr/bin/env bash
# Abre a PWA num endereço HTTPS público, para testar no celular (câmera e GPS exigem HTTPS).
#
#   infra/demo/tunel.sh        # Ctrl+C fecha o túnel e volta ao endereço local
#
# Usa o túnel rápido do Cloudflare (sem conta nem domínio; o endereço muda a cada vez). ENQUANTO ELE
# RODA, QUALQUER PESSOA COM O ENDEREÇO ACESSA O APP NESTA MÁQUINA. Só o nginx da PWA fica exposto:
# banco, S3, rotas internas e os outros serviços não têm caminho por ele.
#
# O stack precisa estar de pé (infra/implantar.sh demo), e com o mesmo ambiente (DB_PORTA etc.). A captura é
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
[ -n "$pwa" ] || { echo "A PWA não está no ar. Rode antes infra/implantar.sh demo" >&2; exit 1; }
rede=$(docker inspect -f '{{range $n, $_ := .NetworkSettings.Networks}}{{$n}}{{end}}' "$pwa")

# Se a janela do terminal foi fechada, qualquer echo falha: nada aqui pode depender dele, e o túnel sai
# antes de tudo.
fechar() {
  set +e
  trap - EXIT
  trap '' INT TERM HUP PIPE
  docker rm -f "$nome" >/dev/null 2>&1
  echo "Túnel fechado. Voltando as fotos ao endereço local..." 2>/dev/null
  unset S3_ENDPOINT_PUBLICO
  recriar_captura 2>/dev/null
  echo "Pronto." 2>/dev/null
}
trap fechar EXIT
trap 'exit 130' INT TERM HUP

docker run -d --name "$nome" --network "$rede" cloudflare/cloudflared:2026.12.0 \
  tunnel --no-autoupdate --url http://pwa:8000 >/dev/null

endereco=""
for _ in $(seq 1 60); do
  endereco=$(docker logs "$nome" 2>&1 | grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' | grep -v '//api\.' | head -1 || true)
  [ -n "$endereco" ] && break
  [ "$(docker inspect -f '{{.State.Running}}' "$nome")" = true ] || break
  sleep 1
done
[ -n "$endereco" ] || { docker logs "$nome" 2>&1 | tail -20 >&2; exit 1; }

export S3_ENDPOINT_PUBLICO="$endereco"
recriar_captura

echo
echo "  $endereco"
echo
# O QR code é só comodidade: sem ele, vale o endereço acima.
(cd / && uv run --no-project --with segno python -c \
  'import sys, segno; segno.make(sys.argv[1]).terminal(compact=True)' "$endereco") || true
echo "Aberto. Ctrl+C fecha."
# Em segundo plano: com ele em primeiro, o bash só trataria o sinal depois que o container parasse.
docker wait "$nome" >/dev/null &
wait $!
