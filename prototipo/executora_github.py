"""Nome antigo da Governanta (compatibilidade durante a transicao).

O codigo vive em governanta_github.py. Este arquivo existe so para quem ainda
importa executora_github: o modulo importado e o mesmo objeto, nao uma copia,
e nenhum comportamento mora aqui. Sai quando o dono encerrar a transicao.
"""
import importlib.util
import sys
from pathlib import Path

_aqui = Path(__file__).resolve().parent
_nome = "governanta_github"
if _nome in sys.modules:
    _modulo = sys.modules[_nome]
else:
    _spec = importlib.util.spec_from_file_location(_nome, _aqui / "governanta_github.py")
    _modulo = importlib.util.module_from_spec(_spec)
    sys.modules[_nome] = _modulo
    _spec.loader.exec_module(_modulo)
sys.modules[__name__] = _modulo

if __name__ == "__main__":
    raise SystemExit(_modulo.main())
