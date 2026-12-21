"""Prova de zero cartão no fechamento da rodada, executada pelo juiz.

Junta três fontes e reprova nomeando o ponto exato:
1. o registro de escritas do Porteiro (prototipo/rodadas/
   registro-escritas.jsonl);
2. os commits da janela da rodada (do commit do resultado anterior
   até a cabeça julgada), lidos do histórico;
3. as execuções do repositório na janela, lidas da interface de
   programação.

A janela começa no commit do resultado anterior ao resultado atual.
Sem resultado anterior, a janela começa no primeiro commit do ramo
depois da fundação declarada em estado.json (campo cabeca_base_zero_
cartao), ou reprova declarando janela indefinida: janela que não se
define não aprova em silêncio.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "kernel"))

import porteiro  # noqa: E402

REGISTRO = RAIZ / "prototipo/rodadas/registro-escritas.jsonl"
REPOSITORIO = os.environ.get("GITHUB_REPOSITORY", "gazzire/fusion")


def _git(argumentos, executar=None):
    executar = subprocess.run if executar is None else executar
    processo = executar(["git"] + argumentos, cwd=str(RAIZ),
                        capture_output=True, text=True, timeout=120)
    return processo.stdout.strip()


def commits_da_janela(base, executar=None):
    saida = _git(["log", "--reverse", "--format=%H|%P|%an",
                  "%s..HEAD" % base], executar=executar)
    commits = []
    for linha in saida.splitlines():
        if not linha.strip():
            continue
        sha, pais, autor = linha.split("|", 2)
        arquivos = [l for l in _git(
            ["show", "--name-only", "--format=", sha],
            executar=executar).splitlines() if l.strip()]
        # Gravação que só carrega o registro não conta como escrita
        # da janela: ela é o próprio livro de registro.
        if arquivos == ["prototipo/rodadas/registro-escritas.jsonl"]:
            continue
        commits.append({"sha": sha, "pai": pais.split()[0] if pais else "",
                        "autor": autor, "arquivos": arquivos})
    return commits


def base_da_janela(executar=None):
    """Base da janela da prova: o resultado anterior ao atual, ou a
    cabeça base declarada no estado quando ela é mais nova. A base
    efetiva é a gravação que declarou a cabeça base: a janela
    começa depois dela, porque a declaração é a última gravação da
    ligação e não pode declarar a si mesma."""
    saida = _git(["log", "--reverse", "--format=%H",
                  "--", "prototipo/rodadas/resultado-muse-*.json",
                  "prototipo/rodadas/resultado-governanta-*.json"],
                 executar=executar)
    commits_resultado = [l for l in saida.splitlines() if l.strip()]
    base_resultado = (commits_resultado[-2]
                      if len(commits_resultado) >= 2 else None)
    estado = json.loads((RAIZ / "prototipo/rodadas/estado.json")
                        .read_text(encoding="utf-8"))
    base_declarada = estado.get("cabeca_base_zero_cartao")
    if base_declarada:
        declaracao = _git(
            ["log", "-1", "--format=%H", "-G", "cabeca_base_zero_cartao",
             "--", "prototipo/rodadas/estado.json"], executar=executar)
        base_efetiva = declaracao or base_declarada
        if base_resultado:
            executar_fn = subprocess.run if executar is None else executar
            processo = executar_fn(
                ["git", "merge-base", "--is-ancestor",
                 base_resultado, base_efetiva],
                cwd=str(RAIZ), capture_output=True, text=True, timeout=60)
            if processo.returncode != 0:
                return base_resultado
        return base_efetiva
    return base_resultado


def execucoes_da_janela(inicio_iso, abrir=None, ambiente=None):
    ambiente = os.environ if ambiente is None else ambiente
    token = ambiente.get("GITHUB_TOKEN", "")
    url = ("https://api.github.com/repos/%s/actions/runs"
           "?branch=semente-001&per_page=50&created=>=%s"
           % (REPOSITORIO, inicio_iso))
    cabecalhos = {"Accept": "application/vnd.github+json",
                  "User-Agent": "fusion-porteiro"}
    if token:
        cabecalhos["Authorization"] = "Bearer " + token
    if abrir is None:
        pedido = urllib.request.Request(url, headers=cabecalhos)
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
    else:
        dados = abrir(url, cabecalhos)
    return [{"id": r.get("id"), "status": r.get("status"),
             "path": r.get("path"), "event": r.get("event"),
             "actor": r.get("actor"),
             "triggering_actor": r.get("triggering_actor")}
            for r in dados.get("workflow_runs", [])]


def shas_da_janela(base, executar=None):
    """Todo commit da janela, inclusive os que só carregam o registro
    (E44): a gravação do ciclo que vem depois de um commit de registro
    tem esse commit como pai, e a entrada dela aponta para ele."""
    saida = _git(["log", "--reverse", "--format=%H", "%s..HEAD" % base],
                 executar=executar)
    return [l.strip() for l in saida.splitlines() if l.strip()]


def entradas_da_janela(entradas, base, commits, shas_extras=()):
    """Só as entradas que cobrem gravações da janela: a entrada vale
    para a gravação cujo pai é a cabeça base dela. Entrada de janela
    anterior não entra na conta desta rodada. shas_extras são os
    commits de registro da janela, que não contam como escrita mas
    podem ser pai de uma escrita do ciclo."""
    pais_validos = ({base} | {c.get("sha") for c in commits}
                    | set(shas_extras))
    return [e for e in entradas
            if e.get("head_sha_base") in pais_validos]


def main(executar=None, abrir=None):
    base = base_da_janela(executar=executar)
    if not base:
        print("prova de zero cartão reprovada: janela indefinida, "
              "sem resultado anterior e sem cabeça base declarada")
        return 1
    todas = porteiro.ler_registro(REGISTRO)
    commits = commits_da_janela(base, executar=executar)
    entradas = entradas_da_janela(todas, base, commits,
                                  shas_extras=shas_da_janela(base, executar=executar))
    inicio = _git(["show", "-s", "--format=%cI", base],
                  executar=executar)
    execucoes = execucoes_da_janela(inicio, abrir=abrir)
    aprovado, motivos = porteiro.prova_zero_cartao(
        entradas, commits, execucoes)
    historico_ok, motivos_hist = porteiro.conferir_registro_no_historico(
        entradas, commits)
    estado = json.loads((RAIZ / "prototipo/rodadas/estado.json")
                        .read_text(encoding="utf-8"))
    desde = estado.get("papel_obrigatorio_desde")
    motivos_papel, por_papel = porteiro.conferir_papeis(
        entradas, execucoes, REPOSITORIO, obrigatorio_desde=desde)
    motivos = motivos + motivos_hist + motivos_papel
    fora = [e for e in todas if e.get("papel") == "reparo" and e not in entradas]
    for entrada in por_papel["reparo"] + fora:
        print("reparo%s, nao conta como escrita do ciclo: execucao %s, arquivos %s"
              % (" fora da janela" if entrada in fora else "",
                 entrada.get("run_id", "?"), ", ".join(entrada.get("arquivos", []))))
    print("escritas por papel: ciclo %d, dono %d, reparo %d, sem papel (transicao) %d; %s"
          % (len(por_papel["ciclo"]), len(por_papel["dono"]), len(por_papel["reparo"]),
             len(por_papel["transicao"]),
             "papel obrigatorio desde %s" % desde if desde
             else "modo de transicao: papel ainda nao exigido"))
    if aprovado and historico_ok and not motivos_papel:
        print("prova de zero cartão aprovada: %d escritas registradas, "
              "%d commits, %d execuções sem espera humana"
              % (len(entradas), len(commits), len(execucoes)))
        return 0
    print("prova de zero cartão reprovada:")
    for motivo in motivos:
        print("-", motivo)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
