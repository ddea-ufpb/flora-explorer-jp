#!/usr/bin/env bash
# Instala ou atualiza o Flora Explorer JP nesta máquina. Só precisa do Docker (e do bash: no Windows,
# use o Git Bash ou o WSL). Guia completo: README.md
#
#   infra/implantar.sh demo         # apresentação: http://127.0.0.1:8080, com dados de demonstração
#   infra/implantar.sh producao     # servidor: HTTPS no DOMINIO do .env, sem dado sintético
#
#   --sem-construir   usa as imagens que já estão na máquina (subir de novo sem internet)
#   --sem-dados       na demo, não envia os dados de demonstração
#
# Pode ser repetido: não apaga dados, e só cria o .env se ele não existir.
set -euo pipefail
cd "$(dirname "$0")/.."

erro() { echo "ERRO: $*" >&2; exit 1; }

modo="${1:-}"
[ $# -gt 0 ] && shift
construir=1 dados=1
for opcao in "$@"; do
  case "$opcao" in
    --sem-construir) construir="" ;;
    --sem-dados) dados="" ;;
    *) erro "opção desconhecida: $opcao" ;;
  esac
done
case "$modo" in
  demo | producao) ;;
  *) erro "uso: infra/implantar.sh demo|producao [--sem-construir] [--sem-dados]" ;;
esac

docker info >/dev/null 2>&1 || erro "o Docker não responde. Abra o Docker Desktop (ou inicie o serviço)."
versao="$(docker compose version --short 2>/dev/null | sed 's/^v//')"
[ "$(printf '2.24.4\n%s\n' "$versao" | sort -V | head -1)" = 2.24.4 ] || erro "atualize o Docker Compose para 2.24.4 ou mais novo (versão atual: ${versao:-nenhuma})."

if [ ! -f .env ]; then
  command -v openssl >/dev/null || erro "instale o openssl: ele gera as senhas do .env"
  (
    umask 077
    while IFS= read -r linha || [ -n "$linha" ]; do
      linha="${linha%$'\r'}"
      case "$linha" in
        *=troque-me*) echo "${linha%%=*}=$(openssl rand -hex 32)" ;;
        *) echo "$linha" ;;
      esac
    done < .env.example > .env.novo
  )
  mv .env.novo .env
  echo ".env criado com senhas aleatórias. Guarde uma cópia: o banco só abre com elas."
fi

# Valor de uma variável: o ambiente vence o .env, como no Compose. Nunca imprima o resultado.
valor() {
  if [ -n "${!1+x}" ]; then printf '%s' "${!1}"; return; fi
  sed -n "s/^$1=//p" .env | tail -1 | tr -d '\r' | sed -E "s/^([\"'])(.*)\1\$/\2/; s/[[:space:]]+\$//"
}

if grep -qE '^[A-Z0-9_]+=.?troque-me' .env; then erro "o .env ainda tem valores troque-me. Troque-os por senhas próprias."; fi

chave="$(valor PLANTNET_CHAVE)" url="$(valor PLANTNET_URL)"
# Só a chave no .env deixaria o Compose no identificador falso, que responde sempre a mesma planta.
if [ -n "$chave" ] && [ -z "$url" ]; then
  url=https://my-api.plantnet.org
  export PLANTNET_URL="$url"
fi
case "$url" in
  *my-api.plantnet.org/?*) erro "PLANTNET_URL deve ser só https://my-api.plantnet.org: o app completa o caminho." ;;
  *my-api.plantnet.org*) [ -n "$chave" ] || erro "falta PLANTNET_CHAVE no .env" ;;
esac

arquivos=(-f docker-compose.yml -f docker-compose.local.yml)
if [ "$modo" = producao ]; then
  dominio="$(valor DOMINIO)"
  [ -n "$dominio" ] || erro "defina DOMINIO no .env, só o nome. Exemplo: flora.exemplo.org"
  case "$dominio" in *[!A-Za-z0-9.-]*) erro "DOMINIO é só o nome, sem https://, porta nem barra." ;; esac
  [ -n "$chave" ] || erro "falta PLANTNET_CHAVE no .env: a produção não usa o identificador falso."
  export AMBIENTE=producao
  arquivos+=(-f docker-compose.producao.yml)
  endereco="https://$dominio"
else
  [ "$(valor AMBIENTE)" != producao ] || erro "o .env diz AMBIENTE=producao. Aqui só cabe: infra/implantar.sh producao"
  export ATRASO_PUBLICACAO_H=0 # um registro feito na apresentação entra no mapa na hora
  porta="$(valor PORTA_PWA)"
  endereco="http://127.0.0.1:${porta:-8080}"
fi
compose=(docker compose "${arquivos[@]}" --profile apps)
tarefa=("${compose[@]}" --profile tarefas run --rm -T --no-deps)

# Um modo não pode subir sobre o banco do outro: produção herdaria dado sintético, e a demo publicaria na
# hora os registros de pessoas reais. O modo fica anotado em .implantacao, que infra/operar.sh também lê.
if [ -f .implantacao ]; then
  anterior="$(cat .implantacao)"
  [ "$anterior" = "$modo" ] || erro "esta pasta já foi instalada como '$anterior'. Use outra cópia do repositório."
elif [ "$modo" = producao ]; then
  projeto="$("${compose[@]}" config | sed -n 's/^name: //p' | head -1)"
  [ -z "$(docker volume ls -q --filter "label=com.docker.compose.project=$projeto" --filter "label=com.docker.compose.volume=dados_db")" ] ||
    erro "já existe um banco desta pasta, de outro uso. Para a produção, use outra cópia do repositório."
fi
echo "$modo" > .implantacao

if [ -n "$construir" ]; then
  echo "Construindo as imagens (a primeira vez baixa tudo e demora)..."
  "${compose[@]}" build
fi
subir=(up -d --no-build --pull missing --wait --wait-timeout 300)

"${compose[@]}" "${subir[@]}" db s3 || erro "banco ou S3 não subiram. Porta ocupada? Troque DB_PORTA ou S3_PORTA no .env."
"${tarefa[@]}" preparar-banco
"${compose[@]}" "${subir[@]}" || erro "os apps não subiram. Veja: infra/operar.sh logs --tail 50"
# O Docker Desktop pode não publicar uma porta ocupada no Windows e mesmo assim dizer que deu certo.
conferir_porta() {
  [ -n "$("${compose[@]}" port "$1" "$2" 2>/dev/null | grep -v ':0$' || true)" ] || erro "a porta $3 não abriu: outro programa a está usando. $4"
}
if [ "$modo" = producao ]; then
  for p in 80 443; do conferir_porta caddy "$p" "$p" "Libere-a e rode de novo."; done
else
  conferir_porta pwa 8000 "${porta:-8080}" "Troque PORTA_PWA no .env e rode de novo."
fi
if [ "$modo" = demo ] && [ -n "$dados" ]; then
  DEMO_CARGA_SINTETICA=1 "${tarefa[@]}" carga-demo
fi

echo
echo "No ar: $endereco"
case "$url" in
  *my-api.plantnet.org*) echo "Identificação: Pl@ntNet real (cota de 500 por dia)." ;;
  *) echo "Identificação: FALSA, sempre a mesma resposta. Para a real, ponha PLANTNET_CHAVE no .env e rode de novo." ;;
esac
