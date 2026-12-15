"""Conexão de teste ao banco, agindo como o papel do módulo catalogo.

Cada teste roda numa transação desfeita ao final. Sem banco configurado o teste falha (não pula):
teste de banco pulado em silêncio deixaria o CI verde sem testar nada.
"""

import os
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import jwt
import psycopg
import pytest

MODULO = "catalogo"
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
SESSAO_TESTE = "segredo-de-sessao-de-teste-com-mais-de-32-bytes"
INTERNO = {"Authorization": f"Bearer {TOKEN_TESTE}"}


@pytest.fixture
def ambiente(monkeypatch):
    """Ambiente da API: papel catalogo_app com a senha do .env ou do CI e o token de teste."""
    env = {**_ler_env(), **os.environ}
    if not (env.get("CATALOGO_DATABASE_URL") or env.get("DB_SENHA_CATALOGO")):
        pytest.fail("Defina DB_SENHA_CATALOGO (no .env ou no ambiente)")
    for chave in ("DB_SENHA_CATALOGO", "DB_PORTA", "DB_HOST", "CATALOGO_DATABASE_URL"):
        if env.get(chave):
            monkeypatch.setenv(chave, env[chave])
    monkeypatch.setenv("INTERNO_TOKEN", TOKEN_TESTE)
    monkeypatch.setenv("SESSAO_SEGREDO", SESSAO_TESTE)

    from flora_catalogo import config

    config.database_url.cache_clear()
    yield
    config.database_url.cache_clear()


@pytest.fixture
def cliente(ambiente):
    from fastapi.testclient import TestClient

    from flora_catalogo.app import app

    with TestClient(app) as c:
        yield c


@pytest.fixture
def interno() -> dict[str, str]:
    return dict(INTERNO)


def emitir_token_teste(autor_id, papel="explorador", validade=timedelta(hours=1), segredo=None):
    """Duplo de C1: o token que a captura emitiria para este autor."""
    agora = datetime.now(UTC)
    claims = {"sub": str(autor_id), "papel": papel, "iat": agora, "exp": agora + validade}
    return jwt.encode(claims, segredo or SESSAO_TESTE, algorithm="HS256")


class Catalogo:
    """Publica eventos pela rota, roda a fila e consulta o banco; limpa o que criou."""

    def __init__(self, cliente, conexao):
        self.cliente = cliente
        self.db = conexao
        self.eventos: list[str] = []
        self.registros: set[str] = set()

    def publicar(self, tipo, dados, ocorrido_em=None, evento_id=None):
        envelope = {
            "evento_id": str(evento_id or uuid.uuid4()),
            "tipo": tipo,
            "ocorrido_em": (ocorrido_em or datetime.now(UTC)).isoformat(),
            "dados": dados,
        }
        self.eventos.append(envelope["evento_id"])
        self.registros.add(str(dados.get("registro_id")))
        return self.cliente.post("/eventos", json=envelope, headers=INTERNO)

    def e1(self, registro, autor, especie=1613, *, capturado_em=None, ocorrido_em=None, **extra):
        evento_id = extra.pop("evento_id", None)
        dados = {
            "registro_id": str(registro),
            "autor_id": str(autor),
            "celula_publica": "31985:1172:36557",
            "capturado_em": (capturado_em or datetime.now(UTC)).isoformat(),
            "resultado": "identificado" if especie else "nao_identificado",
            "especie_id": especie,
            "nome_sugerido": "Planta de teste",
            "confianca": 0.87,
            "limiar": 0.75,
            "motivo": None,
            **extra,
        }
        return self.publicar("identificacao.concluida", dados, ocorrido_em, evento_id)

    def e3(self, registro, autor):
        dados = {"registro_id": str(registro), "autor_id": str(autor)}
        return self.publicar("registro.apagado", dados)

    def processar(self):
        from flora_catalogo import banco, contribuicoes

        while contribuicoes.processar_um(banco.pool()):
            pass

    def get(self, rota, autor):
        token = emitir_token_teste(autor)
        return self.cliente.get(rota, headers={"Authorization": f"Bearer {token}"})

    def meu(self, autor, **params):
        filtro = "&".join(f"{k}={v}" for k, v in params.items())
        resposta = self.get(f"/catalogo/meu?{filtro}", autor)
        assert resposta.status_code == 200, resposta.text
        return resposta.json()

    def consulta(self, sql, *params):
        return self.db.execute(sql, params).fetchall()

    def estado(self, evento_id):
        return self.consulta("SELECT estado FROM evento WHERE evento_id = %s", evento_id)[0][0]

    def limpar(self):
        registros = [uuid.UUID(r) for r in self.registros if r != "None"]
        self.db.execute("DELETE FROM descoberta_pessoal WHERE registro_id = ANY(%s)", (registros,))
        self.db.execute("DELETE FROM contribuicao WHERE registro_id = ANY(%s)", (registros,))
        self.db.execute("DELETE FROM registro_apagado WHERE registro_id = ANY(%s)", (registros,))
        self.db.execute(
            "DELETE FROM evento WHERE evento_id = ANY(%s)", ([uuid.UUID(e) for e in self.eventos],)
        )


@pytest.fixture
def catalogo(cliente):
    with psycopg.connect(_database_url(), autocommit=True) as conexao:
        conexao.execute(f"SET ROLE {MODULO}_app")
        conexao.execute(f"SET search_path = {MODULO}, public")
        c = Catalogo(cliente, conexao)
        yield c
        c.limpar()


@pytest.fixture
def emitir_token():
    return emitir_token_teste
