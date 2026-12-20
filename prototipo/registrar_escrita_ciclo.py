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


def gravação_mais_recente(executar=None):
    cabeca = _git(["rev-parse", "HEAD"], executar=executar)
    pai = _git(["rev-parse", "HEAD^"], executar=executar)
    arquivos = [l for l in _git(
        ["show", "--name-only", "--format=", "HEAD"],
        executar=executar).splitlines() if l.strip()]
    return cabeca, pai, arquivos


def ja_registrada(entradas, pai, arquivos):
    for entrada in entradas:
        if (entrada.get("head_sha_base") == pai
                and sorted(entrada.get("arquivos", [])) == sorted(arquivos)):
            return True
    return False


def registrar(ator, ambiente=None, abrir=None, executar=None, raiz=RAIZ):
    ambiente = os.environ if ambiente is None else ambiente
    cabeca, pai, arquivos = gravação_mais_recente(executar=executar)
    if arquivos == [REGISTRO]:
        print("gravação mais recente é só o registro; nada a registrar")
        return None
    entradas = porteiro.ler_registro(raiz / REGISTRO)
    if ja_registrada(entradas, pai, arquivos):
        print("gravação %s já registrada" % cabeca[:7])
        return None
    entrada = porteiro.registrar_escrita(
        raiz / REGISTRO, REPOSITORIO, ator, arquivos, pai,
        ambiente=ambiente, abrir=abrir,
        cabeca_validacao=ambiente.get("GITHUB_SHA") or pai)
    print("escrita registrada: ator %s, gravação %s, %d arquivos"
          % (ator, cabeca[:7], len(arquivos)))
    return entrada


if __name__ == "__main__":
    raise SystemExit(0 if registrar(sys.argv[1]) is not None else 0)
