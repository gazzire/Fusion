"""Prova com a Gift FUSION instalada: aprova o programa certo e reprova três errados."""
import importlib.util
import sys
import tempfile
from pathlib import Path

import gift_fusion
from gift_fusion import cli, fabrica

aqui = Path(__file__).resolve().parent
assert aqui.parent not in Path(gift_fusion.__file__).resolve().parents, "isto precisa testar o pacote instalado, não a pasta"
spec = importlib.util.spec_from_file_location("casos", aqui / "test_fabrica.py")
casos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(casos)

CASOS = {
    "certo": (casos.CERTO, "pronto"),
    "soma que subtrai": (casos.ERRADO, "reprovado"),
    "aceita texto": (casos.CERTO.replace("raise TypeError", "return str"), "reprovado"),
    "quebra ao abrir": (casos.CERTO.replace('print("oi")', "raise RuntimeError('x')"), "reprovado"),
}
for nome, (codigo, esperado) in CASOS.items():
    with tempfile.TemporaryDirectory() as d:
        equipe = casos.EquipeFalsa([codigo] * 4, [casos.TESTES, '{"invalidos": []}'])
        rel = fabrica.fabricar("somar", dict(casos.SPEC), Path(d) / "x", equipe, avisar=lambda *_: None)
    print("%s: %s" % (nome, rel["veredito"]))
    assert rel["veredito"] == esperado, rel
assert cli.main(["skills", "agenda para salão"]) == 0
assert Path(cli.__file__).with_name("fluxo.yml").exists()
