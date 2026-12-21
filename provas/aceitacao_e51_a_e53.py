#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Provas de aceitação dos escapes E51, E52 e E53.

E51: pacote no formato 021 (dados.escapes_a_provar e
dados.escopo_positivo) vira plano na Governanta; campo desconhecido
recusa nomeando o campo, nunca pacote_sem_tarefa mudo.
E52: o escopo aplicado é o do pacote, não o derivado do plano;
escrita fora do escopo do pacote é recusada mesmo se o plano permitir.
E53: montar_mensagens envia o código dos símbolos citados no plano.

Cada prova roda o código real da árvore por subprocesso "python3 -I"
com sys.path.insert explícito, sem rede. Saída: uma linha por escape,
"CONFIRMADO | E<n> | <causa>", "NAO CONFIRMADO | E<n>" ou
"NAO RODOU | E<n> | <motivo>". Sai 1 se algum se confirmar ou não
rodar; sai 0 contra a árvore corrigida.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def rodar_codigo(codigo, timeout=300):
    processo = subprocess.run(
        [sys.executable, "-I", "-c", codigo, str(RAIZ)],
        cwd=str(RAIZ), capture_output=True, text=True, timeout=timeout)
    for linha in reversed((processo.stdout or "").strip().splitlines()):
        try:
            return json.loads(linha), processo
        except ValueError:
            continue
    return None, processo


CABECALHO = """
import json
import os
import sys

RAIZ = sys.argv[1]
for caminho in (RAIZ, os.path.join(RAIZ, "prototipo"),
                os.path.join(RAIZ, "kernel")):
    if caminho not in sys.path:
        sys.path.insert(0, caminho)


def emitir(dados):
    print(json.dumps(dados, ensure_ascii=False))
"""


def prova_e51():
    codigo = CABECALHO + """
try:
    import governanta_github as governanta
except Exception as erro:
    emitir({"erro_importacao": "%s: %s" % (type(erro).__name__, erro)})
    raise SystemExit(3)

pacote_real = json.load(open(os.path.join(
    RAIZ, "prototipo/rodadas/pacote-muse.json"), encoding="utf-8"))
plano_real, recusas_real = governanta.planejar(pacote_real)
pacote = {"tarefa": "rodada-e51", "dados": {
    "escapes_a_provar": {"E51": "prototipo/governanta_github.py::planejar recusa"},
    "escopo_positivo": {"arquivos": ["prototipo/novo.py",
        "testes/test_aceitacao_rodada_e51.py"],
        "criterio_aceitacao": "testes verdes"}}, "instrucoes": "x"}
plano, recusas = governanta.planejar(pacote)
plano_desc, recusas_desc = governanta.planejar(
    {"tarefa": "r", "dados": {"campo_inventado": 1}, "instrucoes": "x"})
emitir({"real_plano": plano_real is not None,
        "real_recusas": recusas_real,
        "plano": plano is not None, "recusas": recusas,
        "desc_plano": plano_desc is not None, "desc_recusas": recusas_desc})
"""
    dados, processo = rodar_codigo(codigo)
    if not dados or "plano" not in dados:
        motivo = (dados or {}).get("erro_importacao") or (
            "subprocesso sem resultado: " + (processo.stderr or "")[-300:])
        return "NAO RODOU", motivo
    confirmadas = []
    if not dados["real_plano"]:
        confirmadas.append("pacote real 021 vira plano=None: %s"
                           % dados["real_recusas"])
    if not dados["plano"]:
        confirmadas.append("pacote válido com escapes_a_provar e "
                           "escopo_positivo vira plano=None: %s"
                           % dados["recusas"])
    desc = dados["desc_recusas"][0] if dados["desc_recusas"] else {}
    if dados["desc_plano"] or "dados.campo_inventado" not in str(
            desc.get("detalhe", "")):
        confirmadas.append("campo desconhecido não é nomeado na recusa: %s"
                           % dados["desc_recusas"])
    if confirmadas:
        return "CONFIRMADO", "; ".join(confirmadas)
    return "NAO CONFIRMADO", ""


def prova_e52():
    codigo = CABECALHO + """
import tempfile
from pathlib import Path

try:
    import governanta_github as governanta
except Exception as erro:
    emitir({"erro_importacao": "%s: %s" % (type(erro).__name__, erro)})
    raise SystemExit(3)

pacote = {"tarefa": "rodada-e52", "dados": {
    "escapes_a_provar": {"E52": "prototipo/novo.py:1 escopo"},
    "escopo_positivo": {"arquivos": ["prototipo/novo.py",
        "testes/test_aceitacao_rodada_e52.py"],
        "criterio_aceitacao": "ok"},
    "plano": {"tarefas": [{"id": "t1", "descricao": "x",
        "arquivos": ["prototipo/novo.py", "prototipo/outro.py"],
        "simbolos": []}],
        "arquivo_testes": "testes/test_aceitacao_rodada_e52.py"}},
    "instrucoes": "x"}
plano, recusas = governanta.planejar(pacote)

pacote_ok = {"tarefa": "rodada-e52b", "dados": {
    "escapes": {"E52": "prototipo/novo.py:1 escopo"},
    "escopo_positivo": {"arquivos": ["prototipo/novo.py",
        "testes/test_aceitacao_rodada_e52b.py"],
        "criterio_aceitacao": "ok"}}, "instrucoes": "x"}
plano_ok, _ = governanta.planejar(pacote_ok)
eng = governanta._carregar("_p52", "engenharia_plano.py")
pac_eng = governanta.pacote_de_engenharia(
    {"tarefa": "rodada-larga", "dados": {"escapes": {"E1": "prototipo/novo.py:1 x"}},
     "instrucoes": "x"})
pac_eng["tarefas"] = [{"id": "t1", "descricao": "x",
    "arquivos": ["prototipo/novo.py", "prototipo/outro.py"],
    "simbolos": [], "fichas": [], "depende_de": []}]
plano_largo = eng.montar_plano(pac_eng, [], governanta.simbolos_reais())
tmp = Path(tempfile.mkdtemp(prefix="prova-e52-"))
recusou_construir = False
try:
    governanta.construir(pacote_ok, {}, "desenho",
        ambiente={"GROQ_API_KEY": "k"}, abrir=lambda *a: (404, ""),
        raiz=tmp, executar=lambda *a, **k: type("P", (), {
            "returncode": 0, "stdout": "", "stderr": ""})(),
        plano=plano_largo)
except governanta.ErroGovernanta:
    recusou_construir = True
emitir({"plano_declarado": plano is not None, "recusas": recusas,
        "recusou_construir": recusou_construir,
        "outro_escrito": (tmp / "prototipo/outro.py").exists()})
"""
    dados, processo = rodar_codigo(codigo)
    if not dados or "recusas" not in dados:
        motivo = (dados or {}).get("erro_importacao") or (
            "subprocesso sem resultado: " + (processo.stderr or "")[-300:])
        return "NAO RODOU", motivo
    confirmadas = []
    if dados["plano_declarado"]:
        confirmadas.append("plano com arquivo fora do escopo do pacote "
                           "foi aprovado")
    if not dados["recusou_construir"] or dados["outro_escrito"]:
        confirmadas.append("construir aceitou plano que o pacote não "
                           "permite")
    if confirmadas:
        return "CONFIRMADO", "; ".join(confirmadas)
    return "NAO CONFIRMADO", ""


def prova_e53():
    codigo = CABECALHO + """
try:
    import governanta_github as governanta
except Exception as erro:
    emitir({"erro_importacao": "%s: %s" % (type(erro).__name__, erro)})
    raise SystemExit(3)

pacote = {"tarefa": "rodada-e53", "dados": {
    "escapes": {"E53": "prototipo/governanta_github.py::planejar sem assinatura"}},
    "instrucoes": "x"}
plano, recusas = governanta.planejar(pacote)
if plano is None:
    emitir({"sem_plano": recusas})
    raise SystemExit(0)
mensagens = governanta.montar_mensagens(pacote, {}, "desenho", plano=plano)
texto = "\\n".join(m["content"] for m in mensagens)
emitir({"assinatura": "def planejar(pacote, raiz=RAIZ):" in texto,
        "corpo": "pacote_de_engenharia(pacote)" in texto})
"""
    dados, processo = rodar_codigo(codigo)
    if not dados or ("assinatura" not in dados and "sem_plano" not in dados):
        motivo = (dados or {}).get("erro_importacao") or (
            "subprocesso sem resultado: " + (processo.stderr or "")[-300:])
        return "NAO RODOU", motivo
    if "sem_plano" in dados:
        return "NAO RODOU", "plano não gerado: %s" % dados["sem_plano"]
    if not dados["assinatura"] or not dados["corpo"]:
        return "CONFIRMADO", ("montar_mensagens não envia o código do "
                              "símbolo citado no plano")
    return "NAO CONFIRMADO", ""


def main():
    provas = [("E51", prova_e51), ("E52", prova_e52), ("E53", prova_e53)]
    saiu_1 = False
    for nome, prova in provas:
        try:
            estado, causa = prova()
        except subprocess.TimeoutExpired:
            estado, causa = "NAO RODOU", "subprocesso estourou o prazo"
        except Exception as erro:
            estado, causa = "NAO RODOU", "%s: %s" % (type(erro).__name__, erro)
        if estado == "NAO CONFIRMADO":
            print("NAO CONFIRMADO | %s" % nome)
        else:
            print("%s | %s | %s" % (estado, nome, causa))
            saiu_1 = True
    return 1 if saiu_1 else 0


if __name__ == "__main__":
    raise SystemExit(main())
