#!/usr/bin/env python3
"""Trabalho 2 · Etapa 2 — enriquecedor: "estas duas ocorrências são da mesma espécie?"

O modelo local (Ollama) só recebe os pares que nenhuma regra resolve (metodo = "modelo" em
itens.jsonl, gerado por pares.py): pelo menos um dos nomes está fora do catálogo REFLORA da PB.
Pares com os dois nomes no catálogo são decididos por regra em pares.py, sem modelo.

Laço escrito à mão (§5.3), sem framework de agente:
  para cada par → histórico [sistema, par] → até MAX_PASSOS chamadas →
  ferramenta da lista branca | registrar (encerra) | estourou o teto → NÃO RESOLVIDO.

Uso:
  python3 enriquecedor.py --spec pobre --itens gabarito --rodada exec1-pobre
  python3 enriquecedor.py --spec boa   --itens gabarito --rodada exec2-boa
  python3 enriquecedor.py --spec boa   --itens modelo   --rodada producao-boa
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import hashlib
import json
import platform
import subprocess
import time
import unicodedata
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CORPUS = AQUI.parent / "coleta" / "corpus.jsonl"
CATALOGO = AQUI.parent.parent / "catalogo" / "coleta" / "especies_pb.jsonl"
OLLAMA = "http://localhost:11434"
DECISOES = ("sim", "nao", "indeterminado")
CONFIANCAS = ("alta", "media", "baixa")


def _jsonl(p: Path) -> list[dict]:
    with p.open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def _sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def binomio_de(nome: str) -> str:
    """'Genus epithet Autor' → 'Genus epithet' (mantém var./subsp./f.). Mesma regra de pares.py."""
    t = " ".join(str(nome).split()).split()
    if len(t) >= 4 and t[2] in ("var.", "subsp.", "f."):
        return " ".join(t[:4])
    return " ".join(t[:2])


# --------------------------------------------------------------------------- referência (lida de arquivo)
class Referencia:
    def __init__(self, arquivo_regras: str | None):
        self.catalogo: dict[str, dict] = {}            # binômio (aceito ou sinônimo) → espécie REFLORA
        self.status: dict[str, str] = {}
        for e in _jsonl(CATALOGO):
            b = binomio_de(e["nome_cientifico"])
            self.catalogo[b], self.status[b] = e, "aceito"
        for e in _jsonl(CATALOGO):
            for s in e["sinonimos"]:
                b = binomio_de(s)
                if b not in self.catalogo:
                    self.catalogo[b], self.status[b] = e, "sinonimo"
        self.gbif: dict[str, dict] = {}                 # binômio → opinião do GBIF + contagem em JP
        for it in _jsonl(CORPUS):
            c = it["campos"]
            g = self.gbif.setdefault(c["binomio"], {"nome_aceito_gbif": c["nome_aceito_gbif"],
                                                    "especie_aceita_gbif": c["especie_gbif"],
                                                    "status_gbif": c["status_taxonomico_gbif"],
                                                    "familia": c["familia"], "ocorrencias_em_jp": 0})
            g["ocorrencias_em_jp"] += 1
        self.regras = (AQUI / arquivo_regras).read_text(encoding="utf-8") if arquivo_regras else None
        self._chaves = {self._k(b): b for b in self.catalogo}

    @staticmethod
    def _k(nome: str) -> str:
        return _sem_acento(binomio_de(nome)).lower()

    def _achar(self, nome: str) -> str | None:
        return self._chaves.get(self._k(nome))

    # ---- ferramentas de domínio
    def consultar_catalogo(self, nome: str) -> dict:
        b = self._achar(nome)
        if b is None:
            saida = {"nome": binomio_de(nome), "no_catalogo_pb": False,
                     "aviso": "nome fora do catálogo REFLORA da PB; isso não prova que seja outra espécie"}
        else:
            e = self.catalogo[b]
            saida = {"nome": b, "no_catalogo_pb": True, "status": self.status[b],
                     "nome_aceito_reflora": e["nome_cientifico"], "fonte_reflora_id": e["fonte_reflora_id"],
                     "familia": e["familia"], "sinonimos": e["sinonimos"][:12]}
        if self.regras:
            saida["regras_desempate"] = self.regras
        return saida

    def consultar_gbif(self, nome: str) -> dict:
        b = binomio_de(nome)
        g = self.gbif.get(b)
        if g is None:
            k = self._k(nome)
            b = next((x for x in self.gbif if _sem_acento(x).lower() == k), None)
            g = self.gbif.get(b) if b else None
        if g is None:
            return {"erro": f"'{binomio_de(nome)}' não aparece nas ocorrências de JP"}
        return {"nome": b, **g}

    def buscar_semelhante(self, nome: str, limite: int = 5) -> dict:
        limite = max(1, min(int(limite), 10))
        alvo = self._k(nome)
        perto = difflib.get_close_matches(alvo, list(self._chaves), n=limite + 1, cutoff=0.75)
        return {"nome": binomio_de(nome), "semelhantes_no_catalogo_pb": [
            {"nome": self._chaves[k], "status": self.status[self._chaves[k]],
             "nome_aceito_reflora": self.catalogo[self._chaves[k]]["nome_cientifico"]}
            for k in perto if k != alvo][:limite]}


# --------------------------------------------------------------------------- contrato de ferramentas
def montar_tools(spec: dict) -> list[dict]:
    d = spec["descricoes"]

    def f(nome, props, req):
        return {"type": "function", "function": {"name": nome, "description": d[nome],
                "parameters": {"type": "object", "properties": props, "required": req}}}

    return [
        f("consultar_catalogo", {"nome": {"type": "string", "description": "nome científico de UMA ocorrência"}}, ["nome"]),
        f("consultar_gbif", {"nome": {"type": "string", "description": "nome científico de UMA ocorrência"}}, ["nome"]),
        f("buscar_semelhante", {"nome": {"type": "string"},
                                "limite": {"type": "integer", "description": "máximo de nomes (1–10)"}}, ["nome"]),
        f("registrar", {
            "mesma_especie": {"type": "string", "enum": list(DECISOES)},
            "confianca": {"type": "string", "enum": list(CONFIANCAS)},
            "justificativa": {"type": "string", "description": "uma frase: qual evidência decidiu"},
        }, ["mesma_especie", "confianca"]),
    ]


# --------------------------------------------------------------------------- normalização de argumentos
def _norm_txt(v: str) -> str:
    return _sem_acento(" ".join(v.split()).strip().strip("'\"")).lower()


def normalizar_args(bruto) -> dict:
    """Argumentos chegam como dict ou string JSON. Parser json, nunca eval nem shell."""
    if isinstance(bruto, str):
        try:
            bruto = json.loads(bruto) if bruto.strip() else {}
        except json.JSONDecodeError:
            return {"_erro": "argumentos não são JSON válido"}
    if not isinstance(bruto, dict):
        return {"_erro": "argumentos não são um objeto"}
    args = {k: (" ".join(v.split()) if isinstance(v, str) else v) for k, v in bruto.items()}
    if isinstance(args.get("mesma_especie"), bool):
        args["mesma_especie"] = "sim" if args["mesma_especie"] else "nao"
    if isinstance(args.get("mesma_especie"), str):
        m = _norm_txt(args["mesma_especie"])
        args["mesma_especie"] = {"yes": "sim", "true": "sim", "no": "nao", "false": "nao", "não": "nao"}.get(m, m)
        if args["mesma_especie"].startswith("indetermin"):
            args["mesma_especie"] = "indeterminado"
    if isinstance(args.get("confianca"), str):
        args["confianca"] = _norm_txt(args["confianca"])
    return args


# --------------------------------------------------------------------------- modelo
def chamar(modelo: str, historico: list[dict], tools: list[dict], think: bool, seed: int) -> dict:
    corpo = {"model": modelo, "messages": historico, "tools": tools, "stream": False, "think": think,
             "options": {"temperature": 0, "seed": seed}}
    req = urllib.request.Request(f"{OLLAMA}/api/chat", data=json.dumps(corpo).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.load(r)["message"]


# --------------------------------------------------------------------------- laço
def processar(item: dict, ref: Referencia, spec: dict, tools: list[dict], cfg: argparse.Namespace) -> tuple[dict, list]:
    executores = {  # LISTA BRANCA: só estas executam; registrar é tratado à parte
        "consultar_catalogo": lambda a: ref.consultar_catalogo(str(a["nome"])),
        "consultar_gbif": lambda a: ref.consultar_gbif(str(a["nome"])),
        "buscar_semelhante": lambda a: ref.buscar_semelhante(str(a["nome"]), a.get("limite", 5)),
    }
    obrigatorios = {t["function"]["name"]: t["function"]["parameters"]["required"] for t in tools}
    a, b = item["campos"]["a"], item["campos"]["b"]
    pergunta = (f"Ocorrência A: {a['nomes_publicados'][0]}\n"
                f"Ocorrência B: {b['nomes_publicados'][0]}\n"
                "As duas ocorrências são da mesma espécie?")
    historico = [{"role": "system", "content": spec["sistema"]}, {"role": "user", "content": pergunta}]
    chamadas, invalidas, sem_tool = [], 0, 0
    t0 = time.monotonic()
    resultado, passo = None, 0
    for passo in range(1, cfg.max_passos + 1):
        msg = chamar(cfg.modelo, historico, tools, cfg.think, cfg.seed)
        historico.append({k: msg[k] for k in ("role", "content", "tool_calls") if k in msg})
        calls = msg.get("tool_calls") or []
        if not calls:
            sem_tool += 1
            historico.append({"role": "user", "content": "Responda chamando uma ferramenta. Para encerrar, chame registrar."})
            continue
        for call in calls:
            nome = call.get("function", {}).get("name", "")
            args = normalizar_args(call.get("function", {}).get("arguments", {}))
            chamadas.append({"passo": passo, "ferramenta": nome, "args": args})
            if "_erro" in args:
                saida = {"erro": args["_erro"]}
            elif nome not in obrigatorios:
                saida = {"erro": f"ferramenta '{nome}' não existe; use uma de {sorted(obrigatorios)}"}
            elif faltando := [p for p in obrigatorios[nome] if p not in args]:
                saida = {"erro": f"faltam parâmetros obrigatórios: {faltando}"}
            elif nome == "registrar":
                if args["mesma_especie"] not in DECISOES:
                    saida = {"erro": f"mesma_especie deve ser um de {list(DECISOES)}"}
                elif args["confianca"] not in CONFIANCAS:
                    saida = {"erro": f"confianca deve ser um de {list(CONFIANCAS)}"}
                else:
                    resultado = {"mesma_especie": args["mesma_especie"], "confianca": args["confianca"],
                                 "justificativa": args.get("justificativa", "")}
                    break
            else:
                try:
                    saida = executores[nome](args)
                except (KeyError, TypeError, ValueError) as e:
                    saida = {"erro": f"argumentos inválidos: {e}"}
            if "erro" in saida:
                invalidas += 1
            historico.append({"role": "tool", "tool_name": nome, "content": json.dumps(saida, ensure_ascii=False)})
        if resultado:
            break

    linha = {
        "id": item["id"], "texto": item["texto"],
        "resolvido": resultado is not None,
        "mesma_especie": resultado["mesma_especie"] if resultado else None,
        "confianca": resultado["confianca"] if resultado else None,
        "justificativa": resultado["justificativa"] if resultado else None,
        "motivo_nao_resolvido": None if resultado else f"estourou o teto de {cfg.max_passos} passos sem registrar válido",
        "formato_valido": resultado is not None,
        "passos": passo, "chamadas_invalidas": invalidas, "respostas_sem_ferramenta": sem_tool,
        "tempo_s": round(time.monotonic() - t0, 2), "chamadas": chamadas,
    }
    return linha, historico


# --------------------------------------------------------------------------- execução
def digest_modelo(modelo: str) -> str | None:
    try:
        with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=10) as r:
            for m in json.load(r)["models"]:
                if m["name"] == modelo:
                    return m["digest"]
    except OSError:
        return None
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True, choices=["pobre", "boa"])
    ap.add_argument("--itens", required=True, choices=["gabarito", "modelo", "fumaca"])
    ap.add_argument("--rodada", required=True, help="nome da pasta em execucoes/")
    ap.add_argument("--modelo", default="qwen3:1.7b")
    ap.add_argument("--max-passos", type=int, default=8)
    ap.add_argument("--think", action="store_true", help="liga o modo thinking (padrão: desligado)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--limite", type=int, default=0, help="processa só os N primeiros (teste)")
    cfg = ap.parse_args()
    if cfg.modelo.endswith(":latest") or ":" not in cfg.modelo:
        raise SystemExit("modelo precisa de tag explícita (nada de :latest)")

    spec_path = AQUI / "especificacoes" / f"{cfg.spec}.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    ref = Referencia(spec["arquivo_regras"])
    tools = montar_tools(spec)

    todos = {it["id"]: it for it in _jsonl(AQUI / "itens.jsonl")}
    if cfg.itens == "gabarito":
        itens = [todos[g["id"]] for g in _jsonl(AQUI / "gabarito.jsonl")]
    elif cfg.itens == "fumaca":  # teste do laço só com pares FORA do gabarito
        no_gab = {g["id"] for g in _jsonl(AQUI / "gabarito.jsonl")}
        itens = [it for it in todos.values() if it["metodo"] == "modelo" and it["id"] not in no_gab]
    else:
        itens = [it for it in todos.values() if it["metodo"] == "modelo"]
    if cfg.limite:
        itens = itens[: cfg.limite]

    pasta = AQUI / "execucoes" / cfg.rodada
    pasta.mkdir(parents=True, exist_ok=True)
    arquivos_spec = [spec_path] + ([AQUI / spec["arquivo_regras"]] if spec["arquivo_regras"] else [])
    meta = {
        "rodada": cfg.rodada, "spec": cfg.spec, "itens": cfg.itens, "n_itens": len(itens),
        "modelo": cfg.modelo, "digest_modelo": digest_modelo(cfg.modelo),
        "temperature": 0, "seed": cfg.seed, "think": cfg.think, "max_passos": cfg.max_passos,
        "sha256_spec": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in arquivos_spec},
        "git_commit": subprocess.run(["git", "rev-parse", "HEAD"], cwd=AQUI, capture_output=True, text=True).stdout.strip(),
        "maquina": {"so": platform.platform(), "cpu": _cpu(), "nucleos": _nucleos(), "ram_gb": _ram_gb(),
                    "gpu": "nenhuma (máquina virtual, adaptador VMware SVGA II; inferência só em CPU)"},
        "inicio": dt.datetime.now().isoformat(timespec="seconds"),
        "observacao": "temperature 0 e seed fixa; mesmo assim a saída pode variar entre rodadas (threads/CPU).",
    }
    t0 = time.monotonic()
    with (pasta / "saida.jsonl").open("w", encoding="utf-8") as fs, (pasta / "transcricoes.jsonl").open("w", encoding="utf-8") as ft:
        for n, item in enumerate(itens, 1):
            linha, historico = processar(item, ref, spec, tools, cfg)
            fs.write(json.dumps(linha, ensure_ascii=False) + "\n"); fs.flush()
            ft.write(json.dumps({"id": item["id"], "historico": historico}, ensure_ascii=False) + "\n"); ft.flush()
            r = linha["mesma_especie"] or "NÃO RESOLVIDO"
            print(f"[{n}/{len(itens)}] {item['texto']} → {r} ({linha['confianca']}) · {linha['passos']} passos · {linha['tempo_s']}s", flush=True)
    meta["fim"] = dt.datetime.now().isoformat(timespec="seconds")
    meta["tempo_total_s"] = round(time.monotonic() - t0, 1)
    (pasta / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _cpu() -> str:
    try:
        for l in Path("/proc/cpuinfo").read_text().splitlines():
            if l.startswith("model name"):
                return l.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor()


def _nucleos() -> int:
    import os
    return os.cpu_count() or 0


def _ram_gb() -> float | None:
    try:
        kb = int(Path("/proc/meminfo").read_text().split()[1])
        return round(kb / 1024 / 1024, 1)
    except (OSError, ValueError, IndexError):
        return None


if __name__ == "__main__":
    main()
