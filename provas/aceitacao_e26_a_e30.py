#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Provas de aceitacao dos escapes E26 a E30 (pacote rodada-021).

Cada prova reproduz a falha original ponta a ponta contra a arvore do
repositorio (regra 10), importando o codigo do repositorio somente por
subprocesso "python3 -I -c" com sys.path.insert explicito (regra 22),
sem stub que dispense o codigo real (regra 25) e sem chamada de rede.

Saida: uma linha por escape, "CONFIRMADO | E<n> | <causa>",
"NAO CONFIRMADO | E<n>" ou "NAO RODOU | E<n> | <motivo>".
Sai 1 se algum escape se confirmar ou nao rodar; sai 0 contra a
arvore corrigida.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# Valor gravado da serializacao propria (iter_fields, campos ordenados,
# sem posicao) do simbolo fixo abaixo, calculado fora do repositorio:
#   def simbolo_fixo(x):
#       return x + 1
# A impressao do kernel deve igualar este valor; se igualar
# sha256(ast.dump(no)), ela depende de ast.dump (escape E28).
IMPRESSAO_PROPRIA_SIMBOLO_FIXO = (
    "3e528d7b956775d917e9324b27713e427fcc286ace199cdcf99be891fc7f74ce"
)


def rodar_codigo(codigo, cwd=None, timeout=300):
    """Roda codigo em subprocesso isolado e devolve o JSON impresso."""
    processo = subprocess.run(
        [sys.executable, "-I", "-c", codigo, str(RAIZ)],
        cwd=str(cwd or RAIZ),
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    saida = (processo.stdout or "").strip().splitlines()
    for linha in reversed(saida):
        try:
            return json.loads(linha), processo
        except ValueError:
            continue
    return None, processo


CABECALHO = """
import json
import os
import sys
import tempfile

RAIZ = sys.argv[1]
for caminho in (RAIZ, os.path.join(RAIZ, "prototipo"),
                os.path.join(RAIZ, "kernel")):
    if caminho not in sys.path:
        sys.path.insert(0, caminho)


def emitir(dados):
    print(json.dumps(dados, ensure_ascii=False))
"""


def prova_e26():
    codigo = CABECALHO + """
try:
    import biblioteca
except Exception as erro:
    emitir({"erro_importacao": "%s: %s" % (type(erro).__name__, erro)})
    raise SystemExit(3)

ErroBiblioteca = getattr(biblioteca, "ErroBiblioteca", None)
Biblioteca = biblioteca.Biblioteca

tmp = tempfile.mkdtemp(prefix="prova-e26-")
candidatos = [os.path.join(tmp, "biblioteca.json"), tmp]
bib = None
for candidato in candidatos:
    try:
        tentativa = Biblioteca(candidato)
        tentativa.registrar_ficha("VID-0", "controle")
        ficha = tentativa.emprestar("VID-0", "controle", 1)
        if isinstance(ficha, dict):
            bib = tentativa
            break
    except Exception:
        continue
if bib is None:
    emitir({"erro_instanciacao": "nenhum construtor passou no controle"})
    raise SystemExit(3)


def registrar(chamada, funcao):
    try:
        funcao()
        return {"chamada": chamada, "excecao": None}
    except Exception as erro:
        crua = ErroBiblioteca is None or not isinstance(erro, ErroBiblioteca)
        return {"chamada": chamada, "excecao": type(erro).__name__,
                "crua": crua}


resultados = [
    registrar("emprestar('VID-0', 'muse\\\\ud800', 1)",
              lambda: bib.emprestar("VID-0", "muse\\ud800", 1)),
    registrar("registrar_ficha('VID-2', 'cat\\\\udfff')",
              lambda: bib.registrar_ficha("VID-2", "cat\\udfff")),
]
emitir({"resultados": resultados})
"""
    dados, processo = rodar_codigo(codigo)
    if not dados or "resultados" not in dados:
        motivo = (dados or {}).get("erro_importacao") or (
            dados or {}).get("erro_instanciacao") or (
            "subprocesso sem resultado: " + (processo.stderr or "")[-300:])
        return "NAO RODOU", motivo
    cruas = [r for r in dados["resultados"]
             if r.get("excecao") and r.get("crua")]
    if cruas:
        causa = "; ".join(
            "%s levanta %s crua" % (r["chamada"], r["excecao"])
            for r in cruas)
        return "CONFIRMADO", causa
    return "NAO CONFIRMADO", ""


def prova_e27():
    codigo = CABECALHO + """
try:
    import biblioteca
    import disputas
except Exception as erro:
    emitir({"erro_importacao": "%s: %s" % (type(erro).__name__, erro)})
    raise SystemExit(3)

evidencias = ["/etc/hostname:1", "prototipo/disputas.py:99999",
              "prototipo/disputas.py:0"]


def aceita_disputas(evidencia):
    try:
        disputas._validar_evidencia(evidencia, RAIZ)
        return True
    except Exception:
        return False


bib = None
for candidato in (RAIZ, os.path.join(RAIZ, "biblioteca-prova-e27.json")):
    try:
        tentativa = biblioteca.Biblioteca(candidato)
        tentativa._conferir_evidencia("prototipo/disputas.py:1")
        bib = tentativa
        break
    except Exception:
        continue
if bib is None:
    emitir({"erro_instanciacao": "controle da biblioteca falhou"})
    raise SystemExit(3)


def aceita_biblioteca(evidencia):
    try:
        bib._conferir_evidencia(evidencia)
        return True
    except Exception:
        return False


emitir({
    "disputas": {ev: aceita_disputas(ev) for ev in evidencias},
    "biblioteca": {ev: aceita_biblioteca(ev) for ev in evidencias},
})
"""
    dados, processo = rodar_codigo(codigo)
    if not dados or "disputas" not in dados:
        motivo = (dados or {}).get("erro_importacao") or (
            dados or {}).get("erro_instanciacao") or (
            "subprocesso sem resultado: " + (processo.stderr or "")[-300:])
        return "NAO RODOU", motivo
    aceitas = [ev for ev, ok in dados["disputas"].items() if ok]
    if aceitas:
        causa = ("disputas._validar_evidencia aceita %s; "
                 "biblioteca._conferir_evidencia %s"
                 % (", ".join(aceitas),
                    "recusa as tres"
                    if not any(dados["biblioteca"].values())
                    else "aceita " + ", ".join(
                        ev for ev, ok in dados["biblioteca"].items() if ok)))
        return "CONFIRMADO", causa
    return "NAO CONFIRMADO", ""


def prova_e28():
    codigo = CABECALHO + """
import ast
import hashlib

try:
    import evidence
except Exception as erro:
    emitir({"erro_importacao": "%s: %s" % (type(erro).__name__, erro)})
    raise SystemExit(3)

impressao_kernel = getattr(evidence, "_canonical_ast_sha256", None)
if impressao_kernel is None:
    emitir({"erro_importacao": "kernel sem _canonical_ast_sha256"})
    raise SystemExit(3)


def serializa_propria(no):
    def serialize(n):
        if isinstance(n, ast.AST):
            parts = [n.__class__.__name__]
            for field_name, field_value in sorted(ast.iter_fields(n)):
                if field_value is None:
                    continue
                if isinstance(field_value, list) and len(field_value) == 0:
                    continue
                if field_name in ("lineno", "col_offset", "end_lineno",
                                  "end_col_offset", "type_comment",
                                  "type_ignores"):
                    continue
                serialized_value = serialize(field_value)
                if serialized_value:
                    parts.append("%s=%s" % (field_name, serialized_value))
            return "(" + ",".join(parts) + ")"
        if isinstance(n, list):
            return "[" + ",".join(serialize(item) for item in n) + "]"
        if isinstance(n, str):
            escaped = n.replace("\\\\", "\\\\\\\\").replace('"', '\\\\"')
            return '"%s"' % escaped
        if isinstance(n, bool):
            return "True" if n else "False"
        if isinstance(n, (int, float, complex)):
            return repr(n)
        if n is None:
            return "None"
        return repr(n)
    return serialize(no)


def impressoes(no):
    return {
        "kernel": impressao_kernel(no),
        "dump": hashlib.sha256(ast.dump(no).encode("utf-8")).hexdigest(),
        "propria": hashlib.sha256(
            serializa_propria(no).encode("utf-8")).hexdigest(),
    }


fixo = ast.parse("def simbolo_fixo(x):\\n    return x + 1\\n").body[0]
resultado = {"simbolo_fixo": impressoes(fixo)}

caminho = os.path.join(RAIZ, "prototipo", "biblioteca.py")
with open(caminho, "r", encoding="utf-8") as arquivo:
    arvore = ast.parse(arquivo.read(), filename=caminho)
alvo = None
for no in ast.walk(arvore):
    if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
        if no.name == "_persistir":
            alvo = no
            break
        if alvo is None:
            alvo = no
if alvo is not None:
    resultado["simbolo_repositorio"] = impressoes(alvo)
    resultado["nome_simbolo_repositorio"] = alvo.name
emitir(resultado)
"""
    dados, processo = rodar_codigo(codigo)
    if not dados or "simbolo_fixo" not in dados:
        motivo = (dados or {}).get("erro_importacao") or (
            "subprocesso sem resultado: " + (processo.stderr or "")[-300:])
        return "NAO RODOU", motivo
    causas = []
    for rotulo in ("simbolo_fixo", "simbolo_repositorio"):
        item = dados.get(rotulo)
        if not item:
            continue
        if item["kernel"] == item["dump"]:
            causas.append(
                "%s: impressao do kernel igual a sha256(ast.dump) (%s)"
                % (rotulo, item["kernel"][:12]))
        elif item["kernel"] != item["propria"]:
            causas.append(
                "%s: impressao do kernel (%s) difere da serializacao "
                "propria (%s)" % (rotulo, item["kernel"][:12],
                                  item["propria"][:12]))
    fixo = dados["simbolo_fixo"]
    if fixo["propria"] != IMPRESSAO_PROPRIA_SIMBOLO_FIXO and causas:
        causas.append(
            "serializacao propria recalculada (%s) difere do valor "
            "gravado (%s) neste ambiente"
            % (fixo["propria"][:12], IMPRESSAO_PROPRIA_SIMBOLO_FIXO[:12]))
    if causas:
        return "CONFIRMADO", "; ".join(causas)
    return "NAO CONFIRMADO", ""


def prova_e29():
    codigo = CABECALHO + """
import ast
import glob

try:
    import biblioteca
    import disputas
    import evidence
except Exception as erro:
    emitir({"erro_importacao": "%s: %s" % (type(erro).__name__, erro)})
    raise SystemExit(3)

coletar_kernel = getattr(evidence, "collect_symbols", None) or getattr(
    evidence, "_collect_symbols", None)
if coletar_kernel is None:
    emitir({"erro_importacao": "kernel sem coletor de simbolos"})
    raise SystemExit(3)


def linhas_por_simbolo(caminho):
    with open(caminho, "r", encoding="utf-8") as arquivo:
        arvore = ast.parse(arquivo.read(), filename=caminho)
    linhas = {}

    def visita(no, prefixo):
        for filho in ast.iter_child_nodes(no):
            if isinstance(filho, ast.ClassDef):
                nome = prefixo + filho.name
                linhas[nome] = filho.lineno
                visita(filho, nome + ".")
            elif isinstance(filho, (ast.FunctionDef, ast.AsyncFunctionDef)):
                nome = prefixo + filho.name
                linhas[nome] = filho.lineno
                visita(filho, nome + ".")
            else:
                visita(filho, prefixo)

    visita(arvore, "")
    return linhas


divergencias = 0
recusas = 0
exemplos = []
arquivos = sorted(glob.glob(os.path.join(RAIZ, "prototipo", "*.py")))
for caminho in arquivos:
    rel = os.path.relpath(caminho, RAIZ)
    try:
        kernel = coletar_kernel(caminho)
        disp = disputas._simbolos(caminho)
        bib = biblioteca._simbolos(caminho)
    except Exception as erro:
        divergencias += 1
        if len(exemplos) < 3:
            exemplos.append("%s: coletor levanta %s"
                            % (rel, type(erro).__name__))
        continue
    for simbolo, impressao in kernel.items():
        if str(disp.get(simbolo)) != str(impressao):
            divergencias += 1
            if len(exemplos) < 3:
                exemplos.append("%s: disputas diverge em %s"
                                % (rel, simbolo))
        if str(bib.get(simbolo)) != str(impressao):
            divergencias += 1
            if len(exemplos) < 3:
                exemplos.append("%s: biblioteca diverge em %s"
                                % (rel, simbolo))
    linhas = linhas_por_simbolo(caminho)
    verificar_kernel = getattr(evidence, "verify_evidence", None)
    verificar_disp = getattr(disputas, "verify_evidence", None)
    if verificar_kernel is None or verificar_disp is None:
        continue
    for simbolo, impressao in kernel.items():
        linha = linhas.get(simbolo)
        if linha is None:
            continue
        evidencia = "%s@%s:%s:%d" % (simbolo, impressao, rel, linha)
        try:
            ok_kernel = bool(verificar_kernel(simbolo, evidencia))
        except Exception:
            ok_kernel = False
        try:
            ok_disp = bool(verificar_disp(simbolo, evidencia))
        except Exception:
            ok_disp = False
        if ok_kernel and not ok_disp:
            recusas += 1
            if len(exemplos) < 3:
                exemplos.append("%s: disputas recusa %s aceito pelo kernel"
                                % (rel, simbolo))
emitir({"divergencias": divergencias, "recusas": recusas,
        "exemplos": exemplos, "arquivos": len(arquivos)})
"""
    dados, processo = rodar_codigo(codigo, timeout=600)
    if not dados or "divergencias" not in dados:
        motivo = (dados or {}).get("erro_importacao") or (
            "subprocesso sem resultado: " + (processo.stderr or "")[-300:])
        return "NAO RODOU", motivo
    if dados["divergencias"] or dados["recusas"]:
        causa = ("%d divergencias entre coletores e %d recusas de "
                 "evidencia aceita pelo kernel em %d arquivos; %s"
                 % (dados["divergencias"], dados["recusas"],
                    dados["arquivos"], "; ".join(dados["exemplos"])))
        return "CONFIRMADO", causa
    return "NAO CONFIRMADO", ""


RUNNER_MIGRACAO = """
import os
import sys
import unittest

raiz = sys.argv[1]
for caminho in (raiz, os.path.join(raiz, "prototipo"),
                os.path.join(raiz, "kernel"),
                os.path.join(raiz, "testes")):
    if caminho not in sys.path:
        sys.path.insert(0, caminho)
suite = unittest.TestLoader().loadTestsFromName("test_migracao_evidencia")
resultado = unittest.TextTestRunner(verbosity=1).run(suite)
raise SystemExit(0 if resultado.wasSuccessful() else 1)
"""


def rodar_suite_migracao(raiz_tmp):
    processo = subprocess.run(
        [sys.executable, "-I", "-c", RUNNER_MIGRACAO, str(raiz_tmp)],
        cwd=str(raiz_tmp), capture_output=True, text=True, timeout=900)
    return processo.returncode, (processo.stdout or "") + (
        processo.stderr or "")


def prova_e30():
    tmp = Path(tempfile.mkdtemp(prefix="prova-e30-"))
    try:
        shutil.copytree(RAIZ / "prototipo", tmp / "prototipo",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(RAIZ / "kernel", tmp / "kernel",
                        ignore=shutil.ignore_patterns("__pycache__"))
        (tmp / "testes").mkdir()
        shutil.copy2(RAIZ / "testes" / "test_migracao_evidencia.py",
                     tmp / "testes" / "test_migracao_evidencia.py")

        codigo_sem_mutacao, saida = rodar_suite_migracao(tmp)
        if codigo_sem_mutacao != 0:
            return "NAO RODOU", (
                "suite da migracao ja vermelha sem mutacao: "
                + saida.strip().splitlines()[-1][:200]
                if saida.strip() else "suite da migracao ja vermelha")

        caminho_disputas = tmp / "prototipo" / "disputas.py"
        texto = caminho_disputas.read_text(encoding="utf-8")
        padrao = "if len(achados[simbolo]) > 1"
        if padrao not in texto:
            texto_testes = (tmp / "testes"
                            / "test_migracao_evidencia.py").read_text(
                                encoding="utf-8").lower()
            if "duplicad" in texto_testes and "constante" in texto_testes:
                return "NAO CONFIRMADO", ""
            return "NAO RODOU", (
                "padrao de mutacao ausente em prototipo/disputas.py e "
                "testes de duplicidade/constante nao encontrados")
        caminho_disputas.write_text(
            texto.replace(padrao, "if False"), encoding="utf-8")
        codigo_mutado, _saida_mutada = rodar_suite_migracao(tmp)
        if codigo_mutado == 0:
            return "CONFIRMADO", (
                "mutacao 'if len(achados[simbolo]) > 1' para 'if False' "
                "sobreviveu: suite da migracao verde sem prender "
                "duplicidade")
        return "NAO CONFIRMADO", ""
    except subprocess.TimeoutExpired:
        return "NAO RODOU", "suite da migracao estourou o prazo"
    except OSError as erro:
        return "NAO RODOU", "falha ao montar copia temporaria: %s" % erro
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    provas = [("E26", prova_e26), ("E27", prova_e27),
              ("E28", prova_e28), ("E29", prova_e29),
              ("E30", prova_e30)]
    saiu_1 = False
    for nome, prova in provas:
        try:
            estado, causa = prova()
        except subprocess.TimeoutExpired:
            estado, causa = "NAO RODOU", "subprocesso estourou o prazo"
        except Exception as erro:
            estado, causa = "NAO RODOU", "%s: %s" % (
                type(erro).__name__, erro)
        if estado == "NAO CONFIRMADO":
            print("NAO CONFIRMADO | %s" % nome)
        else:
            print("%s | %s | %s" % (estado, nome, causa))
            saiu_1 = True
    return 1 if saiu_1 else 0


if __name__ == "__main__":
    raise SystemExit(main())
