#!/bin/sh
# Sobe o SeaweedFS (servidor S3 das fotos; QUESTIONARIO 3.4, com SeaweedFS no lugar do MinIO, cujas
# imagens oficiais deixaram de ser públicas). Gera a configuração S3 a partir do ambiente, para
# que nenhuma chave fique em arquivo versionado.
#
# O bucket das fotos é criado aqui mesmo, depois que o servidor responde (idempotente), pelo shell
# administrativo que fala com o master local; a porta 9333 não é publicada.
#
# Uma identidade só, a da captura, restrita ao bucket das fotos. Sem identidade "anonymous":
# leitura sem assinatura é recusada (bucket privado, ADR-0006).
set -eu

: "${S3_ACESSO_CAPTURA:?defina S3_ACESSO_CAPTURA}"
: "${S3_SEGREDO_CAPTURA:?defina S3_SEGREDO_CAPTURA}"
: "${FOTOS_BUCKET:?defina FOTOS_BUCKET}"

# Os valores vão direto para o JSON: aspas, barra invertida e controle quebrariam o arquivo.
for valor in "$S3_ACESSO_CAPTURA" "$S3_SEGREDO_CAPTURA" "$FOTOS_BUCKET"; do
  if printf '%s' "$valor" | grep -q '["\\[:cntrl:]]'; then
    echo "S3_ACESSO_CAPTURA, S3_SEGREDO_CAPTURA e FOTOS_BUCKET não podem ter aspas," \
      "barra invertida nem caractere de controle" >&2
    exit 1
  fi
done

rm -f /tmp/pronto
umask 077
cat > /tmp/s3.json <<JSON
{
  "identities": [
    {
      "name": "captura",
      "credentials": [{"accessKey": "${S3_ACESSO_CAPTURA}", "secretKey": "${S3_SEGREDO_CAPTURA}"}],
      "actions": ["Read:${FOTOS_BUCKET}", "Write:${FOTOS_BUCKET}", "List:${FOTOS_BUCKET}", "Tagging:${FOTOS_BUCKET}"]
    }
  ]
}
JSON

# Só o S3 (8333) escuta fora do container. Master (9333), volume (8080), filer (8888) e as portas
# gRPC ficam no loopback: na rede do Compose, os outros serviços não falam com eles sem assinatura.
# A API IAM embutida no S3 fica desligada: as identidades vêm só deste arquivo.
mkdir -p /data
weed server -dir=/data -ip=127.0.0.1 -ip.bind=127.0.0.1 -volume.max=8 \
  -s3 -s3.port=8333 -s3.ip.bind=0.0.0.0 -s3.iam=false -s3.config=/tmp/s3.json &
SERVIDOR=$!
trap 'kill -TERM "$SERVIDOR" 2>/dev/null' TERM INT

# Tenta criar o bucket até o filer responder. "created bucket" ou "already exists" encerram.
pronto=""
for _ in $(seq 1 90); do
  saida=$(echo "s3.bucket.create -name ${FOTOS_BUCKET}" \
    | timeout 10 weed shell -master=127.0.0.1:9333 2>&1 || true)
  case "$saida" in
    *"created bucket ${FOTOS_BUCKET}"*) echo "bucket ${FOTOS_BUCKET} criado"; pronto=1; break ;;
    *"${FOTOS_BUCKET} already exists"*) echo "bucket ${FOTOS_BUCKET} já existe"; pronto=1; break ;;
  esac
  sleep 1
done
[ -n "$pronto" ] || { echo "SeaweedFS não criou o bucket: $saida" >&2; kill "$SERVIDOR"; exit 1; }

# Reserva volumes para as fotos. O filer cria volumes de metadados (_meta) aos pares, e num stack que
# passa alguns minutos sem receber foto eles chegavam a ocupar todos os de -volume.max: daí em diante
# todo envio falhava ("No writable volumes"). Só na primeira vez: depois os arquivos já existem.
if ! ls "/data/${FOTOS_BUCKET}"_*.dat >/dev/null 2>&1; then
  # O volume server pode se registrar no master depois de o filer responder, e o master segura o
  # pedido até lá: prazo longo, e confere os arquivos antes de repetir, para não reservar em dobro.
  reservado=""
  for _ in $(seq 1 15); do
    reserva=$(curl -s -m 40 "http://127.0.0.1:9333/vol/grow?collection=${FOTOS_BUCKET}&count=2" || true)
    case "$reserva" in
      *'"count":2'*) echo "volumes reservados para ${FOTOS_BUCKET}"; reservado=1; break ;;
    esac
    if ls "/data/${FOTOS_BUCKET}"_*.dat >/dev/null 2>&1; then reservado=1; break; fi
    sleep 1
  done
  [ -n "$reservado" ] || {
    echo "SeaweedFS não reservou volumes para as fotos: $reserva" >&2; kill "$SERVIDOR"; exit 1; }
fi

# Marca de pronto para o healthcheck: servidor no ar, bucket criado e espaço para as fotos.
touch /tmp/pronto

wait "$SERVIDOR"
