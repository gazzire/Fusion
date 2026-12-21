"""Registro de escrita dos trabalhos do ciclo que gravam por conta
própria (ataque do Claude, interpelação do Gemini).

Esses trabalhos gravam com a credencial do repositório, mas quem
grava é a ação deles, não um passo nosso. Este registro roda logo
depois da gravação deles, dentro do mesmo trabalho: lê a gravação
mais recente do ramo, registra a entrada no Porteiro com a cabeça
base sendo o pai dessa gravação e os arquivos dela, e grava o
registro com a identidade do robô do repositório.

A gravação do próprio registro não entra na contagem da prova de
zero cartão: ela só carrega o registro. A prova exclui gravações
que só tocam o arquivo de registro.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "kernel"))

import porteiro  # noqa: E402

REGISTRO = "prototipo/rodadas/registro-escritas.jsonl"
REPOSITORIO = "gazzire/fusion"


def _git(argumentos, executar=None):
    executar = subprocess.run if executar is None else executar
    processo = executar(["git"] + argumentos, cwd=str(RAIZ),
                        capture_output=True, text=True, timeout=120)
    return processo.stdout.strip()


def gravacao_mais_recente(executar=None):
    cabeca = _git(["rev-parse", "HEAD"], executar=executar)
    pai = _git(["rev-parse", "HEAD^"], executar=executar)
    arquivos = [l for l in _git(
        ["show", "--name-only", "--format=", "HEAD"],
        executar=executar).splitlines() if l.strip()]
    return cabeca, pai, arquivos


def papel_da_gravacao(assunto):
    """Convencao declarada: gravacao cujo assunto comeca por "reparo" e
    reparo; o resto do que este trabalho registra e escrita do ciclo."""
    return "reparo" if assunto.strip().lower().startswith("reparo") else "ciclo"


def ja_registrada(entradas, pai, arquivos):
    for entrada in entradas:
        if (entrada.get("head_sha_base") == pai
                and sorted(entrada.get("arquivos", [])) == sorted(arquivos)):
            return True
    return False


def registrar(ator, ambiente=None, abrir=None, executar=None, raiz=RAIZ):
    """Registra toda gravação do robô ainda sem entrada depois da
    cabeça base declarada no estado. Registro que falhou numa
    execução é curado na execução seguinte: nenhuma escrita do
    ciclo fica fora do livro."""
    ambiente = os.environ if ambiente is None else ambiente
    import json as _json
    estado = _json.loads((raiz / "prototipo/rodadas/estado.json")
                         .read_text(encoding="utf-8"))
    base = estado.get("cabeca_base_zero_cartao")
    if not base:
        print("sem cabeça base declarada; nada a registrar")
        return None
    entradas = porteiro.ler_registro(raiz / REGISTRO)
    saida = _git(["log", "--reverse", "--format=%H|%P|%an",
                  "%s..HEAD" % base], executar=executar)
    registradas = 0
    for linha in saida.splitlines():
        if not linha.strip():
            continue
        sha, pais, autor = linha.split("|", 2)
        if autor not in porteiro.AUTORES_DO_REPOSITORIO:
            continue
        arquivos = [l for l in _git(
            ["show", "--name-only", "--format=", sha],
            executar=executar).splitlines() if l.strip()]
        if arquivos == [REGISTRO]:
            continue
        pai = pais.split()[0] if pais else ""
        if ja_registrada(entradas, pai, arquivos):
            continue
        entrada = porteiro.registrar_escrita(
            raiz / REGISTRO, REPOSITORIO, ator, arquivos, pai,
            ambiente=ambiente, abrir=abrir,
            cabeca_validacao=ambiente.get("GITHUB_SHA") or pai,
            papel=papel_da_gravacao(_git(
                ["show", "-s", "--format=%s", sha], executar=executar)))
        entradas.append(entrada)
        registradas += 1
        print("escrita registrada: ator %s, gravação %s, %d arquivos"
              % (ator, sha[:7], len(arquivos)))
    if not registradas:
        print("nenhuma escrita sem registro depois da cabeça base")
    return registradas


if __name__ == "__main__":
    raise SystemExit(0 if registrar(sys.argv[1]) is not None else 0)
