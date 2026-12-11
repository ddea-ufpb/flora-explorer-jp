"""AC-2 (limiar e resolução) e AC-3 (falhas do provedor) com o worker real e os duplos."""

import json
from decimal import Decimal

import pytest
from apoio import adiantar, nova_tarefa, sql
from duplos import CHAVE_PLANTNET

from flora_identificacao.config import ConfiguracaoAusente
from flora_identificacao.identificar import MOTIVO_FALHA, MOTIVO_INTERROMPIDO, MOTIVO_RESOLUCAO


def identificacoes(registro_id):
    return sql(
        "SELECT resultado, especie_id, nome_sugerido, confianca, limiar, provedor, evidencia,"
        " tarefa_id FROM identificacao WHERE registro_id = %s",
        (registro_id,),
    )


def tarefa(tarefa_id):
    return sql(
        "SELECT estado, tentativas, motivo, disponivel_em FROM tarefa WHERE id = %s", (tarefa_id,)
    )[0]


def eventos_na_saida(registro_id):
    return sql(
        "SELECT destino, corpo FROM saida WHERE corpo->'dados'->>'registro_id' = %s ORDER BY 1",
        (str(registro_id),),
    )


def proxima_meia_noite_utc():
    return sql(
        "SELECT (date_trunc('day', now() AT TIME ZONE 'UTC') + interval '1 day') AT TIME ZONE 'UTC'"
    )[0][0]


def test_confianca_alta_com_especie_no_catalogo_identifica(processar, duplos) -> None:
    t = nova_tarefa()

    assert processar(duplos) == 1

    [(resultado, especie, nome, confianca, limiar, provedor, evidencia, tarefa_id)] = (
        identificacoes(t["registro_id"])
    )
    assert (resultado, especie, nome) == ("identificado", 101, "Opuntia dillenii")
    assert (confianca, limiar, provedor) == (Decimal("0.8700"), Decimal("0.7500"), "plantnet")
    assert tarefa_id == t["id"]
    assert tarefa(t["id"])[0] == "concluida"
    # Evidência: resposta bruta sem as imagens de referência (QUESTIONARIO 4.4).
    assert evidencia["results"][0]["species"]["scientificNameWithoutAuthor"] == "Opuntia dillenii"
    assert all("images" not in r for r in evidencia["results"])


def test_e1_vai_para_os_tres_destinos_com_os_campos_do_contrato(processar, duplos) -> None:
    t = nova_tarefa()
    processar(duplos)

    itens = eventos_na_saida(t["registro_id"])

    assert [destino for destino, _ in itens] == ["captura", "catalogo", "mapa"]
    envelopes = [corpo for _, corpo in itens]
    assert len({e["evento_id"] for e in envelopes}) == 1
    envelope = envelopes[0]
    assert envelope["tipo"] == "identificacao.concluida"
    assert set(envelope) == {"evento_id", "tipo", "ocorrido_em", "dados"}
    assert envelope["dados"] == {
        "registro_id": str(t["registro_id"]),
        "autor_id": str(t["autor_id"]),
        "celula_publica": "31985:1172:36557",
        "capturado_em": "2026-12-08T17:03:00+00:00",
        "resultado": "identificado",
        "especie_id": 101,
        "nome_sugerido": "Opuntia dillenii",
        "confianca": 0.87,
        "limiar": 0.75,
        "motivo": None,
    }


def test_limiar_gravado_e_o_configurado(processar, duplos, monkeypatch) -> None:
    monkeypatch.setenv("LIMIAR", "0.9")
    t = nova_tarefa()
    processar(duplos)

    [(resultado, especie, nome, confianca, limiar, *_)] = identificacoes(t["registro_id"])
    assert (resultado, especie, nome, limiar) == (
        "nao_identificado",
        None,
        "Opuntia dillenii",
        Decimal("0.9000"),
    )
    assert eventos_na_saida(t["registro_id"])[0][1]["dados"]["limiar"] == 0.9


def test_confianca_baixa_fica_nao_identificado_com_nome(processar, duplos) -> None:
    duplos.cenario_padrao = "baixa"
    t = nova_tarefa()
    processar(duplos)

    [(resultado, especie, nome, confianca, *_)] = identificacoes(t["registro_id"])
    assert (resultado, especie, nome, confianca) == (
        "nao_identificado",
        None,
        "Ipomoea imperati",
        Decimal("0.3100"),
    )
    # Abaixo do limiar o catálogo nem é consultado, e o nome não vira candidato.
    assert not [r for r in duplos.requisicoes if r.url.host == "catalogo.teste"]
    assert sql("SELECT count(*) FROM nome_sem_correspondencia") == [(0,)]


def test_sinonimo_resolvido_pela_equivalencia_do_mapa(processar, duplos) -> None:
    duplos.cenario_padrao = "sinonimo"
    t = nova_tarefa()
    processar(duplos)

    [(resultado, especie, nome, *_)] = identificacoes(t["registro_id"])
    assert (resultado, especie, nome) == ("identificado", 103, "Caesalpinia echinata")
    consultas = [
        (r.url.host, r.url.params.get("nome_cientifico") or r.url.params.get("binomio"))
        for r in duplos.requisicoes
        if r.url.host in ("catalogo.teste", "mapa.teste")
    ]
    assert consultas == [
        ("catalogo.teste", "Caesalpinia echinata"),
        ("mapa.teste", "Caesalpinia echinata"),
        ("catalogo.teste", "Paubrasilia echinata"),
    ]


def test_nome_fora_do_catalogo_vira_candidato(processar, duplos) -> None:
    duplos.cenario_padrao = "fora"
    primeira, segunda = nova_tarefa(), nova_tarefa()
    processar(duplos)

    for t in (primeira, segunda):
        [(resultado, especie, nome, confianca, *_)] = identificacoes(t["registro_id"])
        assert (resultado, especie, nome, confianca) == (
            "nao_identificado",
            None,
            "Elaeis guineensis",
            Decimal("0.9100"),
        )
    assert sql("SELECT nome, vezes FROM nome_sem_correspondencia") == [("Elaeis guineensis", 2)]


def test_404_do_provedor_fica_nao_identificado_sem_nome(processar, duplos) -> None:
    duplos.cenario_padrao = "sem_planta"
    t = nova_tarefa()
    processar(duplos)

    [(resultado, especie, nome, confianca, *_)] = identificacoes(t["registro_id"])
    assert (resultado, especie, nome, confianca) == ("nao_identificado", None, None, Decimal(0))
    dados = eventos_na_saida(t["registro_id"])[0][1]["dados"]
    assert (dados["resultado"], dados["confianca"], dados["nome_sugerido"]) == (
        "nao_identificado",
        0.0,
        None,
    )


def test_429_espera_a_meia_noite_utc_sem_gastar_tentativa(processar, duplos) -> None:
    duplos.cenario_padrao = "cota"
    t = nova_tarefa()
    processar(duplos)

    estado, tentativas, motivo, disponivel = tarefa(t["id"])
    assert (estado, tentativas, motivo) == ("pendente", 0, None)
    meia_noite = proxima_meia_noite_utc()
    assert meia_noite <= disponivel <= meia_noite.replace(minute=5, second=1)
    assert identificacoes(t["registro_id"]) == []
    assert eventos_na_saida(t["registro_id"]) == []


@pytest.mark.parametrize("cenario", ["erro", "timeout"])
def test_falha_do_provedor_tres_vezes_rejeita_com_e1(processar, duplos, cenario) -> None:
    duplos.cenario_padrao = cenario
    t = nova_tarefa()

    processar(duplos)
    estado, tentativas, _, disponivel = tarefa(t["id"])
    assert (estado, tentativas) == ("pendente", 1)
    espera = (disponivel - sql("SELECT now()")[0][0]).total_seconds()
    assert 1 <= espera <= 3  # 2 s + variação de até 50%

    adiantar()
    processar(duplos)
    estado, tentativas, _, disponivel = tarefa(t["id"])
    assert (estado, tentativas) == ("pendente", 2)
    espera = (disponivel - sql("SELECT now()")[0][0]).total_seconds()
    assert 7 <= espera <= 12  # 8 s + variação

    adiantar()
    processar(duplos)
    assert tarefa(t["id"])[:3] == ("rejeitada", 2, MOTIVO_FALHA)
    assert duplos.chamadas_plantnet == 3
    assert identificacoes(t["registro_id"]) == []
    dados = eventos_na_saida(t["registro_id"])[0][1]["dados"]
    assert (dados["resultado"], dados["confianca"], dados["especie_id"], dados["motivo"]) == (
        "rejeitado",
        None,
        None,
        MOTIVO_FALHA,
    )
    assert dados["limiar"] == 0.75
    assert len(eventos_na_saida(t["registro_id"])) == 3


def test_catalogo_fora_do_ar_reagenda_em_vez_de_nao_identificar(processar, duplos) -> None:
    duplos.fora_do_ar.add("catalogo")
    t = nova_tarefa()
    processar(duplos)

    assert tarefa(t["id"])[:2] == ("pendente", 1)
    assert identificacoes(t["registro_id"]) == []

    duplos.fora_do_ar.clear()
    adiantar()
    processar(duplos)
    assert identificacoes(t["registro_id"])[0][0] == "identificado"
    # A nova tentativa usou o palpite guardado: uma só chamada paga ao provedor.
    assert duplos.chamadas_plantnet == 1
    assert sql("SELECT usados FROM orcamento_diario") == [(1,)]


def test_catalogo_fora_do_ar_tres_vezes_rejeita_sem_chamar_de_novo(processar, duplos) -> None:
    duplos.fora_do_ar.add("catalogo")
    t = nova_tarefa()
    for _ in range(3):
        processar(duplos)
        adiantar()

    assert tarefa(t["id"])[:3] == ("rejeitada", 2, MOTIVO_RESOLUCAO)
    assert duplos.chamadas_plantnet == 1


def test_configuracao_ausente_nao_pega_tarefa(processar, duplos, monkeypatch) -> None:
    monkeypatch.delenv("MAPA_URL")
    t = nova_tarefa()

    with pytest.raises(ConfiguracaoAusente):
        processar(duplos)

    assert tarefa(t["id"])[:2] == ("pendente", 0)
    assert duplos.chamadas_plantnet == 0


def test_foto_indisponivel_conta_tentativa(processar, duplos) -> None:
    duplos.fora_do_ar.add("captura")
    t = nova_tarefa()
    processar(duplos)

    assert tarefa(t["id"])[:2] == ("pendente", 1)
    assert duplos.chamadas_plantnet == 0
    # Sem foto, o orçamento do dia não é gasto.
    assert sql("SELECT count(*) FROM orcamento_diario") == [(0,)]


def test_tarefa_de_worker_morto_e_retomada_e_conta_tentativa(processar, duplos) -> None:
    t = nova_tarefa(estado="em_andamento")
    sql("UPDATE tarefa SET disponivel_em = now() - interval '1 second' WHERE id = %s", (t["id"],))

    processar(duplos)

    assert tarefa(t["id"])[:2] == ("concluida", 1)
    assert identificacoes(t["registro_id"])[0][0] == "identificado"


def test_tarefa_em_andamento_no_prazo_nao_e_pega(processar, duplos) -> None:
    t = nova_tarefa(estado="em_andamento")
    sql("UPDATE tarefa SET disponivel_em = now() + interval '1 minute' WHERE id = %s", (t["id"],))

    assert processar(duplos) == 0
    assert duplos.chamadas_plantnet == 0


def test_retomada_que_esgota_as_tentativas_rejeita(processar, duplos) -> None:
    t = nova_tarefa(estado="em_andamento", tentativas=2)
    sql("UPDATE tarefa SET disponivel_em = now() - interval '1 second' WHERE id = %s", (t["id"],))

    processar(duplos)

    assert tarefa(t["id"])[:3] == ("rejeitada", 3, MOTIVO_INTERROMPIDO)
    assert duplos.chamadas_plantnet == 0
    assert eventos_na_saida(t["registro_id"])[0][1]["dados"]["resultado"] == "rejeitado"


def test_tarefa_apagada_durante_a_chamada_descarta_o_resultado(processar, duplos) -> None:
    t = nova_tarefa()
    original = duplos._plantnet

    async def apagar_no_meio(req):
        sql("DELETE FROM tarefa WHERE id = %s", (t["id"],))
        return await original(req)

    duplos._plantnet = apagar_no_meio
    processar(duplos)

    assert identificacoes(t["registro_id"]) == []
    assert eventos_na_saida(t["registro_id"]) == []


def test_chave_do_provedor_nao_aparece_no_log(processar, duplos, caplog) -> None:
    caplog.set_level("DEBUG")
    duplos.cenarios.extend(["erro", "alta"])
    nova_tarefa()
    processar(duplos)
    adiantar()
    processar(duplos)

    assert caplog.records
    assert CHAVE_PLANTNET not in caplog.text
    assert CHAVE_PLANTNET not in json.dumps(sql("SELECT evidencia FROM identificacao"), default=str)
