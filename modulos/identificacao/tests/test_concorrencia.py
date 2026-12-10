"""AC-4: N workers assíncronos sob semáforo e orçamento diário (QUESTIONARIO 4.7).

30 tarefas, 4 workers, semáforo 3, orçamento 20, provedor com 50–150 ms de latência:
- nunca mais de 3 chamadas simultâneas ao provedor;
- exatamente 20 chamadas; as outras 10 esperam a 00:00 UTC sem gastar tentativa;
- nenhuma tarefa processada duas vezes.
"""

import asyncio

from apoio import nova_tarefa, rodar, sql
from duplos import CHAVE_PLANTNET, PLANTNET_URL, Duplos

from flora_identificacao import trabalhadores
from flora_identificacao.provedor import PlantNet

TAREFAS = 30
WORKERS = 4
SIMULTANEAS = 3
ORCAMENTO = 20


async def _ate_esvaziar(pool, duplos: Duplos) -> dict[str, int]:
    parar = asyncio.Event()

    async def vigiar():
        # Para quando nenhuma tarefa está disponível nem em andamento.
        while True:
            await asyncio.sleep(0.05)
            async with pool.connection() as conn:
                (restantes,) = await (
                    await conn.execute(
                        "SELECT count(*) FROM tarefa WHERE estado = 'em_andamento'"
                        " OR (estado = 'pendente' AND disponivel_em <= now())"
                    )
                ).fetchone()
            if restantes == 0:
                parar.set()
                return

    async with duplos.cliente() as http:
        provedor = PlantNet(http, PLANTNET_URL, CHAVE_PLANTNET)
        vigia = asyncio.create_task(vigiar())
        contagem = await asyncio.wait_for(
            trabalhadores.rodar(
                WORKERS,
                0,
                simultaneas=SIMULTANEAS,
                pausa=0.02,
                parar=parar,
                http=http,
                identificador=provedor,
                limite_dia=ORCAMENTO,
            ),
            timeout=60,
        )
        await vigia
    return contagem


def test_workers_respeitam_semaforo_e_orcamento_sem_duplicar(limpo) -> None:
    duplos = Duplos(latencia_ms=(50, 150))
    registros = {nova_tarefa()["registro_id"] for _ in range(TAREFAS)}

    contagem = rodar(lambda pool: _ate_esvaziar(pool, duplos))

    # Semáforo: o pico observado no provedor não passa do limite (e houve concorrência de fato).
    assert duplos.pico > SIMULTANEAS  # TEMPORÁRIO: prova de vermelho
    # Orçamento: exatamente 20 chamadas no dia.
    assert duplos.chamadas_plantnet == ORCAMENTO
    assert sql("SELECT usados, limite FROM orcamento_diario") == [(ORCAMENTO, ORCAMENTO)]
    # Nenhuma tarefa duas vezes: 20 identificações de registros distintos, 20 E1 por destino.
    identificados = sql("SELECT registro_id FROM identificacao")
    assert len(identificados) == ORCAMENTO
    assert len({r for (r,) in identificados}) == ORCAMENTO
    assert {r for (r,) in identificados} <= registros
    assert sql("SELECT destino, count(*) FROM saida GROUP BY 1 ORDER BY 1") == [
        ("captura", ORCAMENTO),
        ("catalogo", ORCAMENTO),
        ("mapa", ORCAMENTO),
    ]
    # As 10 restantes esperam a 00:00 UTC, sem gastar tentativa.
    pendentes = sql(
        "SELECT tentativas, disponivel_em >= (date_trunc('day', now() AT TIME ZONE 'UTC')"
        " + interval '1 day') AT TIME ZONE 'UTC' FROM tarefa WHERE estado = 'pendente'"
    )
    assert pendentes == [(0, True)] * (TAREFAS - ORCAMENTO)
    assert sql("SELECT count(*) FROM tarefa WHERE estado = 'concluida'") == [(ORCAMENTO,)]
    # Todos os workers trabalharam.
    assert sum(contagem.values()) == TAREFAS
    assert all(feitos > 0 for feitos in contagem.values())
