"""Medição oficial dos quatro módulos (QUESTIONARIO 8.2), num stack só para isso.

  uv run --all-packages --group carga python infra/medicao/medir.py subir
  uv run --all-packages --group carga python infra/medicao/medir.py catalogo mapa captura \\
      captura-vazao identificacao identificacao-chegada orcamento
  uv run --all-packages --group carga python infra/medicao/medir.py derrubar

O projeto do Compose é `flora-medicao`, com portas, banco e fotos próprios; o stack da demo não é
tocado. Antes de cada cenário, confere dentro dos containers que a identificação usa o
plantnet-falso, e recusa qualquer outro endereço. A ordem acima importa: as leituras vêm antes,
com os mesmos dados do baseline, e a identificação usa as fotos que a captura deixou.

Saída em infra/medicao/resultados/: um JSON por cenário e os CSV do Locust. --rapido encurta tudo,
só para ensaiar, e grava em resultados/ensaio/.
"""

import argparse
import csv
import json
import os
import platform
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

import httpx
import psycopg

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "infra" / "demo"))
import carga  # noqa: E402

PROJETO = "flora-medicao"
FALSO = "http://plantnet-falso:8000"
SIMULTANEAS = 10  # o mesmo de compose.yml
PRAZO_TAREFA_S = 120  # igual nos dois módulos; a hora da tomada é disponivel_em menos isso
PORTAS = {
    "DB_PORTA": "15442",
    "S3_PORTA": "18333",
    "PORTA_CAPTURA": "18001",
    "PORTA_IDENTIFICACAO": "18002",
    "PORTA_CATALOGO": "18003",
    "PORTA_MAPA": "18004",
    "PORTA_PWA": "18080",
}
SERVICOS = [
    "captura",
    "captura-trabalhadores",
    "identificacao",
    "identificacao-trabalhadores",
    "plantnet-falso",
    "catalogo",
    "catalogo-trabalhadores",
    "mapa",
    "mapa-trabalhadores",
]
ENV = carga.ler_env()
TOKEN = ENV.get("INTERNO_TOKEN", "")
# Explícito, e não só DB_PORTA: um DATABASE_URL no .env venceria e levaria a medição, com os
# TRUNCATE dela, ao banco da demo.
BANCO = (
    f"postgresql://postgres:{quote(ENV.get('POSTGRES_PASSWORD', ''), safe='')}"
    f"@127.0.0.1:{PORTAS['DB_PORTA']}/flora"
)
AMBIENTE = {
    **os.environ,
    **PORTAS,
    "DATABASE_URL": BANCO,
    "ATRASO_PUBLICACAO_H": "0",
    "DEMO_CARGA_SINTETICA": "1",
    "MEDICAO_ISOLADA": "1",
}


class Recusado(Exception):
    pass


class Invalida(Exception):
    """A medição terminou, mas contradiz o que deveria provar."""


def divergencias(conferencia: dict, esperadas: int, rotulo: str = "") -> list[str]:
    achados = []
    if conferencia["concluidas_uma_vez"] != esperadas:
        achados.append(f"{conferencia['concluidas_uma_vez']} de {esperadas} concluídas uma vez")
    if conferencia["repetidas"]:
        achados.append(f"{conferencia['repetidas']} repetidas")
    if conferencia.get("pico_simultaneas", 0) > SIMULTANEAS:
        achados.append(f"pico de {conferencia['pico_simultaneas']} chamadas")
    if conferencia.get("chamadas_ao_falso", esperadas) != esperadas:
        achados.append(f"{conferencia['chamadas_ao_falso']} chamadas para {esperadas} tarefas")
    return [f"{rotulo}{a}" for a in achados]


def compose(*args: str, projeto: str = PROJETO, **extra) -> subprocess.CompletedProcess:
    arquivos = ["docker-compose.yml", "docker-compose.local.yml", "infra/medicao/compose.yml"]
    comando = ["docker", "compose", "-p", projeto]
    for a in arquivos:
        comando += ["-f", a]
    ambiente = {**AMBIENTE, **{k: str(v) for k, v in extra.items()}}
    feito = subprocess.run(
        [*comando, "--profile", "apps", *args],
        cwd=RAIZ,
        env=ambiente,
        text=True,
        capture_output=True,
    )
    if feito.returncode:
        raise RuntimeError(f"compose {' '.join(args)}:\n{feito.stderr[-3000:]}")
    return feito


def conferir(projeto: str = PROJETO) -> None:
    """Recusa a carga se algum container da identificação não usar o plantnet-falso."""
    for servico in ("identificacao", "identificacao-trabalhadores"):
        url = compose("exec", "-T", servico, "printenv", "PLANTNET_URL", projeto=projeto)
        if url.stdout.strip() != FALSO:
            raise Recusado(f"{projeto}/{servico} usa {url.stdout.strip()}, e não o plantnet-falso")


def banco() -> psycopg.Connection:
    return psycopg.connect(BANCO, autocommit=True)


def um(sql: str, *valores):
    with banco() as conn:
        return conn.execute(sql, valores).fetchone()


def percentis(sql_segundos: str, *valores) -> dict[str, float]:
    linha = um(
        "SELECT count(*), percentile_cont(ARRAY[0.5, 0.95, 0.99]) WITHIN GROUP (ORDER BY s),"
        f" max(s) FROM ({sql_segundos}) t(s)",
        *valores,
    )
    if not linha[0]:
        return {"n": 0}
    p50, p95, p99 = (round(float(x), 3) for x in linha[1])
    return {"n": linha[0], "p50": p50, "p95": p95, "p99": p99, "max": round(float(linha[2]), 3)}


def esperar(condicao, limite_s: float, oque: str, passo: float = 1.0) -> None:
    fim = time.monotonic() + limite_s
    while not condicao():
        if time.monotonic() > fim:
            raise RuntimeError(f"passou de {limite_s:.0f} s esperando {oque}")
        time.sleep(passo)


def maquina() -> dict:
    cpu = next(
        (x.split(":")[1].strip() for x in open("/proc/cpuinfo") if x.startswith("model name")), "?"
    )
    memoria = int(next(x.split()[1] for x in open("/proc/meminfo") if x.startswith("MemTotal")))

    def saida(*c: str) -> str:
        return subprocess.run(c, cwd=RAIZ, text=True, capture_output=True).stdout.strip()

    return {
        "commit": saida("git", "rev-parse", "--short", "HEAD"),
        "modulos_alterados": bool(saida("git", "status", "--porcelain", "modulos/*/src")),
        "cpu": cpu,
        "threads": os.cpu_count(),
        "memoria_gb": round(memoria / 1024**2),
        "sistema": platform.release(),
        "docker": saida("docker", "version", "--format", "{{.Server.Version}}"),
    }


class Medicao:
    def __init__(self, rapido: bool):
        self.rapido = rapido
        self.pasta = RAIZ / "infra" / "medicao" / "resultados" / ("ensaio" if rapido else "")
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.aquecimento, self.medindo = (5, 20) if rapido else (60, 300)

    def gravar(self, nome: str, dados: dict, problemas: list[str] | None = None) -> None:
        """Guarda o resultado como saiu e só depois acusa o que não fecha."""
        tudo = {"cenario": nome, "em": datetime.now(UTC).isoformat(), **maquina(), **dados}
        texto = json.dumps(tudo, ensure_ascii=False, indent=2, default=str)
        (self.pasta / f"{nome}.json").write_text(texto + "\n", encoding="utf-8")
        print(texto, flush=True)
        problemas = list(problemas or [])
        rotas = dados.get("rotas")
        if rotas is not None and not rotas:
            problemas.append("nenhum pedido medido")
        problemas += [f"{r}: {v['falhas']} falhas" for r, v in (rotas or {}).items() if v["falhas"]]
        if problemas:
            raise Invalida(f"{nome}: " + "; ".join(problemas))

    def locust(self, nome: str, arquivo: str, porta: str, usuarios: int = 20, **extra) -> dict:
        saida = self.pasta / nome
        feito = subprocess.run(
            [
                *(sys.executable, "-m", "locust", "--headless", "--only-summary"),
                *("-f", f"{arquivo},infra/medicao/lentas.py"),
                *("-u", str(usuarios), "-r", str(usuarios)),
                *("--run-time", f"{self.aquecimento + self.medindo}s", "--stop-timeout", "60"),
                *("--host", f"http://127.0.0.1:{PORTAS[porta]}", "--csv", str(saida)),
            ],
            cwd=RAIZ,
            env={**AMBIENTE, "AQUECIMENTO_S": str(self.aquecimento), **extra},
            text=True,
            capture_output=True,
        )
        texto = feito.stdout + feito.stderr
        if "descartados" not in texto:
            raise RuntimeError(f"locust não mediu:\n{texto[-3000:]}")
        (self.pasta / f"{nome}_stats_history.csv").unlink(missing_ok=True)
        for sobra in ("failures", "exceptions"):  # só ficam quando têm o que contar
            caminho = self.pasta / f"{nome}_{sobra}.csv"
            if caminho.exists() and len(caminho.read_text(encoding="utf-8").splitlines()) <= 1:
                caminho.unlink()
        rotas = {}
        with open(f"{saida}_stats.csv", encoding="utf-8") as f:
            for linha in csv.DictReader(f):
                if linha["Request Count"] == "0":  # só apareceu no aquecimento
                    continue
                rotas[f"{linha['Type']} {linha['Name']}".strip()] = {
                    "pedidos": int(linha["Request Count"]),
                    "falhas": int(linha["Failure Count"]),
                    "p50_ms": int(linha["50%"]),
                    "p95_ms": int(linha["95%"]),
                    "p99_ms": int(linha["99%"]),
                    "max_ms": round(float(linha["Max Response Time"])),
                    "por_s": round(float(linha["Requests/s"]), 2),
                }
        fotos = re.search(r"fotos de .* KB", texto)
        return {
            "usuarios": usuarios,
            "aquecimento_s": self.aquecimento,
            "medicao_s": self.medindo,
            "rotas": rotas,
            "acima_de_1s": re.findall(r"LENTA .*", texto),
            **({"fotos": fotos.group()} if fotos else {}),
        }

    # --- leituras -------------------------------------------------------------------------------

    def catalogo(self) -> None:
        arquivo = "modulos/catalogo/carga/locustfile.py"
        self.gravar("catalogo", self.locust("catalogo", arquivo, "PORTA_CATALOGO", RODADA="1"))

    def mapa(self) -> None:
        arquivo = "modulos/mapa/carga/locustfile.py"
        self.gravar("mapa-parado", self.locust("mapa-parado", arquivo, "PORTA_MAPA"))
        com = self.locust("mapa-eventos", arquivo, "PORTA_MAPA", usuarios=21, COM_EVENTOS="1")
        self.gravar("mapa-eventos", com)

    # --- captura --------------------------------------------------------------------------------

    def _workers(self, servico: str, **extra) -> None:
        compose("up", "-d", "--no-deps", "--no-build", "--force-recreate", servico, **extra)

    def _feitas(self, servico: str, prefixo: str) -> dict[str, int]:
        """Para os workers e lê do log quantas tarefas cada um fez."""
        compose("stop", "-t", "60", servico)
        log = compose("logs", "--no-log-prefix", servico).stdout
        achados = re.findall(rf"({prefixo}-\d+) parou depois de (\d+) tarefas", log)
        return {nome: int(n) for nome, n in achados}

    def captura(self) -> None:
        self._workers("captura-trabalhadores", MED_COMPRESSAO=2)
        inicio = um("SELECT now()")[0]
        resultado = self.locust("captura", "modulos/captura/carga/locustfile.py", "PORTA_CAPTURA")
        self._esvaziar_compressao(inicio)
        if not um("SELECT count(*) FROM captura.registro WHERE recebido_em >= %s", inicio)[0]:
            raise RuntimeError("nenhuma foto foi aceita; veja o log da captura e do s3")
        depois = "r.recebido_em >= %s + make_interval(secs => %s)"
        de = "FROM captura.fila_compressao f JOIN captura.registro r ON r.id = f.registro_id"
        corte = (inicio, self.aquecimento)
        resultado["workers"] = 2
        resultado["espera_na_fila_s"] = percentis(
            "SELECT extract(epoch FROM f.disponivel_em - f.criada_em)"
            f" - {PRAZO_TAREFA_S} {de} WHERE {depois} AND f.estado = 'concluida'",
            *corte,
        )
        resultado["envio_ate_comprimida_s"] = percentis(
            "SELECT extract(epoch FROM f.atualizada_em - f.criada_em)"
            f" {de} WHERE {depois} AND f.estado = 'concluida'",
            *corte,
        )
        resultado["conferencia"] = self._conferir_compressao(inicio)
        c = resultado["conferencia"]
        self.gravar("captura", resultado, divergencias(c, c["fotos"]))

    def _esvaziar_compressao(self, desde) -> None:
        esperar(
            lambda: (
                um(
                    "SELECT count(*) FROM captura.fila_compressao WHERE criada_em >= %s"
                    " AND estado IN ('pendente', 'em_andamento')",
                    desde,
                )[0]
                == 0
            ),
            300,
            "a fila de compressão esvaziar",
            0.5,
        )

    def _conferir_compressao(self, desde) -> dict:
        """Cada foto concluída gera uma tarefa de identificação: duas seriam trabalho repetido."""
        fotos, concluidas, repetidas = um(
            "SELECT count(*), count(*) FILTER (WHERE f.estado = 'concluida' AND s.n = 1),"
            " count(*) FILTER (WHERE s.n > 1 OR f.tentativas > 0)"
            " FROM captura.fila_compressao f LEFT JOIN LATERAL (SELECT count(*) n"
            "  FROM captura.saida WHERE tipo = 'tarefa_identificacao'"
            "  AND corpo->>'registro_id' = f.registro_id::text) s ON true"
            " WHERE f.criada_em >= %s",
            desde,
        )
        return {"fotos": fotos, "concluidas_uma_vez": concluidas, "repetidas": repetidas}

    def captura_vazao(self) -> None:
        sys.path.insert(0, str(RAIZ / "modulos" / "captura" / "carga"))
        os.environ["MEDICAO_ISOLADA"] = "1"
        from locustfile import FOTOS, campos

        quantas = 40 if self.rapido else 800
        base = f"http://127.0.0.1:{PORTAS['PORTA_CAPTURA']}"
        rodadas = []
        for workers in (1, 2, 4):
            compose("stop", "-t", "60", "captura-trabalhadores")
            inicio = um("SELECT now()")[0]
            with httpx.Client(base_url=base, timeout=60) as http, ThreadPoolExecutor(8) as ex:
                token = http.post("/sessao").json()["token"]
                cab = {"Authorization": f"Bearer {token}"}

                def enviar(i: int, http=http, cab=cab) -> None:
                    arquivo = {"foto": ("f.jpg", FOTOS[i % len(FOTOS)], "image/jpeg")}
                    r = http.post("/registros", headers=cab, data=campos(), files=arquivo)
                    if r.status_code != 202:
                        raise RuntimeError(f"envio respondeu {r.status_code}")

                list(ex.map(enviar, range(quantas)))
            self._workers("captura-trabalhadores", MED_COMPRESSAO=workers)
            self._esvaziar_compressao(inicio)
            segundos = um(
                "SELECT extract(epoch FROM max(atualizada_em)"
                " - min(disponivel_em - make_interval(secs => %s)))"
                " FROM captura.fila_compressao WHERE criada_em >= %s",
                PRAZO_TAREFA_S,
                inicio,
            )[0]
            feitas = self._feitas("captura-trabalhadores", "compressao")
            rodadas.append(
                {
                    "workers": workers,
                    "segundos": round(float(segundos), 2),
                    "fotos_por_min": round(quantas * 60 / float(segundos)),
                    "tarefas_por_worker": feitas,
                    "soma_dos_workers": sum(feitas.values()),
                    "conferencia": self._conferir_compressao(inicio),
                }
            )
            print(rodadas[-1], flush=True)
        self._workers("captura-trabalhadores", MED_COMPRESSAO=2)
        self.gravar(
            "captura-vazao",
            {"fotos_na_fila": quantas, "rodadas": rodadas},
            self._problemas_das_rodadas(rodadas, lambda _: quantas),
        )

    @staticmethod
    def _problemas_das_rodadas(rodadas: list[dict], esperadas) -> list[str]:
        problemas = []
        for r in rodadas:
            rotulo, n = f"{r['workers']} workers: ", esperadas(r["workers"])
            problemas += divergencias(r["conferencia"], n, rotulo)
            if r["soma_dos_workers"] != n:
                problemas.append(f"{rotulo}os workers fizeram {r['soma_dos_workers']} de {n}")
        return problemas

    # --- identificação --------------------------------------------------------------------------

    def _falso(self, metodo: str, rota: str) -> dict:
        codigo = (
            "import urllib.request as u;"
            f"print(u.urlopen(u.Request('http://127.0.0.1:8000{rota}',method='{metodo}')).read().decode())"
        )
        return json.loads(compose("exec", "-T", "plantnet-falso", "python", "-c", codigo).stdout)

    def _fila_nova(self, quantas: int) -> list[dict]:
        """Esvazia a identificação do banco de medição e devolve tarefas de fotos já comprimidas."""
        compose("stop", "-t", "60", "identificacao-trabalhadores")
        esperar(
            lambda: (
                um(
                    "SELECT count(*) FROM captura.saida"
                    " WHERE tipo = 'tarefa_identificacao' AND estado <> 'enviado'"
                )[0]
                == 0
            ),
            300,
            "a saída da captura esvaziar",
        )
        with banco() as conn:
            conn.execute(
                "TRUNCATE identificacao.tarefa, identificacao.identificacao,"
                " identificacao.orcamento_diario, identificacao.saida"
            )
            linhas = conn.execute(
                "SELECT id, autor_id, celula_publica, capturado_em FROM captura.registro"
                " WHERE foto_chave LIKE 'registros/%%' ORDER BY recebido_em LIMIT %s",
                (quantas,),
            ).fetchall()
        if len(linhas) < quantas:
            raise RuntimeError(f"só há {len(linhas)} fotos; rode captura e captura-vazao antes")
        self._falso("POST", "/estatisticas/zerar")
        return [
            {
                "registro_id": str(i),
                "autor_id": str(a),
                "celula_publica": c,
                "capturado_em": q.isoformat(),
            }
            for i, a, c, q in linhas
        ]

    def _enfileirar(self, tarefas: list[dict], intervalo: float = 0) -> None:
        base = f"http://127.0.0.1:{PORTAS['PORTA_IDENTIFICACAO']}"
        with httpx.Client(
            base_url=base, timeout=30, headers={"Authorization": f"Bearer {TOKEN}"}
        ) as http:
            proxima = time.monotonic()
            for t in tarefas:
                r = http.post("/interno/tarefas", json=t)
                if r.status_code != 202:
                    raise RuntimeError(f"tarefa respondeu {r.status_code}")
                proxima += intervalo
                time.sleep(max(0, proxima - time.monotonic()))

    def _esvaziar_identificacao(self, limite_s: float) -> None:
        esperar(
            lambda: (
                um(
                    "SELECT count(*) FROM identificacao.tarefa"
                    " WHERE estado IN ('pendente', 'em_andamento')"
                )[0]
                == 0
            ),
            limite_s,
            "a fila da identificação esvaziar",
        )

    def _conferir_identificacao(self) -> dict:
        tarefas, concluidas, repetidas, com_falha = um(
            "SELECT count(*), count(*) FILTER (WHERE t.estado = 'concluida' AND i.n = 1),"
            " count(*) FILTER (WHERE i.n > 1), count(*) FILTER (WHERE t.tentativas > 0)"
            " FROM identificacao.tarefa t LEFT JOIN LATERAL (SELECT count(*) n"
            "  FROM identificacao.identificacao WHERE tarefa_id = t.id) i ON true"
        )
        falso = self._falso("GET", "/estatisticas")
        return {
            "tarefas": tarefas,
            "concluidas_uma_vez": concluidas,
            "repetidas": repetidas,
            "com_nova_tentativa": com_falha,
            "chamadas_ao_falso": falso["chamadas"],
            "pico_simultaneas": falso["pico"],
        }

    _FILA_ATE_RESULTADO = (
        "SELECT extract(epoch FROM atualizada_em - criada_em)"
        " FROM identificacao.tarefa WHERE estado = 'concluida'"
    )

    def identificacao(self) -> None:
        rodadas = []
        por_worker = 5 if self.rapido else 60  # perto de 2 min por rodada, com 2 s por chamada
        for workers in (1, 2, 4, 16):
            quantas = por_worker * min(workers, SIMULTANEAS)
            self._enfileirar(self._fila_nova(quantas))
            self._workers("identificacao-trabalhadores", MED_IDENTIFICACAO=workers)
            conferir()
            self._esvaziar_identificacao(600)
            segundos = um(
                "SELECT extract(epoch FROM max(atualizada_em)"
                " - min(disponivel_em - make_interval(secs => %s))) FROM identificacao.tarefa",
                PRAZO_TAREFA_S,
            )[0]
            na_fila = percentis(self._FILA_ATE_RESULTADO)
            conferencia = self._conferir_identificacao()
            feitas = self._feitas("identificacao-trabalhadores", "identificacao")
            rodadas.append(
                {
                    "workers": workers,
                    "segundos": round(float(segundos), 2),
                    "por_min": round(quantas * 60 / float(segundos), 1),
                    "fila_cheia_ate_resultado_s": na_fila,
                    "soma_dos_workers": sum(feitas.values()),
                    "conferencia": conferencia,
                }
            )
            print(rodadas[-1], flush=True)
        self._workers("identificacao-trabalhadores", MED_IDENTIFICACAO=2)
        self.gravar(
            "identificacao",
            {"latencia_do_falso_s": [1, 3], "rodadas": rodadas},
            self._problemas_das_rodadas(rodadas, lambda w: por_worker * min(w, SIMULTANEAS)),
        )

    def identificacao_chegada(self) -> None:
        """Chegada constante, como no uso: 2 workers (o do Compose) e uma foto a cada 2 s."""
        quantas, intervalo = (10 if self.rapido else 150), 2.0
        tarefas = self._fila_nova(quantas)
        self._workers("identificacao-trabalhadores", MED_IDENTIFICACAO=2)
        conferir()
        self._enfileirar(tarefas, intervalo)
        self._esvaziar_identificacao(120)
        conferencia = self._conferir_identificacao()
        self.gravar(
            "identificacao-chegada",
            {
                "workers": 2,
                "intervalo_s": intervalo,
                "latencia_do_falso_s": [1, 3],
                "fila_ate_resultado_s": percentis(self._FILA_ATE_RESULTADO),
                "conferencia": conferencia,
            },
            divergencias(conferencia, quantas),
        )

    def orcamento(self) -> None:
        """Orçamento de 50 para 100 tarefas e 16 workers disputando as últimas reservas."""
        orcamento, quantas = (10, 20) if self.rapido else (50, 100)
        self._enfileirar(self._fila_nova(quantas))
        self._workers("identificacao-trabalhadores", MED_IDENTIFICACAO=16, MED_ORCAMENTO=orcamento)
        conferir()
        esperar(
            lambda: (
                um(
                    "SELECT count(*) FROM identificacao.tarefa WHERE estado = 'em_andamento'"
                    " OR (estado = 'pendente' AND disponivel_em <= now() + interval '1 minute')"
                )[0]
                == 0
            ),
            300,
            "o orçamento acabar",
        )
        usados, limite = um("SELECT usados, limite FROM identificacao.orcamento_diario")
        adiadas, para = um(
            "SELECT count(*), min(disponivel_em) FROM identificacao.tarefa"
            " WHERE estado = 'pendente'"
        )
        conferencia = self._conferir_identificacao()
        self._workers("identificacao-trabalhadores", MED_IDENTIFICACAO=2)
        self.gravar(
            "orcamento",
            {
                "workers": 16,
                "orcamento": limite,
                "usados": usados,
                "adiadas_para_o_dia_seguinte": adiadas,
                "primeira_retomada": para,
                "conferencia": conferencia,
            },
            divergencias(conferencia, orcamento)
            + ([] if usados == orcamento else [f"{usados} usados de {orcamento}"]),
        )


def subir() -> None:
    compose("up", "-d", "--wait", "db", "s3")
    for roteiro in ("migrar.py", "carregar_seeds.py"):
        subprocess.run([sys.executable, f"infra/db/{roteiro}"], cwd=RAIZ, env=AMBIENTE, check=True)
    compose("up", "-d", "--build", "--wait", *SERVICOS)
    conferir()
    subprocess.run(
        [sys.executable, "infra/demo/carga.py", "--volume", "baseline", "--rodada", "1"],
        cwd=RAIZ,
        env=AMBIENTE,
        check=True,
    )
    esperar(
        lambda: (
            len(
                httpx.get(
                    f"http://127.0.0.1:{PORTAS['PORTA_MAPA']}/mapa/celulas", timeout=30
                ).json()["features"]
            )
            >= carga.VOLUMES["baseline"].celulas
        ),
        300,
        "o mapa mostrar a carga inteira",
    )
    print("stack de medição pronto, com a identificação no plantnet-falso")


def main() -> int:
    cenarios = {
        "catalogo": Medicao.catalogo,
        "mapa": Medicao.mapa,
        "captura": Medicao.captura,
        "captura-vazao": Medicao.captura_vazao,
        "identificacao": Medicao.identificacao,
        "identificacao-chegada": Medicao.identificacao_chegada,
        "orcamento": Medicao.orcamento,
    }
    args = argparse.ArgumentParser(description="Medição oficial num stack isolado")
    args.add_argument("passos", nargs="+", choices=["subir", "derrubar", "conferir", *cenarios])
    args.add_argument("--rapido", action="store_true", help="ensaio curto; não vale como medição")
    args.add_argument("--projeto", default=PROJETO, help="só para `conferir` outro projeto")
    opcoes = args.parse_args()
    if opcoes.projeto != PROJETO and opcoes.passos != ["conferir"]:
        args.error("--projeto só vale com conferir")
    medicao = Medicao(opcoes.rapido)
    try:
        for passo in opcoes.passos:
            print(f"=== {passo} {datetime.now():%H:%M:%S}", flush=True)
            if passo == "subir":
                subir()
            elif passo == "derrubar":
                compose("down", "-v", "--remove-orphans")
            elif passo == "conferir":
                conferir(opcoes.projeto)
                print("ok")
            else:
                conferir()
                cenarios[passo](medicao)
    except Recusado as erro:
        print(f"RECUSADO: {erro}", file=sys.stderr)
        return 1
    except Invalida as erro:
        print(f"MEDIÇÃO INVÁLIDA: {erro}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
