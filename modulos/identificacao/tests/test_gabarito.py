"""AC-6: scripts do gabarito (gravar sem chave recusa; calibrar escolhe o limiar)."""

import json
import os
import subprocess
import sys
from pathlib import Path

GABARITO = Path(__file__).resolve().parents[1] / "gabarito"


def test_gravar_respostas_sem_chave_sai_com_codigo_2(tmp_path) -> None:
    env = {k: v for k, v in os.environ.items() if k != "PLANTNET_CHAVE"}
    # Roda de uma pasta sem .env na raiz esperada: copia o script para fora do repositório.
    script = tmp_path / "repo" / "modulos" / "identificacao" / "gabarito" / "gravar_respostas.py"
    script.parent.mkdir(parents=True)
    script.write_text((GABARITO / "gravar_respostas.py").read_text(encoding="utf-8"))

    resultado = subprocess.run(
        [sys.executable, str(script), "--respostas", str(tmp_path / "r")],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert resultado.returncode == 2
    assert "PLANTNET_CHAVE" in resultado.stderr
    assert not (tmp_path / "r").exists()


def _resposta(foto_id, nome, score, status=200):
    corpo = {"results": [{"score": score, "species": {"scientificNameWithoutAuthor": nome}}]}
    return {"id": foto_id, "status": status, "resposta": corpo if status == 200 else {}}


def test_calibrar_imprime_tabela_e_escolhe_o_menor_limiar_com_90(tmp_path) -> None:
    fotos = [
        {"id": f"f{i}", "especie": "Opuntia dillenii"} for i in range(10)
    ]  # 10 fotos da mesma espécie
    respostas = tmp_path / "respostas"
    respostas.mkdir()
    casos = [
        ("Opuntia dillenii", 0.95),
        ("Opuntia dillenii", 0.90),
        ("Opuntia dillenii", 0.80),
        ("Opuntia dillenii", 0.70),
        ("Opuntia dillenii", 0.60),
        ("Opuntia dillenii", 0.55),
        ("Opuntia stricta", 0.52),  # erro com confiança média
        ("Opuntia stricta", 0.40),
        ("Opuntia dillenii", 0.35),
        (None, 0),  # 404
    ]
    for i, (nome, score) in enumerate(casos):
        registro = _resposta(f"f{i}", nome, score, 200 if nome else 404)
        (respostas / f"f{i}.json").write_text(json.dumps(registro))
    arquivo_fotos = tmp_path / "fotos.jsonl"
    arquivo_fotos.write_text("\n".join(json.dumps(f) for f in fotos))

    resultado = subprocess.run(
        [
            sys.executable,
            str(GABARITO / "calibrar.py"),
            "--fotos",
            str(arquivo_fotos),
            "--respostas",
            str(respostas),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )

    assert resultado.returncode == 0, resultado.stderr
    saida = resultado.stdout
    assert "10 fotos com resposta" in saida
    # 0,30: 9 identificadas, 7 certas (78%); 0,45: 7 identificadas, 6 certas (86%);
    # 0,55: 6 de 6 (100%) → escolhido.
    assert "  0.30              9       7       78%" in saida
    assert "  0.90              2       2      100%        20%" in saida
    assert "Limiar escolhido: 0.55" in saida


def test_calibrar_sem_respostas_avisa(tmp_path) -> None:
    (tmp_path / "fotos.jsonl").write_text(json.dumps({"id": "f1", "especie": "X y"}))
    (tmp_path / "r").mkdir()
    resultado = subprocess.run(
        [
            sys.executable,
            str(GABARITO / "calibrar.py"),
            "--fotos",
            str(tmp_path / "fotos.jsonl"),
            "--respostas",
            str(tmp_path / "r"),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert resultado.returncode == 1
    assert "gravar_respostas" in resultado.stderr
