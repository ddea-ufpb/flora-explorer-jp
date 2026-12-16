"""Teste ponta a ponta no Docker Compose (planos 02-04, 03-01 e 03-02).

Faz o papel da PWA contra o stack de pé (infra/e2e/subir.sh):
1. sessão anônima (C1) e envio de um JPEG com EXIF e GPS de um ponto de João Pessoa (C2);
2. espera a captura comprimir, a identificação pedir a foto (C3), chamar o plantnet-falso (cenário
   "alta": Opuntia dillenii 0,87), resolver pelo C5 real e devolver o E1 à captura;
3. confere o resultado, a foto sem EXIF (pelo nginx da PWA, que não dá acesso às rotas internas) e,
   no banco, a tarefa e a saída da identificação;
4. espera a espécie aparecer no catálogo pessoal, no coletivo e no detalhe;
5. confere o k ≥ 3 do mapa: com um autor a célula não aparece; com três, aparece;
6. apaga o registro (E3) e espera a identificação, o catálogo e o mapa apagarem o que tinham dele.

O stack precisa de ATRASO_PUBLICACAO_H=0 (no .env ou no ambiente de subir.sh e deste script).

Uso: uv run --package flora-captura python infra/e2e/fluxo.py
Sai com código 1 na primeira expectativa não cumprida, mostrando o último estado visto.
"""

import http.client
import io
import os
import sys
import time
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import httpx
import psycopg
from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
PONTO = (-7.1195, -34.8631)  # centro de João Pessoa, dentro do limite IBGE
ESPECIE_ESPERADA = 1613  # Opuntia dillenii no seed especie_catalogo (cenário "alta" do falso)
CONFIANCA_ESPERADA = 0.87
PRAZO_IDENTIFICACAO_S = 60
PRAZO_CATALOGO_S = 30
PRAZO_MAPA_S = 30
PRAZO_REMOCAO_S = 30


class Falhou(Exception):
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


def pedir_cru(base: str, metodo: str, rota: str) -> tuple[int, bool]:
    """Pede a rota como foi escrita (o httpx resolveria ".."). Devolve o status e se veio a SPA."""
    conexao = http.client.HTTPConnection(base.removeprefix("http://"), timeout=10)
    try:
        conexao.request(metodo, rota)
        resposta = conexao.getresponse()
        return resposta.status, b'<div id="raiz">' in resposta.read()
    finally:
        conexao.close()


def conferir_proxy(base: str, foto_url: str, registro_id: str, sessao: dict[str, str]) -> None:
    """O nginx da PWA só repassa o que está na lista dele (plano 03-03, AC-1)."""
    alvo = foto_url.removeprefix(base)
    caminho, _, query = alvo.partition("?")
    bucket = caminho.split("/")[1]

    api = httpx.get(f"{base}/api/captura/registros/{registro_id}", headers=sessao, timeout=10)
    conferir(api.status_code == 200, f"registro pelo proxy → {api.status_code}")
    sem_token = httpx.get(f"{base}/api/catalogo/meu", timeout=10)
    conferir(sem_token.status_code == 401, f"catálogo sem token → {sem_token.status_code}")
    celulas = httpx.get(f"{base}/api/mapa/celulas", params={"bbox": "1,2"}, timeout=10)
    conferir(celulas.status_code == 422, f"a query não chegou ao mapa → {celulas.status_code}")

    interna = f"interno/registros/{registro_id}/foto"
    proibidos = [
        ("GET", caminho),  # sem assinatura
        ("GET", alvo[:-4] + ("0000" if alvo[-4:] != "0000" else "1111")),  # assinatura alterada
        ("GET", f"/{bucket}/brutas/{registro_id}?{query}"),
        ("GET", f"/{bucket}/?{query}"),
        # O nginx valida o caminho resolvido, mas repassa o original: quem barra é a assinatura.
        ("GET", f"/{bucket}/brutas/x/../..{caminho.removeprefix(f'/{bucket}')}?{query}"),
        ("PUT", alvo),
        ("DELETE", alvo),
        ("GET", f"/api/captura/{interna}"),
        ("GET", f"/api/captura/registros/../{interna}"),
        ("GET", f"/api/captura/registros/%2e%2e/{interna}"),
        ("GET", f"/api/captura/registros/..%2f{interna.replace('/', '%2f')}"),
        ("GET", "/api/catalogo/../interno/especies"),
        ("GET", "/interno/especies"),
        ("POST", "/eventos"),
        ("POST", "/api/captura/eventos"),
        ("POST", "/api/catalogo/eventos"),
        ("POST", "/api/mapa/eventos"),
        ("GET", "/api/captura/docs"),
        ("GET", "/api/captura/openapi.json"),
        ("GET", "/openapi.json"),
    ]
    for metodo, rota in proibidos:
        status, spa = pedir_cru(base, metodo, rota)
        # Rota que não é arquivo nem API devolve o index.html da SPA: também não alcança o módulo.
        conferir(
            status in (400, 403, 404, 405) or (status == 200 and spa),
            f"o proxy deixou passar {metodo} {rota.partition('?')[0]} → {status}",
        )


def esperar(descricao: str, prazo_s: float, passo: Callable[[], object]) -> object:
    """Repete `passo` a cada 1 s até devolver algo verdadeiro; senão, falha com o último valor."""
    fim = time.monotonic() + prazo_s
    ultimo: object = None
    while time.monotonic() < fim:
        ultimo = passo()
        if ultimo:
            return ultimo
        time.sleep(1)
    raise Falhou(f"{descricao}: não aconteceu em {prazo_s:g} s (último estado: {ultimo!r})")


def conferir(condicao: bool, mensagem: str) -> None:
    if not condicao:
        raise Falhou(mensagem)


def jpeg_com_gps() -> bytes:
    """JPEG 1200×900 com EXIF de câmera e GPS: a captura precisa tirar tudo isso."""
    imagem = Image.new("RGB", (1200, 900), (60, 140, 70))
    exif = Image.Exif()
    exif[0x010F] = "CameraDeTeste"  # Make
    exif[0x8825] = {  # GPSInfo
        1: "S",
        2: (7.0, 7.0, 10.2),
        3: "W",
        4: (34.0, 51.0, 47.2),
    }
    saida = io.BytesIO()
    imagem.save(saida, "JPEG", quality=90, exif=exif)
    dados = saida.getvalue()
    conferir(bool(Image.open(io.BytesIO(dados)).getexif()), "o JPEG de teste saiu sem EXIF")
    return dados


def main() -> None:
    env = ler_env()
    captura = f"http://127.0.0.1:{env.get('PORTA_CAPTURA') or '8001'}"
    catalogo = f"http://127.0.0.1:{env.get('PORTA_CATALOGO') or '8003'}"
    mapa = f"http://127.0.0.1:{env.get('PORTA_MAPA') or '8004'}"
    pwa = f"http://127.0.0.1:{env.get('PORTA_PWA') or '8080'}"
    conferir(
        env.get("ATRASO_PUBLICACAO_H") == "0",
        "suba o stack e rode este script com ATRASO_PUBLICACAO_H=0: o mapa é conferido na hora",
    )
    senha = quote(env["POSTGRES_PASSWORD"], safe="")
    banco = f"postgresql://postgres:{senha}@127.0.0.1:{env.get('DB_PORTA') or '5432'}/flora"

    def consulta(sql: str, *params) -> list[tuple]:
        with psycopg.connect(banco, autocommit=True) as conn:
            return conn.execute(sql, params).fetchall()

    with (
        httpx.Client(base_url=captura, timeout=10) as http,
        httpx.Client(base_url=catalogo, timeout=10) as http_catalogo,
        httpx.Client(base_url=mapa, timeout=10) as http_mapa,
    ):

        def nova_sessao() -> dict[str, str]:
            sessao = http.post("/sessao")
            conferir(
                sessao.status_code == 201, f"POST /sessao → {sessao.status_code} {sessao.text}"
            )
            return {"Authorization": f"Bearer {sessao.json()['token']}"}

        def enviar(cabecalhos: dict[str, str]) -> str:
            envio = http.post(
                "/registros",
                headers=cabecalhos,
                data={
                    "client_uuid": str(uuid.uuid4()),
                    "latitude": str(PONTO[0]),
                    "longitude": str(PONTO[1]),
                    "precisao_m": "10",
                    "capturado_em": (datetime.now(UTC) - timedelta(minutes=1)).isoformat(),
                },
                files={"foto": ("planta.jpg", jpeg_com_gps(), "image/jpeg")},
            )
            conferir(
                envio.status_code == 202, f"POST /registros → {envio.status_code} {envio.text}"
            )
            return envio.json()["registro_id"]

        # 1. Sessão (C1) e envio (C2)
        cabecalhos = nova_sessao()
        inicio = time.monotonic()
        registro_id = enviar(cabecalhos)
        print(f"1. registro {registro_id} recebido")

        # 2. Identificação de volta na captura (E1)
        ultimo: dict = {}

        def com_resultado():
            ultimo.update(http.get(f"/registros/{registro_id}", headers=cabecalhos).json())
            return dict(ultimo) if ultimo.get("identificacao") else None

        corpo = esperar("identificação na captura", PRAZO_IDENTIFICACAO_S, com_resultado)
        latencia = time.monotonic() - inicio
        ident = corpo["identificacao"]
        conferir(ident["resultado"] == "identificado", f"resultado inesperado: {corpo!r}")
        conferir(ident["especie_id"] == ESPECIE_ESPERADA, f"espécie inesperada: {ident!r}")
        conferir(ident["confianca"] == CONFIANCA_ESPERADA, f"confiança inesperada: {ident!r}")
        especie, confianca = ident["especie_id"], ident["confianca"]
        print(f"2. identificado como {especie} ({confianca}) em {latencia:.1f} s")

        # 3. Foto comprimida sem EXIF, pela URL assinada
        foto = httpx.get(corpo["foto_url"], timeout=10)
        conferir(foto.status_code == 200, f"foto_url → {foto.status_code}")
        imagem = Image.open(io.BytesIO(foto.content))
        conferir(not imagem.getexif(), f"a foto entregue ainda tem EXIF: {dict(imagem.getexif())}")
        conferir(max(imagem.size) <= 1600, f"foto não foi reduzida: {imagem.size}")
        conferir(corpo["foto_url"].startswith(f"{pwa}/"), "foto fora do endereço da PWA")
        conferir_proxy(pwa, corpo["foto_url"], registro_id, cabecalhos)
        print(
            f"3. foto {imagem.size[0]}×{imagem.size[1]} sem EXIF, pela PWA; rotas internas fechadas"
        )

        # 4. Tarefa e saída da identificação
        tarefas = consulta(
            "SELECT estado FROM identificacao.tarefa WHERE registro_id = %s", registro_id
        )
        conferir(tarefas == [("concluida",)], f"tarefa da identificação: {tarefas!r}")

        def saida_esperada():
            linhas = consulta(
                "SELECT destino, estado FROM identificacao.saida"
                " WHERE corpo -> 'dados' ->> 'registro_id' = %s ORDER BY destino",
                registro_id,
            )
            esperado = [("captura", "enviado"), ("catalogo", "enviado"), ("mapa", "enviado")]
            return linhas if linhas == esperado else None

        esperar("E1 na saída da identificação", 15, saida_esperada)
        print("4. tarefa concluída; E1 entregue à captura, ao catálogo e ao mapa")

        # 5. Catálogo pessoal, coletivo e detalhe (C10)
        def ler_catalogo(rota: str) -> dict:
            resposta = http_catalogo.get(rota, headers=cabecalhos)
            conferir(
                resposta.status_code == 200, f"{rota} → {resposta.status_code} {resposta.text}"
            )
            return resposta.json()

        meu = esperar(
            "espécie no catálogo pessoal",
            PRAZO_CATALOGO_S,
            lambda: (c := ler_catalogo("/catalogo/meu"))["total_especies"] and c,
        )
        conferir(
            [(e["especie_id"], e["registros"], e["primeiro_registro_id"]) for e in meu["especies"]]
            == [(ESPECIE_ESPERADA, 1, registro_id)],
            f"catálogo pessoal inesperado: {meu!r}",
        )
        coletivo = ler_catalogo("/catalogo/coletivo")
        conferir(
            ESPECIE_ESPERADA in {e["especie_id"] for e in coletivo["especies"]},
            f"espécie ausente do coletivo: {coletivo!r}",
        )
        detalhe = ler_catalogo(f"/catalogo/especies/{ESPECIE_ESPERADA}")
        conferir(detalhe["registros_meus"] == 1, f"detalhe inesperado: {detalhe!r}")
        print(f"5. {detalhe['nome_cientifico']} no catálogo em {time.monotonic() - inicio:.1f} s")

        # 6. Mapa (C11): a célula só aparece com três autores
        celula = corpo["celula_publica"]

        def na_celula() -> dict | None:
            resposta = http_mapa.get("/mapa/celulas")
            conferir(resposta.status_code == 200, f"/mapa/celulas → {resposta.status_code}")
            feicoes = {f["id"]: f["properties"] for f in resposta.json()["features"]}
            return feicoes.get(celula)

        def no_mapa(quantos: int):
            return lambda: (
                consulta(
                    "SELECT count(DISTINCT autor_id) FROM mapa.contribuicao"
                    " WHERE celula_publica = %s",
                    celula,
                )
                == [(quantos,)]
            )

        esperar("E1 aplicado no mapa", PRAZO_MAPA_S, no_mapa(1))
        time.sleep(3)  # tempo de sobra para o recálculo que o evento pediu
        conferir(na_celula() is None, f"célula com um autor só apareceu: {na_celula()!r}")
        outros = [(c, enviar(c)) for c in (nova_sessao(), nova_sessao())]
        vista = esperar("célula com três autores no mapa", PRAZO_IDENTIFICACAO_S, na_celula)
        conferir(
            (vista["registros"], vista["exoticas"], vista["especies"]) == (3, 3, 1),
            f"célula inesperada: {vista!r}",
        )
        print("6. célula escondida com 1 autor e visível com 3")

        # 7. DELETE (E3) apaga a identificação e as contribuições do registro
        inicio = time.monotonic()
        apagado = http.delete(f"/registros/{registro_id}", headers=cabecalhos)
        conferir(apagado.status_code == 204, f"DELETE → {apagado.status_code} {apagado.text}")

        def sem_restos():
            restos = consulta(
                "SELECT (SELECT count(*) FROM identificacao.identificacao WHERE registro_id = %s),"
                " (SELECT count(*) FROM identificacao.tarefa WHERE registro_id = %s),"
                " (SELECT count(*) FROM identificacao.saida WHERE estado <> 'enviado'"
                "   AND corpo -> 'dados' ->> 'registro_id' = %s::text),"
                " (SELECT count(*) FROM identificacao.registro_apagado WHERE registro_id = %s)",
                registro_id,
                registro_id,
                registro_id,
                registro_id,
            )[0]
            return restos if restos == (0, 0, 0, 1) else None

        esperar("remoção na identificação (E3)", PRAZO_REMOCAO_S, sem_restos)
        esperar(
            "remoção no catálogo (E3)",
            PRAZO_REMOCAO_S,
            lambda: ler_catalogo("/catalogo/meu")["total_especies"] == 0,
        )
        lapides = consulta(
            "SELECT count(*) FROM catalogo.registro_apagado WHERE registro_id = %s", registro_id
        )
        conferir(lapides == [(1,)], f"lápide do catálogo: {lapides!r}")
        esperar("remoção no mapa (E3)", PRAZO_REMOCAO_S, lambda: na_celula() is None)
        print(f"7. E3 aplicado nos três módulos em {time.monotonic() - inicio:.1f} s")

        conferir(
            http.get(f"/registros/{registro_id}", headers=cabecalhos).status_code == 404,
            "registro ainda visível depois do DELETE",
        )
        for outro, outro_registro in outros:
            apagado = http.delete(f"/registros/{outro_registro}", headers=outro)
            conferir(apagado.status_code == 204, f"DELETE → {apagado.status_code} {apagado.text}")
    print("fluxo ponta a ponta: ok")


if __name__ == "__main__":
    try:
        main()
    except Falhou as erro:
        print(f"FALHOU: {erro}", file=sys.stderr)
        sys.exit(1)
