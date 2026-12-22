"""A Sentinela confere o relatório de entrega: o número medido passa, o número trocado não."""
import os
import sys
import tempfile
from pathlib import Path

raiz = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(raiz), str(raiz / "testes"), os.environ["FUSION_SENTINELA"]]
os.environ["SENTINELA_MODO"] = "fechado"
import sentinela  # noqa: E402
import test_fabrica as casos  # noqa: E402
from gift_fusion import fabrica  # noqa: E402

with tempfile.TemporaryDirectory() as d:
    rel = fabrica.fabricar("somar", dict(casos.SPEC), Path(d) / "x", casos.EquipeFalsa([casos.CERTO], [casos.TESTES]),
                           avisar=lambda *_: None)
    texto = (Path(d) / "x" / "LEIA-ME.md").read_text(encoding="utf-8")
assert "- Testes: %d, falhas: %d" % (rel["testes"], len(rel["falhas"])) in texto, texto


def conferir(total):
    return sentinela.auditar({
        "pergunta": "quantos testes foram executados?",
        "rascunho": "Foram executados %d testes." % total,
        "afirmacoes": [{"texto": "Foram executados %d testes" % total, "valor": str(total), "classe": "A",
                        "tipo": "historico", "evidencias": ["e1"], "ancora": "testes executados"}],
        "evidencias": [{"id": "e1", "fonte": "relatorio.json", "leitura_atual": True,
                        "trecho": "testes executados: %d" % rel["testes"]}]})


certo, trocado = conferir(rel["testes"]), conferir(rel["testes"] + 4)
print("medido:", certo["estado"], "| trocado:", trocado["estado"])
assert certo["estado"] == "OK", certo["falhas"]
assert trocado["estado"] != "OK"
