#!/usr/bin/env python3
"""Ensaio da entrada unica: monta o pacote da entrada sobre a base restaurada, num clone
descartavel, e prova a suite inteira e as provas dele. Nao toca no repositorio de origem
nem na base: clona a base para a pasta de saida (que precisa estar vazia ou nao existir),
copia a arvore da fonte, grava a entrada (1 commit) e a declaracao da base da prova de
zero cartoes (2o commit, a gravacao que declara a cabeca base e a ultima da entrada).

Uso: python prototipo/ensaio_da_entrada.py --base <repo restaurado> --fonte <arvore do
conjunto> --saida <pasta nova> [--shim <pasta com fcntl.py, so Windows>] [--sentinela <pasta>]

Biblioteca padrao apenas, sem rede (o clone e local). Sai 0 so se a suite e todas as
provas passarem; o veredito final e de quem confronta, nao deste script.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# Documentos de entrega e saidas de teste nao fazem parte da entrada.
FORA_DA_ENTRADA = (
    "agendamento-e-porteiro.md", "complemento-e28-a-e50.md", "complemento-e28-a-e50.zip",
    "correcoes-e26-a-e44.md", "diagnostico-agendamento.md", "e36-e-reproducao.md",
    "ligacao-conjunto-unico.md", "falhas_ligacoes.txt", "roteiro-da-entrada.md",
    "ensaio-da-entrada.md", "vigia-e-papeis.md",
)
PREFIXOS_FORA = ("suite-saida", "prova-", "ensaio-saida")


class ErroEnsaio(Exception):
    pass


def git(pasta, *args, check=True):
    p = subprocess.run(["git", "-c", "user.name=ensaio", "-c", "user.email=ensaio@local",
                        "-c", "core.autocrlf=false", *args], cwd=pasta,
                       capture_output=True, text=True, encoding="utf-8")
    if check and p.returncode:
        raise ErroEnsaio("git %s falhou: %s" % (" ".join(args), p.stderr.strip()))
    return p.stdout


def arquivos_da_fonte(fonte):
    saida = git(fonte, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    caminhos = sorted(c for c in saida.split("\0") if c and (Path(fonte) / c).is_file())
    return [c for c in caminhos
            if c not in FORA_DA_ENTRADA and not c.startswith(PREFIXOS_FORA)]


def blobs(pasta, ref):
    """{caminho: sha} da arvore da referencia."""
    saida = git(pasta, "ls-tree", "-r", "-z", "--full-tree", ref)
    return {linha.split("\t", 1)[1]: linha.split()[2] for linha in saida.split("\0") if linha}


def conteudo(pasta, sha):
    if sha is None:
        return None
    return subprocess.run(["git", "cat-file", "blob", sha], cwd=pasta, capture_output=True,
                          check=True).stdout


def como_no_repositorio(caminho, anterior):
    """Bytes da fonte sem a conversao de fim de linha do Windows: CRLF so fica
    onde o arquivo ja era CRLF no repositorio. Binario passa como esta."""
    dados = Path(caminho).read_bytes()
    if b"\0" in dados or (anterior is not None and b"\r\n" in anterior):
        return dados
    return dados.replace(b"\r\n", b"\n")


ESTADO_APOS_ENCERRAR = "aguardando_pacote_da_rodada_de_prova"


def encerrar_pacote(saida, estado, tarefa):
    """Tira o estado da espera por um pacote que o dono mandou encerrar. So vale
    com o pacote do ramo sendo esse e o resultado dele gravado com testes_ok."""
    pacote = json.loads((saida / "prototipo/rodadas/pacote-muse.json").read_text(encoding="utf-8"))
    if pacote.get("tarefa") != tarefa:
        raise ErroEnsaio("encerramento_sem_pacote: o pacote do ramo e %r" % pacote.get("tarefa"))
    resultado = saida / ("prototipo/rodadas/resultado-governanta-%s.json" % tarefa)
    if not resultado.is_file() or json.loads(resultado.read_text(encoding="utf-8")).get("testes_ok") is not True:
        raise ErroEnsaio("encerramento_sem_resultado: falta %s com testes_ok" % resultado.name)
    estado["estado"] = ESTADO_APOS_ENCERRAR
    estado["motivo_parada"] = ("pacote %s encerrado por ordem do dono (%s); nada a corrigir nele. "
                               "A rodada de prova comeca quando o dono gravar o pacote dela."
                               % (tarefa, resultado.name))


def montar_entrada(base, fonte, saida, cabeca=None, ancestral=None, encerrar=None):
    """Grava a entrada sobre a cabeca do ramo (cabeca; sem ela, o HEAD da base).

    ancestral e o commit de onde a fonte partiu (sem ele, a propria cabeca). O
    que o ramo gravou depois dele fica intacto; a entrada so aplica o que a
    fonte mudou. Arquivo mudado dos dois lados recusa: historia nao se
    sobrescreve em silencio."""
    saida = Path(saida)
    if saida.exists() and any(saida.iterdir()):
        raise ErroEnsaio("saida precisa estar vazia ou nao existir: %s" % saida)
    subprocess.run(["git", "clone", "--quiet", "-c", "core.autocrlf=false", str(base), str(saida)],
                   check=True)
    if cabeca:
        git(saida, "fetch", "-q", "origin", cabeca)
        git(saida, "checkout", "-q", "--detach", "FETCH_HEAD")
    inicial = git(saida, "rev-parse", "HEAD").strip()
    ancestral = git(saida, "rev-parse", "--verify", (ancestral or inicial) + "^{commit}").strip()
    git(saida, "merge-base", "--is-ancestor", ancestral, inicial)
    antes, ramo = blobs(saida, ancestral), blobs(saida, inicial)
    desejados = set(arquivos_da_fonte(fonte))
    aplicar, conflitos = {}, []
    for caminho in sorted(set(antes) | desejados):
        anterior = conteudo(saida, antes.get(caminho))
        novo = como_no_repositorio(Path(fonte) / caminho, anterior) if caminho in desejados else None
        if novo == anterior:
            continue
        atual = conteudo(saida, ramo.get(caminho))
        if atual == anterior:
            aplicar[caminho] = novo
        elif atual != novo:
            conflitos.append(caminho)
    if conflitos:
        raise ErroEnsaio("conflito_com_o_ramo, mudado pela entrada e pelo ramo: %s"
                         % ", ".join(conflitos))
    for caminho, dados in aplicar.items():
        destino = saida / caminho
        if dados is None:
            destino.unlink()
        else:
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_bytes(dados)
    git(saida, "add", "-A")
    git(saida, "commit", "-q", "-m", "ensaio: entrada unica")
    entrada = git(saida, "rev-parse", "HEAD").strip()
    estado = saida / "prototipo/rodadas/estado.json"
    dados = json.loads(estado.read_text(encoding="utf-8"))
    dados["cabeca_base_zero_cartao"] = entrada
    # fim do modo de transicao dos papeis: daqui em diante escrita sem papel recusa
    dados["papel_obrigatorio_desde"] = datetime.now(timezone.utc).isoformat()
    if encerrar:
        encerrar_pacote(saida, dados, encerrar)
    estado.write_bytes((json.dumps(dados, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    git(saida, "add", "-A")
    git(saida, "commit", "-q", "-m", "ensaio: declara a base da prova de zero cartoes")
    return {"cabeca_do_ramo": inicial, "ancestral": ancestral, "entrada": entrada,
            "declaracao": git(saida, "rev-parse", "HEAD").strip(),
            "mudados": len(aplicar), "apagados": sorted(c for c, d in aplicar.items() if d is None)}


def rodar(saida, comando, ambiente, arquivo_saida):
    p = subprocess.run(comando, cwd=saida, env=ambiente, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    texto = p.stdout + p.stderr
    Path(arquivo_saida).write_text(texto, encoding="utf-8")
    return p.returncode, texto


def provar(saida, sentinela, shim, destino_saidas):
    saida, destino_saidas = Path(saida), Path(destino_saidas)
    destino_saidas.mkdir(parents=True, exist_ok=True)
    ambiente = dict(os.environ, FUSION_SENTINELA=str(sentinela))
    if shim:  # so Windows: fcntl de mentira dentro da copia, fora da entrada (nao versionado)
        for pasta in (saida, saida / "prototipo"):
            shutil.copyfile(Path(shim) / "fcntl.py", pasta / "fcntl.py")
        ambiente["PYTHONPATH"] = str(shim)
    resultados = {}
    codigo, texto = rodar(saida, [sys.executable, "-m", "unittest", "discover", "-s", "testes"],
                          ambiente, destino_saidas / "ensaio-saida-suite.txt")
    resultados["suite"] = {"codigo": codigo, "resumo": [
        l for l in texto.splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]}
    for prova in sorted((saida / "provas").glob("aceitacao_*.py")):
        codigo, texto = rodar(saida, [sys.executable, str(prova)], ambiente,
                              destino_saidas / ("ensaio-saida-%s.txt" % prova.stem))
        resultados[prova.stem] = {"codigo": codigo, "linhas": [
            l for l in texto.splitlines() if "CONFIRMADO" in l or "NAO RODOU" in l]}
    return resultados


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", required=True)
    ap.add_argument("--fonte", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--cabeca", help="referencia do ramo na base, ex.: refs/remotes/origin/semente-001")
    ap.add_argument("--ancestral", help="commit de onde a fonte partiu")
    ap.add_argument("--encerrar", help="tarefa do pacote pendente que o dono mandou encerrar")
    ap.add_argument("--shim")
    ap.add_argument("--sentinela", default=os.environ.get("FUSION_SENTINELA", ""))
    ap.add_argument("--saidas", default=".")
    a = ap.parse_args(argv)
    try:
        montado = montar_entrada(a.base, a.fonte, a.saida, a.cabeca, a.ancestral, a.encerrar)
    except ErroEnsaio as e:
        print("ensaio recusado: %s" % e)
        return 2
    print(json.dumps(montado, indent=1))
    provas = provar(a.saida, a.sentinela, a.shim, a.saidas)
    print(json.dumps(provas, indent=1, ensure_ascii=False))
    return 0 if all(r["codigo"] == 0 for r in provas.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
