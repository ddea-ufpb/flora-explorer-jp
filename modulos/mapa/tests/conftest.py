"""Conexão de teste ao banco, agindo como o papel do módulo mapa.

Cada teste roda numa transação desfeita ao final. Sem banco configurado o teste falha (não pula):
teste de banco pulado em silêncio deixaria o CI verde sem testar nada.
"""

import itertools
import os
import random
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import psycopg
import pytest

MODULO = "mapa"
RAIZ = Path(__file__).resolve().parents[3]


def _ler_env() -> dict[str, str]:
    valores: dict[str, str] = {}
    caminho = RAIZ / ".env"
    if caminho.exists():
        for linha in caminho.read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if linha and not linha.startswith("#") and "=" in linha:
                chave, valor = linha.split("=", 1)
                valores[chave.strip()] = valor.strip().strip("'\"")
    return valores


def _database_url() -> str:
    """Mesma regra de infra/db/_conexao.py: DATABASE_URL, senão POSTGRES_PASSWORD + DB_PORTA."""
    env = {**_ler_env(), **os.environ}
    if env.get("DATABASE_URL"):
        return env["DATABASE_URL"]
    if env.get("POSTGRES_PASSWORD"):
        senha = quote(env["POSTGRES_PASSWORD"], safe="")
        porta = env.get("DB_PORTA") or "5432"
        return f"postgresql://postgres:{senha}@127.0.0.1:{porta}/flora"
    pytest.fail("Banco não configurado: suba o banco (docker compose up -d db) e crie o .env")


@pytest.fixture
def conn():
    with psycopg.connect(_database_url()) as conexao:
        conexao.execute(f"SET ROLE {MODULO}_app")
        conexao.execute(f"SET search_path = {MODULO}, public")
        yield conexao
        conexao.rollback()


TOKEN_TESTE = "token-interno-de-teste-com-mais-de-32-bytes"
INTERNO = {"Authorization": f"Bearer {TOKEN_TESTE}"}


@pytest.fixture
def ambiente(monkeypatch):
    """Ambiente da API: papel mapa_app com a senha do .env ou do CI e o token de teste."""
    env = {**_ler_env(), **os.environ}
    if not (env.get("MAPA_DATABASE_URL") or env.get("DB_SENHA_MAPA")):
        pytest.fail("Defina DB_SENHA_MAPA (no .env ou no ambiente)")
    for chave in ("DB_SENHA_MAPA", "DB_PORTA", "DB_HOST", "MAPA_DATABASE_URL"):
        if env.get(chave):
            monkeypatch.setenv(chave, env[chave])
    monkeypatch.setenv("INTERNO_TOKEN", TOKEN_TESTE)
    monkeypatch.setenv("CATALOGO_URL", "http://catalogo.teste")
    monkeypatch.delenv("ATRASO_PUBLICACAO_H", raising=False)

    from flora_mapa import config

    config.database_url.cache_clear()
    yield
    config.database_url.cache_clear()


@pytest.fixture
def cliente(ambiente):
    from fastapi.testclient import TestClient

    from flora_mapa.app import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def interno() -> dict[str, str]:
    return dict(INTERNO)


class Mapa:
    """Publica eventos pela rota, roda a fila e o recálculo; limpa o que criou.

    Cada teste usa células próprias, longe de João Pessoa: o resto do banco não interfere.
    """

    def __init__(self, cliente, conexao):
        self.cliente = cliente
        self.db = conexao
        self.eventos: list[uuid.UUID] = []
        self.registros: set[uuid.UUID] = set()
        self._norte = itertools.count(random.randrange(0, 30000, 50))

    def celula(self) -> str:
        return f"31985:500:{next(self._norte)}"

    def publicar(self, tipo, dados, ocorrido_em=None, evento_id=None):
        evento_id = evento_id or uuid.uuid4()
        self.eventos.append(evento_id)
        self.registros.add(dados["registro_id"])
        envelope = {
            "evento_id": str(evento_id),
            "tipo": tipo,
            "ocorrido_em": (ocorrido_em or datetime.now(UTC)).isoformat(),
            "dados": {k: str(v) if isinstance(v, uuid.UUID) else v for k, v in dados.items()},
        }
        return self.cliente.post("/eventos", json=envelope, headers=INTERNO)

    def e1(
        self,
        celula,
        autor=None,
        especie=1613,
        *,
        registro=None,
        horas=48,
        ocorrido_em=None,
        evento_id=None,
        **extra,
    ) -> uuid.UUID:
        registro = registro or uuid.uuid4()
        dados = {
            "registro_id": registro,
            "autor_id": autor or uuid.uuid4(),
            "celula_publica": celula,
            "capturado_em": (datetime.now(UTC) - timedelta(hours=horas)).isoformat(),
            "resultado": "identificado" if especie else "nao_identificado",
            "especie_id": especie,
            "nome_sugerido": "Planta de teste",
            "confianca": 0.87,
            "limiar": 0.75,
            "motivo": None,
            **extra,
        }
        resposta = self.publicar("identificacao.concluida", dados, ocorrido_em, evento_id)
        assert resposta.status_code in (200, 202), resposta.text
        return registro

    def e3(self, registro) -> None:
        dados = {"registro_id": registro, "autor_id": uuid.uuid4()}
        assert self.publicar("registro.apagado", dados).status_code == 202

    def aplicar(self) -> None:
        from flora_mapa import banco, contribuicoes, recalculo

        while contribuicoes.processar_um(banco.pool()):
            pass
        assert recalculo.recalcular(banco.pool())

    def ver(self, celula, **params) -> dict | None:
        """Propriedades da célula na rota pública, ou None se ela não aparece."""
        resposta = self.cliente.get("/mapa/celulas", params=params)
        assert resposta.status_code == 200, resposta.text
        achadas = [f for f in resposta.json()["features"] if f["id"] == celula]
        return achadas[0]["properties"] if achadas else None

    def consulta(self, sql, *params):
        return self.db.execute(sql, params).fetchall()

    def limpar(self) -> None:
        registros = list(self.registros)
        self.db.execute("DELETE FROM contribuicao WHERE registro_id = ANY(%s)", (registros,))
        self.db.execute("DELETE FROM registro_apagado WHERE registro_id = ANY(%s)", (registros,))
        self.db.execute("DELETE FROM evento WHERE evento_id = ANY(%s)", (self.eventos,))
        self.db.execute("REFRESH MATERIALIZED VIEW agregado_celula")


@pytest.fixture
def mapa(cliente):
    with psycopg.connect(_database_url(), autocommit=True) as conexao:
        conexao.execute(f"SET ROLE {MODULO}_app")
        conexao.execute(f"SET search_path = {MODULO}, public")
        m = Mapa(cliente, conexao)
        yield m
        m.limpar()


@pytest.fixture
def especies(mapa) -> None:
    """Cópia do C8 com uma nativa, uma exótica e uma invasora de teste, além das que já houver."""
    mapa.db.execute(
        "INSERT INTO especie (id, nome_cientifico, origem) VALUES"
        " (900000001, 'Nativa teste', 'nativa'), (900000002, 'Exotica teste', 'exotica'),"
        " (900000003, 'Invasora teste', 'exotica_invasora') ON CONFLICT DO NOTHING"
    )
    yield
    mapa.db.execute("DELETE FROM especie WHERE id BETWEEN 900000001 AND 900000003")
