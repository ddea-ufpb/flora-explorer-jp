#!/usr/bin/env bash
# Cópia de segurança do banco e das fotos. Para os serviços durante a cópia, para os dois baterem.
#
#   infra/copia.sh guardar                    # cria copias/<data>.tar.gz
#   infra/copia.sh restaurar copias/<arquivo> # SUBSTITUI o banco e as fotos atuais
#
# A CÓPIA TEM FOTOS E COORDENADAS EXATAS DE PESSOAS: guarde-a cifrada e nunca a ponha no repositório. Ela
# só serve com o .env da mesma instalação, que não vai junto: guarde-o à parte.
set -euo pipefail
cd "$(dirname "$0")/.."

erro() { echo "ERRO: $*" >&2; exit 1; }
[ -f .implantacao ] || erro "nada instalado nesta pasta. Rode antes infra/implantar.sh"

banco="$(infra/operar.sh ps -aq db)"
s3="$(infra/operar.sh ps -aq s3)"
[ -n "$banco" ] && [ -n "$s3" ] || erro "banco e S3 não existem. Rode antes infra/implantar.sh"
imagem="$(docker inspect -f '{{.Config.Image}}' "$banco")"
# O container de cópia usa os volumes dos dois serviços, sem precisar saber o nome deles.
ajudante=(docker run --rm -i --user 0 --network none --volumes-from "$banco" --volumes-from "$s3" --entrypoint sh "$imagem" -c)
voltar() { infra/operar.sh start >/dev/null 2>&1 || echo "Não voltou sozinho: rode infra/implantar.sh $(cat .implantacao) --sem-construir" >&2; }

case "${1:-}" in
  guardar)
    umask 077
    mkdir -p copias
    destino="copias/$(date +%Y-%m-%d-%H%M%S).tar.gz"
    trap voltar EXIT
    infra/operar.sh stop
    "${ajudante[@]}" 'tar -C / -cz var/lib/postgresql/data data' > "$destino.parcial"
    gzip -t "$destino.parcial"
    mv "$destino.parcial" "$destino"
    echo "Cópia em $destino"
    ;;
  restaurar)
    arquivo="${2:-}"
    [ -f "$arquivo" ] || erro "uso: infra/copia.sh restaurar copias/<arquivo>"
    tar -tzf "$arquivo" var/lib/postgresql/data/PG_VERSION >/dev/null || erro "o arquivo não é uma cópia deste sistema"
    echo "Isto APAGA o banco e as fotos atuais e põe no lugar $arquivo."
    read -r -p "Digite RESTAURAR para continuar: " resposta
    [ "$resposta" = RESTAURAR ] || erro "cancelado; nada mudou"
    trap voltar EXIT
    infra/operar.sh stop
    "${ajudante[@]}" 'find /var/lib/postgresql/data /data -mindepth 1 -delete && tar -C / -xz' < "$arquivo"
    echo "Restaurado."
    ;;
  *) erro "uso: infra/copia.sh guardar | restaurar copias/<arquivo>" ;;
esac
