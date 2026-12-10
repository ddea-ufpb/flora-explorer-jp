"""Respostas no formato do Pl@ntNet v2 (`POST /v2/identify/{projeto}`) para os duplos (4.6).

SINTÉTICAS: a estrutura segue a resposta real (query, bestMatch, results[].score,
results[].species.scientificNameWithoutAuthor, gbif, images, remainingIdentificationRequests), mas
os valores foram escritos à mão. Valem até as respostas reais do gabarito serem gravadas com
`gabarito/gravar_respostas.py` (precisa da chave da conta, QUESTIONARIO 4.1).

Cenários: alta, baixa, sinonimo, fora (fora do catálogo da PB), sem_planta (404), cota (429),
erro (500).
"""

import copy


def _resultado(nome: str, autor: str, familia: str, score: float, comuns: list[str], gbif: int):
    genero = nome.split()[0]
    return {
        "score": score,
        "species": {
            "scientificNameWithoutAuthor": nome,
            "scientificNameAuthorship": autor,
            "scientificName": f"{nome} {autor}",
            "genus": {
                "scientificNameWithoutAuthor": genero,
                "scientificNameAuthorship": "",
                "scientificName": genero,
            },
            "family": {
                "scientificNameWithoutAuthor": familia,
                "scientificNameAuthorship": "",
                "scientificName": familia,
            },
            "commonNames": comuns,
        },
        "gbif": {"id": str(gbif)},
        "powo": {"id": f"{gbif}-1"},
        # Imagens de referência: nunca guardadas nem exibidas (QUESTIONARIO 4.4).
        "images": [
            {
                "organ": "flower",
                "author": "autor sintético",
                "license": "cc-by-sa",
                "date": {"timestamp": 1700000000000, "string": "November 14, 2023"},
                "url": {
                    "o": f"https://bs.plantnet.org/image/o/sintetica-{gbif}",
                    "m": f"https://bs.plantnet.org/image/m/sintetica-{gbif}",
                    "s": f"https://bs.plantnet.org/image/s/sintetica-{gbif}",
                },
                "citation": "autor sintético / Pl@ntNet, cc-by-sa",
            }
        ],
    }


def _resposta(*resultados) -> dict:
    melhor = resultados[0]["species"]["scientificName"] if resultados else ""
    return {
        "query": {
            "project": "all",
            "images": ["sintetica"],
            "organs": ["auto"],
            "includeRelatedImages": False,
            "noReject": False,
        },
        "predictedOrgans": [{"image": "sintetica", "filename": "foto.jpg", "organ": "flower"}],
        "language": "en",
        "preferedReferential": "k-world-flora",
        "bestMatch": melhor,
        "results": list(resultados),
        "version": "sintetica",
        "remainingIdentificationRequests": 487,
    }


_OPUNTIA = _resultado(
    "Opuntia dillenii", "(Ker Gawl.) Haw.", "Cactaceae", 0.87, ["Erect prickly pear"], 3084042
)
_IPOMOEA = _resultado(
    "Ipomoea imperati", "(Vahl) Griseb.", "Convolvulaceae", 0.31, ["Beach morning-glory"], 2928744
)
_CAESALPINIA = _resultado("Caesalpinia echinata", "Lam.", "Fabaceae", 0.82, ["Brazilwood"], 2952869)
_ELAEIS = _resultado("Elaeis guineensis", "Jacq.", "Arecaceae", 0.91, ["Oil palm"], 2731882)

CENARIOS: dict[str, tuple[int, dict]] = {
    "alta": (
        200,
        _resposta(
            _OPUNTIA, _resultado("Opuntia stricta", "(Haw.) Haw.", "Cactaceae", 0.05, [], 3084043)
        ),
    ),
    "baixa": (
        200,
        _resposta(
            _IPOMOEA,
            _resultado("Ipomoea pes-caprae", "(L.) R.Br.", "Convolvulaceae", 0.22, [], 2928745),
        ),
    ),
    "sinonimo": (200, _resposta(_CAESALPINIA)),
    "fora": (200, _resposta(_ELAEIS)),
    "sem_planta": (404, {"statusCode": 404, "error": "Not Found", "message": "Species not found"}),
    "cota": (429, {"statusCode": 429, "error": "Too Many Requests", "message": "Quota exceeded"}),
    "erro": (500, {"statusCode": 500, "error": "Internal Server Error", "message": "erro"}),
}


def cenario(nome: str) -> tuple[int, dict]:
    """(status, corpo) do cenário; cópia, para o chamador poder mexer à vontade."""
    status, corpo = CENARIOS[nome]
    return status, copy.deepcopy(corpo)
