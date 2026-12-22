"""O app instalado leva skills de verdade, escolhe pelo assunto e as entrega a quem constrói."""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from gift_fusion import biblioteca_ponte, cli, motor, skills  # noqa: E402

CONSTRUTOR = """
import json, pathlib
def construir(contexto):
    pathlib.Path(__file__).with_name("visto.json").write_text(json.dumps(contexto["fichas"]), encoding="utf-8")
    return {"arquivos": {}}
"""


class TestSkillsDoApp(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.base = Path(t.name)
        p = mock.patch.dict(os.environ, {"GIFT_FUSION_PASTA": str(self.base / "usuario")})
        p.start()
        self.addCleanup(p.stop)

    def chamar(self, *args):
        saida, erro = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
            codigo = cli.main(list(args))
        return codigo, saida.getvalue(), erro.getvalue()

    def ids(self, ideia):
        return [f["id"] for f in skills.escolher(ideia, skills.carregar()[0])]

    def test_pacote_declara_o_indice(self):
        cfg = tomllib.loads((RAIZ / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertIn("skills.json", cfg["tool"]["setuptools"]["package-data"]["gift_fusion"])

    def test_toda_skill_ensina_e_declara_origem_e_licenca(self):
        fichas, aviso = skills.carregar()
        self.assertEqual(aviso, "")
        self.assertGreaterEqual(len(fichas), 40)
        for f in fichas:
            self.assertGreaterEqual(len(f["passos"]), 4, f["id"])
            self.assertTrue(f["cuidado"].strip() and f["origem"].strip(), f["id"])
            self.assertIn(f["licenca"], biblioteca_ponte.LICENCAS_LIVRES, f["id"])

    def test_nada_pessoal_vai_para_o_publico(self):
        texto = skills.INDICE_DO_PACOTE.read_text(encoding="utf-8")
        achado = re.search(r"Andr[eé]\b|\bMuse\b|/opt/|~/|drive\.google|@gmail|Top ?Gruas|Mangi|Da[zs] [ÁA]guas|\bFIN-\d", texto, re.I)
        self.assertIsNone(achado)

    def test_escolha_pelo_assunto(self):
        for ideia, esperada in (("app com login", "SIT-017"), ("landing page para clínica", "SEO-013"),
                                ("site da padaria que apareça no google", "SEO-002"),
                                ("chat de atendimento no meu site", "YTB-024"),
                                ("aplicativo android de trilhas", "SIT-001"),
                                ("corrigir bug no meu sistema", "PRG-005")):
            self.assertEqual(self.ids(ideia)[0], esperada, ideia)

    def test_sem_assunto_nao_empurra_skill(self):
        for ideia in ("um jogo da velha", "calculadora simples", "criar um app", "", None):
            self.assertEqual(self.ids(ideia), [], ideia)

    def test_rodada_entrega_os_passos_ao_construtor(self):
        pasta, conjunto = self.base / "ideia", self.base / "conjunto.json"
        motor.criar_ideia(pasta, "app com login", raiz=self.base)
        (pasta / "ciclo").mkdir()
        (pasta / "ciclo/construtor.py").write_text(CONSTRUTOR, encoding="utf-8")
        (pasta / "ciclo/julgador.py").write_text("def julgar(*a, **k):\n    return {}\n", encoding="utf-8")
        registro = []
        real = motor.executar_rodada

        def espiar(*a, **k):
            registro.append(k["indice_fichas"])
            k["conjunto"] = conjunto
            with mock.patch.object(motor.conjunto_mod, "ler_conjunto", return_value=[]):
                return real(*a, **k)

        escopo = json.loads(ESCOPO)
        (pasta / "escopo.json").write_text(json.dumps(escopo), encoding="utf-8")
        with mock.patch.object(motor, "executar_rodada", espiar):
            codigo, saida, erro = self.chamar("rodada", str(pasta))
        self.assertEqual(codigo, 0, erro)
        visto = json.loads((pasta / "ciclo/visto.json").read_text(encoding="utf-8"))
        self.assertEqual([f["id"] for f in visto], ["SIT-017"])
        self.assertIn("segurança por linha", " ".join(visto[0]["passos"]))
        self.assertIn("Skills usadas: SIT-017", saida)

    def test_escolha_da_ideia_nao_muda_no_meio(self):
        estado = {"ideia": "app com login", "biblioteca": {"fichas": ["PRG-005"], "historico": []}}
        self.assertEqual([f["id"] for f in skills.da_ideia(estado)[0]], ["PRG-005"])

    def test_acerto_da_preferencia(self):
        ideia = "servidor mcp"
        antes = self.ids(ideia)
        self.assertGreater(len(antes), 1)
        for _ in range(5):
            skills.registrar_acerto([antes[-1]])
        self.assertEqual(self.ids(ideia)[0], antes[-1])

    def test_atualizar_baixa_skill_nova(self):
        nova = {"id": "NOV-001", "titulo": "Nova", "problema": "assunto xilofone", "termos": ["xilofone"], "passos": ["a"]}
        self.assertEqual(skills.atualizar(lambda *a, **k: io.BytesIO(json.dumps({"fichas": [nova]}).encode())), 1)
        self.assertEqual(self.ids("tocar xilofone"), ["NOV-001"])
        self.assertEqual(self.ids("app com login")[0], "SIT-017")

    def test_download_ruim_nao_substitui(self):
        def sem_rede(*a, **k):
            raise OSError("sem rede")
        ruins = [lambda *a, _c=c, **k: io.BytesIO(_c) for c in
                 (b"\xff\xfe", b"<html>", b"{}", b"[]", b"5", b'[{"id":"X","problema":"y"}]', b" " * (skills.TAMANHO_MAXIMO + 1))]
        for abrir in ruins + [sem_rede]:
            with self.assertRaises(skills.SkillsErro):
                skills.atualizar(abrir)
        self.assertFalse((self.base / "usuario/skills.json").exists())

    def test_arquivo_baixado_estragado_avisa_e_segue(self):
        (self.base / "usuario").mkdir()
        (self.base / "usuario/skills.json").write_text("{", encoding="utf-8")
        codigo, saida, erro = self.chamar("skills", "app com login")
        self.assertEqual(codigo, 0)
        self.assertIn("SIT-017", saida)
        self.assertIn("--atualizar", erro)


ESCOPO = '{"arquivos": ["app.py"], "criterio_aceitacao": "abre"}'

if __name__ == "__main__":
    unittest.main()
