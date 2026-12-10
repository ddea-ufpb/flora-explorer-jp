"""Calibra o limiar de confiança com as respostas gravadas do gabarito (QUESTIONARIO 4.2).

Uso: uv run python modulos/identificacao/gabarito/calibrar.py [--respostas DIR] [--fotos ARQ]

Para cada limiar de 0,30 a 0,90 (passo 0,05), considera identificada a foto cujo melhor resultado
tem score ≥ limiar e mede:
- precisão: fração dos identificados em que o binômio do Pl@ntNet é a espécie do gabarito;
- cobertura: fração das fotos com resposta que foram identificadas.

Escolhe o menor limiar com precisão ≥ 90% (dizer a espécie errada com segurança é pior do que não
dizer). Aproximação declarada: aqui não há resolução pelo catálogo (C5/C6), então um nome fora do
catálogo com score alto conta como identificado; no sistema ele seria `nao_identificado`.
"""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PRECISAO_MINIMA = Decimal("0.90")
LIMIARES = [Decimal("0.30") + Decimal("0.05") * i for i in range(13)]


def binomio(nome: str | None) -> str:
    return " ".join((nome or "").lower().split()[:2])


def _melhor(registro: dict) -> tuple[str | None, Decimal]:
    if registro.get("status") != 200:
        return None, Decimal(0)
    resultados = (registro.get("resposta") or {}).get("results") or []
    if not resultados:
        return None, Decimal(0)
    nome = (resultados[0].get("species") or {}).get("scientificNameWithoutAuthor")
    return nome, Decimal(str(resultados[0].get("score") or 0))


def tabela(fotos: list[dict], respostas: dict[str, dict]):
    """[(limiar, identificadas, certas, precisão | None, cobertura)] e o limiar escolhido."""
    casos = []
    for foto in fotos:
        if foto["id"] in respostas:
            nome, score = _melhor(respostas[foto["id"]])
            casos.append((score, nome is not None and binomio(nome) == binomio(foto["especie"])))
    linhas = []
    escolhido = None
    for limiar in LIMIARES:
        identificadas = [certa for score, certa in casos if score >= limiar]
        certas = sum(identificadas)
        precisao = Decimal(certas) / len(identificadas) if identificadas else None
        cobertura = Decimal(len(identificadas)) / len(casos) if casos else Decimal(0)
        linhas.append((limiar, len(identificadas), certas, precisao, cobertura))
        if escolhido is None and precisao is not None and precisao >= PRECISAO_MINIMA:
            escolhido = limiar
    return linhas, escolhido, len(casos)


def main(argv: list[str] | None = None) -> int:
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--fotos", type=Path, default=AQUI / "fotos.jsonl")
    args.add_argument("--respostas", type=Path, default=AQUI / "respostas")
    opcoes = args.parse_args(argv)

    fotos = [json.loads(linha) for linha in opcoes.fotos.read_text().splitlines() if linha.strip()]
    respostas = {}
    for arquivo in sorted(opcoes.respostas.glob("*.json")):
        registro = json.loads(arquivo.read_text(encoding="utf-8"))
        respostas[registro["id"]] = registro
    linhas, escolhido, total = tabela(fotos, respostas)
    if not total:
        print("Nenhuma resposta gravada: rode gravar_respostas.py primeiro.", file=sys.stderr)
        return 1

    print(f"{total} fotos com resposta (de {len(fotos)} no gabarito)")
    print("limiar  identificadas  certas  precisão  cobertura")
    for limiar, ident, certas, precisao, cobertura in linhas:
        texto = f"{precisao:.0%}" if precisao is not None else "  —"
        print(f"  {limiar:.2f}  {ident:13d}  {certas:6d}  {texto:>8}  {cobertura:9.0%}")
    if escolhido is None:
        print("Nenhum limiar chega a 90% de precisão; mantenha 0,50 e reveja o gabarito.")
    else:
        print(f"Limiar escolhido: {escolhido:.2f} (menor com precisão ≥ 90%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
