"""Carga sintética da demo e do baseline (QUESTIONARIO-FASE3 3.4 e 5.1).

O k ≥ 3 esconde qualquer célula com menos de três autores, e o grupo tem dois integrantes. Este
script simula os autores que faltam, pelos contratos de sempre: manda E1 com `sintetico: true` ao
POST /eventos do catálogo e do mapa e apaga mandando o E3 de cada registro. As telas mostram "inclui
dados de demonstração" enquanto houver registro sintético.

`infra/implantar.sh demo` já roda este script, dentro do Compose. Uso direto, com o stack de pé:
  DEMO_CARGA_SINTETICA=1 uv run --package flora-captura python infra/demo/carga.py
  DEMO_CARGA_SINTETICA=1 uv run --package flora-captura python infra/demo/carga.py --apagar

Sem DEMO_CARGA_SINTETICA=1, ou com AMBIENTE=producao, ele recusa e não envia nada.

Os ids saem de --volume e --rodada: repetir a mesma rodada não duplica, e --apagar só precisa dos
mesmos dois valores. Rodada apagada não volta (a lápide do E3 não tem prazo): para recarregar, use
outro número em --rodada.
"""

import argparse
import os
import random
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[2]
ESPACO = uuid.UUID("5b0f6c52-6f0e-4c0e-9f63-3d0c3a1f7a10")
E1, E3 = "identificacao.concluida", "registro.apagado"
CAPTURA_BASE = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)  # bem além do atraso de publicação
OCORRIDO_E1 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
SEM_ESPECIE = 0.15  # fração de plantas não identificadas


@dataclass(frozen=True)
class Volume:
    celulas: int  # com 3 ou mais autores: aparecem no mapa
    escondidas: int  # com 1 ou 2 autores: o k as esconde
    registros: int  # por célula visível
    autores: int


VOLUMES = {"demo": Volume(24, 8, 9, 12), "baseline": Volume(300, 30, 20, 200)}


class Recusado(Exception):
    pass


def ler_env() -> dict[str, str]:
    valores: dict[str, str] = {}
    caminho = RAIZ / ".env"
    if caminho.exists():
        for linha in caminho.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                chave, valor = linha.split("=", 1)
                valores[chave.strip()] = valor.strip().strip("'\"")
    return {**valores, **os.environ}


def exigir_permissao(env: dict[str, str]) -> None:
    if env.get("AMBIENTE", "").strip().lower() in {"producao", "produção", "production"}:
        raise Recusado("AMBIENTE=producao: dado sintético nunca entra em produção")
    # Só do ambiente do processo: no .env, a permissão valeria para sempre.
    if os.environ.get("DEMO_CARGA_SINTETICA") != "1":
        raise Recusado("defina DEMO_CARGA_SINTETICA=1 para enviar dados sintéticos")


def enderecos(env: dict[str, str]) -> dict[str, str]:
    if os.environ.get("CARGA_NO_COMPOSE") == "1":  # serviço carga-demo do docker-compose.yml
        return {"catalogo": "http://catalogo:8000", "mapa": "http://mapa:8000"}
    return {
        "catalogo": f"http://127.0.0.1:{env.get('PORTA_CATALOGO') or '8003'}",
        "mapa": f"http://127.0.0.1:{env.get('PORTA_MAPA') or '8004'}",
    }


def autor_id(volume: str, rodada: int, i: int) -> uuid.UUID:
    return uuid.uuid5(ESPACO, f"{volume}:{rodada}:autor:{i}")


def locais(mapa: str) -> tuple[list[str], list[int]]:
    """Células de João Pessoa e espécies do catálogo com ocorrência real no GBIF (C11)."""
    resposta = httpx.get(f"{mapa}/mapa/referencia", timeout=30)
    resposta.raise_for_status()
    feicoes = resposta.json()["features"]
    feicoes.sort(key=lambda f: (-f["properties"]["registros"], f["id"]))
    especies = {
        e["especie_id"] for f in feicoes for e in f["properties"]["lista"] if e["especie_id"]
    }
    return [f["id"] for f in feicoes], sorted(especies)


def montar(
    nome: str, rodada: int, celulas: list[str], especies: list[int]
) -> list[tuple[uuid.UUID, dict]]:
    """Pares (registro_id, E1), sempre iguais para o mesmo volume e a mesma rodada."""
    v = VOLUMES[nome]
    if len(celulas) < v.celulas + v.escondidas:
        raise Recusado(f"a referência tem só {len(celulas)} células")
    sorteio = random.Random(f"{nome}:{rodada}")
    comuns = sorteio.sample(especies, min(60, len(especies)))
    eventos = []
    for c, celula in enumerate(celulas[: v.celulas + v.escondidas]):
        visivel = c < v.celulas
        quantos = v.registros if visivel else 1 + c % 2
        da_celula = sorteio.sample(range(v.autores), max(3, v.autores // 3))
        for r in range(quantos):
            registro = uuid.uuid5(ESPACO, f"{nome}:{rodada}:registro:{c}:{r}")
            # Os três primeiros são de autores diferentes: a célula visível sempre passa no k.
            autor = da_celula[r] if r < 3 else sorteio.choice(da_celula)
            identificado = sorteio.random() >= SEM_ESPECIE
            capturado = CAPTURA_BASE + timedelta(minutes=sorteio.randrange(10 * 24 * 60))
            dados = {
                "registro_id": str(registro),
                "autor_id": str(autor_id(nome, rodada, autor)),
                "celula_publica": celula,
                "capturado_em": capturado.isoformat(),
                "resultado": "identificado" if identificado else "nao_identificado",
                "especie_id": sorteio.choice(comuns) if identificado else None,
                "nome_sugerido": None,
                "confianca": 0.9 if identificado else 0.4,
                "limiar": 0.75,
                "motivo": None,
                "sintetico": True,
            }
            eventos.append((registro, envelope(E1, registro, OCORRIDO_E1, dados)))
    return eventos


def envelope(tipo: str, registro: uuid.UUID, ocorrido_em: datetime, dados: dict) -> dict:
    return {
        "evento_id": str(uuid.uuid5(registro, tipo)),
        "tipo": tipo,
        "ocorrido_em": ocorrido_em.isoformat(),
        "dados": dados,
    }


def remocao(registro: uuid.UUID, autor: str) -> dict:
    dados = {"registro_id": str(registro), "autor_id": autor}
    return envelope(E3, registro, datetime.now(UTC), dados)


def enviar(eventos: list[dict], destinos: dict[str, str], token: str) -> None:
    cabecalhos = {"Authorization": f"Bearer {token}"}
    with httpx.Client(timeout=30, headers=cabecalhos) as http, ThreadPoolExecutor(8) as executor:

        def um(item: tuple[str, dict]) -> None:
            http.post(f"{item[0]}/eventos", json=item[1]).raise_for_status()

        # Consome o iterador: o primeiro erro aparece e interrompe.
        for _ in executor.map(um, [(url, e) for url in destinos.values() for e in eventos]):
            pass


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description="Carga sintética da demo e do baseline")
    args.add_argument("--volume", choices=VOLUMES, default="demo")
    args.add_argument("--rodada", type=int, default=1)
    args.add_argument("--apagar", action="store_true", help="manda o E3 de cada registro")
    opcoes = args.parse_args(argv)
    env = ler_env()
    try:
        exigir_permissao(env)
        destinos = enderecos(env)
        carga = montar(opcoes.volume, opcoes.rodada, *locais(destinos["mapa"]))
    except Recusado as erro:
        print(f"RECUSADO: {erro}", file=sys.stderr)
        return 1
    if opcoes.apagar:
        eventos = [remocao(registro, e1["dados"]["autor_id"]) for registro, e1 in carga]
    else:
        eventos = [e1 for _, e1 in carga]
    enviar(eventos, destinos, env["INTERNO_TOKEN"])
    v = VOLUMES[opcoes.volume]
    feito = "remoções enviadas" if opcoes.apagar else "registros sintéticos enviados"
    print(f"{len(eventos)} {feito} ao catálogo e ao mapa ({opcoes.volume}, rodada {opcoes.rodada})")
    if not opcoes.apagar:
        print(f"o mapa deve mostrar {v.celulas} células e esconder {v.escondidas}, abaixo do k")
        print(f"para apagar: --apagar --volume {opcoes.volume} --rodada {opcoes.rodada}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
