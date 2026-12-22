"""Prova executável de E56, E57 e da lacuna do registro do orçamento.

E56: planejar lançava exceção crua com caminho do plano fora do formato.
E57: campo desconhecido em dados.plano.tarefas sumia em silêncio.
Registro: orcamento.json gravado sem entrada no registro de escritas.
Uma linha por item; sai 1 se algum se confirmar, 0 se nenhum.
"""
import copy
import importlib.util
import inspect
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def carregar():
    s = importlib.util.spec_from_file_location(
        "g", RAIZ / "prototipo/governanta_github.py")
    g = importlib.util.module_from_spec(s)
    sys.modules["g"] = g
    s.loader.exec_module(g)
    return g


P56 = {"tarefa": "rodada-x", "instrucoes": "provar",
       "dados": {"escapes": {"E1": "x"},
                 "escopo_positivo": {"arquivos": ["provas/so_isto.py"],
                                     "criterio_aceitacao": "c"},
                 "plano": {"tarefas": [{"id": "t1", "descricao": "d",
                                        "arquivos": ["./provas/so_isto.py"],
                                        "simbolos": []}]}}}


def main():
    try:
        g = carregar()
    except BaseException:
        print("NAO RODOU | E56")
        print("NAO RODOU | E57")
        print("NAO RODOU | REGISTRO")
        return 1
    confirmado = False
    try:
        plano, recusas = g.planejar(copy.deepcopy(P56))
    except BaseException as exc:
        print("CONFIRMADO | E56 | %s" % type(exc).__name__)
        confirmado = True
    else:
        if plano is None and recusas:
            print("NAO CONFIRMADO | E56")
        else:
            print("CONFIRMADO | E56 | plano aceito com caminho ./")
            confirmado = True
    p57 = copy.deepcopy(P56)
    p57["dados"]["plano"]["tarefas"][0]["arquivos"] = ["provas/so_isto.py"]
    p57["dados"]["plano"]["tarefas"][0]["campo_inventado"] = 1
    plano, recusas = g.planejar(p57)
    if plano is not None and recusas == []:
        print("CONFIRMADO | E57 | campo_inventado aceito em silencio")
        confirmado = True
    elif any("campo_inventado" in r.get("detalhe", "") for r in recusas):
        print("NAO CONFIRMADO | E57")
    else:
        print("CONFIRMADO | E57 | recusa sem nomear o campo")
        confirmado = True
    fonte_main = inspect.getsource(g.main)
    escreve_antes = (fonte_main.rindex("escrever_orcamento")
                     < fonte_main.rindex("gravar_resultado_e_registrar"))
    registra = "ARQUIVO_ORCAMENTO" in fonte_main
    if escreve_antes and registra:
        print("NAO CONFIRMADO | REGISTRO")
    else:
        print("CONFIRMADO | REGISTRO | orcamento fora do registro")
        confirmado = True
    return 1 if confirmado else 0


if __name__ == "__main__":
    raise SystemExit(main())
