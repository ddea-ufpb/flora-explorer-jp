"""Grava as respostas reais do Pl@ntNet para as fotos do gabarito (QUESTIONARIO 4.2, 4.6).

Uso (na raiz do repositório, com PLANTNET_CHAVE no ambiente ou no .env):
    uv run --package flora-identificacao python modulos/identificacao/gabarito/gravar_respostas.py

Para cada linha de `fotos.jsonl`, baixa a foto em tamanho `medium`, envia ao Pl@ntNet e grava
`respostas/<id>.json` com {id, status, resposta}, sem as imagens de referência (4.4). O que já foi
gravado não é refeito, então dá para rodar de novo depois de um 429. No máximo 5 chamadas ao mesmo
tempo. Gasta uma identificação da cota por foto (40 no total).

Não roda no CI: precisa da chave da conta, que só o responsável tem (4.1). Sem chave, sai com 2.
"""

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

import httpx

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
SIMULTANEAS = 5


def _chave() -> str | None:
    if os.environ.get("PLANTNET_CHAVE"):
        return os.environ["PLANTNET_CHAVE"]
    env = RAIZ / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            if linha.startswith("PLANTNET_CHAVE="):
                return linha.split("=", 1)[1].strip().strip("'\"") or None
    return None


def _sem_imagens(corpo):
    if isinstance(corpo, dict) and isinstance(corpo.get("results"), list):
        corpo = {
            **corpo,
            "results": [{k: v for k, v in r.items() if k != "images"} for r in corpo["results"]],
        }
    return corpo


async def _gravar(http, foto, chave, url_api, destino: Path, semaforo) -> str:
    arquivo = destino / f"{foto['id']}.json"
    if arquivo.exists():
        return "já gravada"
    async with semaforo:
        url_foto = foto["foto_url"].replace("/original.", "/medium.")
        imagem = await http.get(url_foto, follow_redirects=True)
        imagem.raise_for_status()
        resposta = await http.post(
            url_api,
            params={"api-key": chave, "include-related-images": "false"},
            files={"images": (f"{foto['id']}.jpg", imagem.content, "image/jpeg")},
            data={"organs": "auto"},
            timeout=30,
        )
    if resposta.status_code == 429:
        return "429 (cota): rode de novo depois da 00:00 UTC"
    if resposta.status_code not in (200, 404):
        return f"HTTP {resposta.status_code}: não gravada"
    registro = {
        "id": foto["id"],
        "status": resposta.status_code,
        "resposta": _sem_imagens(resposta.json()),
    }
    arquivo.write_text(json.dumps(registro, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return f"gravada ({resposta.status_code})"


async def _principal(opcoes, chave: str) -> int:
    fotos = [json.loads(linha) for linha in opcoes.fotos.read_text().splitlines() if linha.strip()]
    opcoes.respostas.mkdir(parents=True, exist_ok=True)
    url_api = f"{opcoes.url.rstrip('/')}/v2/identify/all"
    semaforo = asyncio.Semaphore(SIMULTANEAS)
    async with httpx.AsyncClient(timeout=30) as http:
        resultados = await asyncio.gather(
            *(_gravar(http, f, chave, url_api, opcoes.respostas, semaforo) for f in fotos),
            return_exceptions=True,
        )
    falhas = 0
    for foto, resultado in zip(fotos, resultados, strict=True):
        if isinstance(resultado, Exception):
            falhas += 1
            resultado = f"erro: {type(resultado).__name__}"
        print(f"{foto['id']}: {resultado}")
    return 1 if falhas else 0


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--fotos", type=Path, default=AQUI / "fotos.jsonl")
    args.add_argument("--respostas", type=Path, default=AQUI / "respostas")
    args.add_argument(
        "--url", default=os.environ.get("PLANTNET_URL", "https://my-api.plantnet.org")
    )
    opcoes = args.parse_args(argv)
    chave = _chave()
    if not chave:
        print(
            "PLANTNET_CHAVE não definida. Ponha a chave da conta do Pl@ntNet no .env (nunca no"
            " repositório) e rode de novo.",
            file=sys.stderr,
        )
        return 2
    return asyncio.run(_principal(opcoes, chave))


if __name__ == "__main__":
    sys.exit(main())
