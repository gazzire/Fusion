#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Provas de aceitacao dos escapes E47 a E50 (pacote rodada-021).

E45 e E46 sao do dono e do pacote anterior, fora desta prova.
Cada prova reproduz a falha original ponta a ponta contra a arvore
do repositorio (regra 10), importando o codigo do repositorio
somente por subprocesso "python3 -I -c" com sys.path.insert
explicito (regra 22), sem stub que dispense o codigo real
(regra 25): substitui somente a borda de rede. Nenhuma chamada de
rede acontece.

Saida: uma linha por escape, "CONFIRMADO | E<n> | <causa>",
"NAO CONFIRMADO | E<n>" ou "NAO RODOU | E<n> | <motivo>".
Sai 1 se algum escape se confirmar ou nao rodar; sai 0 contra a
arvore corrigida.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
TAREFA_PACOTE = (
    "rodada-021-provas-de-aceitacao-e26-a-e30-e47-a-e50-"
    "so-arquivos-novos"
)
ESCOPO_PACOTE = ["provas/aceitacao_e26_a_e30.py",
                 "provas/aceitacao_e45_a_e50.py"]


def rodar_codigo(codigo, cwd=None, env_extra=None, timeout=300):
    """Roda codigo em subprocesso isolado e devolve o JSON impresso."""
    ambiente = dict(os.environ)
    if env_extra:
        ambiente.update(env_extra)
    processo = subprocess.run(
        [sys.executable, "-I", "-c", codigo, str(RAIZ)],
        cwd=str(cwd or RAIZ),
        capture_output=True,
        text=True,
        timeout=timeout,
        env=ambiente,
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

RAIZ = sys.argv[1]
for caminho in (RAIZ, os.path.join(RAIZ, "prototipo"),
                os.path.join(RAIZ, "kernel")):
    if caminho not in sys.path:
        sys.path.insert(0, caminho)


def emitir(dados):
    print(json.dumps(dados, ensure_ascii=False))
"""


def prova_e47():
    codigo = CABECALHO + """
try:
    import governanta_github as executora_github
except Exception as erro:
    emitir({"erro_importacao": "%s: %s" % (type(erro).__name__, erro)})
    raise SystemExit(3)

ErroExecutora = getattr(executora_github, "ErroExecutora", Exception)


def aceito(caminho):
    try:
        executora_github.validar_caminhos([caminho])
        return True
    except ErroExecutora:
        return False
    except Exception as erro:
        return "erro:%s" % type(erro).__name__


desvios = ["./kernel/porteiro.py", "kernel//porteiro.py",
           "./.github/workflows/x.yml", ".github//workflows/x.yml"]
limpos = ["kernel/porteiro.py", ".github/workflows/x.yml"]
emitir({
    "desvios": {c: aceito(c) for c in desvios},
    "limpos": {c: aceito(c) for c in limpos},
})
"""
    dados, processo = rodar_codigo(codigo)
    if not dados or "desvios" not in dados:
        motivo = (dados or {}).get("erro_importacao") or (
            "subprocesso sem resultado: " + (processo.stderr or "")[-300:])
        return "NAO RODOU", motivo
    if any(valor is True for valor in dados["limpos"].values()):
        return "NAO RODOU", (
            "controle falhou: caminho proibido limpo foi aceito")
    aceitos = [c for c, v in dados["desvios"].items() if v is True]
    if aceitos:
        return "CONFIRMADO", (
            "validar_caminhos aceita %s comparando o texto cru, "
            "sem normalizar o caminho" % ", ".join(aceitos))
    return "NAO CONFIRMADO", ""


def prova_e48():
    codigo = CABECALHO + """
import inspect

try:
    import governanta_github as executora_github
except Exception as erro:
    emitir({"erro_importacao": "%s: %s" % (type(erro).__name__, erro)})
    raise SystemExit(3)

fora_do_escopo = ["prototipo/biblioteca.py", "kernel/evidence.py",
                  "testes/test_biblioteca.py", "FUSION-DESENHO-OFICIAL.md",
                  "prototipo/rodadas/estado.json"]
escopo = ["provas/aceitacao_e26_a_e30.py",
          "provas/aceitacao_e45_a_e50.py"]
texto = json.dumps({
    "arquivos": {c: "conteudo de prova\\n" for c in fora_do_escopo},
    "resultado": {"construido": []},
})

parametros = inspect.signature(
    executora_github.interpretar_resposta).parameters
try:
    if any("escopo" in nome for nome in parametros):
        try:
            arquivos, _resultado = executora_github.interpretar_resposta(
                texto, escopo)
        except TypeError:
            arquivos, _resultado = executora_github.interpretar_resposta(
                texto, escopo=escopo)
    else:
        arquivos, _resultado = executora_github.interpretar_resposta(texto)
    emitir({"aceitos": sorted(arquivos)})
except Exception as erro:
    emitir({"recusado": "%s: %s" % (type(erro).__name__, erro)})
"""
    dados, processo = rodar_codigo(codigo)
    if not dados or ("aceitos" not in dados and "recusado" not in dados):
        motivo = (dados or {}).get("erro_importacao") or (
            "subprocesso sem resultado: " + (processo.stderr or "")[-300:])
        return "NAO RODOU", motivo
    if "aceitos" in dados and len(dados["aceitos"]) == 5:
        return "CONFIRMADO", (
            "interpretar_resposta aceita os cinco caminhos fora do "
            "escopo positivo do pacote: %s"
            % ", ".join(dados["aceitos"]))
    if "recusado" in dados:
        return "NAO CONFIRMADO", ""
    return "NAO RODOU", "resposta parcial inesperada: %s" % dados


def prova_e49():
    codigo = CABECALHO + """
import base64
import tempfile
from pathlib import Path
from types import SimpleNamespace

TAREFA = "rodada-021-provas-de-aceitacao-e26-a-e30-e47-a-e50-so-arquivos-novos"
CABECA = "a" * 40

try:
    import governanta_github as executora_github
    import watchdog
except Exception as erro:
    emitir({"erro_importacao": "%s: %s" % (type(erro).__name__, erro)})
    raise SystemExit(3)

partes = {}

# Parte A: gravar_resultado_e_registrar com a borda de rede substituida.
# O Porteiro real valida a origem pela funcao abrir injetada; o git
# real e substituido pelo executar injetado. O codigo da funcao sob
# prova e o real.
tmp = Path(tempfile.mkdtemp(prefix="prova-e49-"))
raiz_tmp = tmp / "repo"
(raiz_tmp / "prototipo" / "rodadas").mkdir(parents=True)


def executar_falso(comando, **kwargs):
    return SimpleNamespace(stdout=CABECA + "\\n", stderr="",
                           returncode=0)


def abrir_falso(url, dados, cabecalhos):
    return 200, json.dumps({
        "repository": {"full_name": "gazzire/fusion"},
        "status": "in_progress",
        "head_sha": CABECA,
    })


ambiente = {"GITHUB_ACTIONS": "true", "GITHUB_RUN_ID": "1",
            "GITHUB_TOKEN": "prova-sem-rede",
            "GITHUB_REPOSITORY": "gazzire/fusion"}


def gravar(resultado):
    caminho = executora_github.gravar_resultado_e_registrar(
        TAREFA, {"provas/aceitacao_e26_a_e30.py": "conteudo\\n"},
        resultado, "modelo-de-prova", True, "saida de prova",
        ambiente=ambiente, abrir_porteiro=abrir_falso,
        raiz=raiz_tmp, executar=executar_falso)
    return json.loads((raiz_tmp / caminho).read_text(encoding="utf-8"))


try:
    gravado = gravar({"tarefa": "tarefa-forjada-pelo-modelo",
                      "construido": []})
    partes["tarefa_forjada_gravada"] = (
        gravado.get("tarefa") == "tarefa-forjada-pelo-modelo")
    gravado2 = gravar({"construido": []})
    partes["tarefa_ausente"] = "tarefa" not in gravado2
except Exception as erro:
    partes["erro_gravar"] = "%s: %s" % (type(erro).__name__, erro)

# Parte B: pacote_pendente com a borda de rede (gh) substituida.
def conteudo_b64(objeto):
    return {"content": base64.b64encode(
        json.dumps(objeto).encode("utf-8")).decode("ascii")}


def gh_falso(metodo, caminho, corpo=None):
    if "pacote-muse.json" in caminho:
        return conteudo_b64({"tarefa": TAREFA})
    if "estado.json" in caminho:
        return conteudo_b64({"estado": "aguardando_correcao_muse"})
    if "resultado-muse-" in caminho:
        return conteudo_b64({"tarefa": "outra-tarefa",
                             "testes_ok": False})
    return {"_error": "caminho inesperado: %s" % caminho}


try:
    watchdog.gh = gh_falso
    pendente = watchdog.pacote_pendente("semente-001")
    partes["pendencia_fechada_pelo_nome"] = pendente is None
except Exception as erro:
    partes["erro_pendente"] = "%s: %s" % (type(erro).__name__, erro)

emitir({"partes": partes})
"""
    env = {"GITHUB_REPOSITORY": "gazzire/fusion",
           "GITHUB_TOKEN": "prova-sem-rede"}
    dados, processo = rodar_codigo(codigo, env_extra=env)
    if not dados or "partes" not in dados:
        motivo = (dados or {}).get("erro_importacao") or (
            "subprocesso sem resultado: " + (processo.stderr or "")[-300:])
        return "NAO RODOU", motivo
    partes = dados["partes"]
    confirmadas = []
    if partes.get("tarefa_forjada_gravada"):
        confirmadas.append(
            "gravar_resultado_e_registrar grava a tarefa forjada "
            "pelo modelo")
    if partes.get("tarefa_ausente"):
        confirmadas.append(
            "sem tarefa no resultado do modelo, nenhuma tarefa "
            "e gravada")
    if partes.get("pendencia_fechada_pelo_nome"):
        confirmadas.append(
            "pacote_pendente fecha a pendencia pelo nome do arquivo, "
            "com tarefa errada e testes_ok false dentro")
    if confirmadas:
        return "CONFIRMADO", "; ".join(confirmadas)
    # Recusa nomeada da tarefa forjada fecha a parte A: a escrita
    # recusada e o comportamento correto, nao falta de prova.
    erros = [v for k, v in partes.items() if k.startswith("erro_")
             and "resultado_tarefa_divergente" not in v]
    if "pendencia_fechada_pelo_nome" not in partes:
        erros.append("parte B nao rodou")
    if erros:
        return "NAO RODOU", "; ".join(erros)
    return "NAO CONFIRMADO", ""


def prova_e50():
    tmp = Path(tempfile.mkdtemp(prefix="prova-e50-"))
    rodadas = tmp / "prototipo" / "rodadas"
    rodadas.mkdir(parents=True)
    antigo = rodadas / "resultado-muse-rodada-001.json"
    novo = rodadas / "resultado-muse-rodada-002.json"
    antigo.write_text(json.dumps({
        "tarefa": "rodada-antiga",
        "gravado_em": "2026-12-20T10:00:00-03:00",
    }), encoding="utf-8")
    novo.write_text(json.dumps({"tarefa": "rodada-nova"}),
                    encoding="utf-8")
    os.utime(antigo, (1700000000, 1700000000))
    os.utime(novo, (1800000000, 1800000000))

    codigo = CABECALHO + """
try:
    import interpelacao_gemini
except Exception as erro:
    emitir({"erro_importacao": "%s: %s" % (type(erro).__name__, erro)})
    raise SystemExit(3)

emitir({"escolhido": interpelacao_gemini.resultado_mais_recente()})
"""
    dados, processo = rodar_codigo(codigo, cwd=tmp)
    if not dados or "escolhido" not in dados:
        motivo = (dados or {}).get("erro_importacao") or (
            "subprocesso sem resultado: " + (processo.stderr or "")[-300:])
        return "NAO RODOU", motivo
    escolhido = dados["escolhido"] or ""
    if escolhido.endswith("resultado-muse-rodada-001.json"):
        return "CONFIRMADO", (
            "resultado_mais_recente escolhe o resultado antigo pelo "
            "gravado_em autodeclarado, contra o arquivo novo sem o "
            "campo e com gravacao mais recente no disco")
    if escolhido.endswith("resultado-muse-rodada-002.json"):
        return "NAO CONFIRMADO", ""
    return "NAO RODOU", "escolha inesperada: %s" % escolhido


def main():
    provas = [("E47", prova_e47), ("E48", prova_e48),
              ("E49", prova_e49), ("E50", prova_e50)]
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
