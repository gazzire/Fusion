import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "prototipo"))

import biblioteca
from biblioteca import Biblioteca, ErroBiblioteca


class TestBiblioteca(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.bib = Biblioteca(os.path.join(self.tmp, "biblioteca.json"))
        self.bib.registrar_ficha("VID-001", "Vídeo", "github", "MIT")
        self.bib.registrar_ficha("VID-002", "Vídeo", "youtube", "MIT")

    def test_emprestimo_e_devolucao_gravam_historico(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        self.bib.devolver("VID-001", "funcionou", "video de lancamento", "prototipo/motor.py:10")
        ficha = self.bib.dados["fichas"]["VID-001"]
        self.assertEqual(len(ficha["historico"]), 1)
        self.assertEqual(ficha["historico"][0]["resultado"], "funcionou")

    def test_ficha_emprestada_nao_empresta_de_novo(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("VID-001", "muse2", 9)

    def test_devolucao_exige_evidencia(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        with self.assertRaises(ErroBiblioteca):
            self.bib.devolver("VID-001", "funcionou", "uso", "sem evidencia")

    def test_devolucao_sem_emprestimo_falha(self):
        with self.assertRaises(ErroBiblioteca):
            self.bib.devolver("VID-001", "funcionou", "uso", "prototipo/motor.py:10")

    def test_atraso_aparece_na_rodada_seguinte(self):
        self.bib.emprestar("VID-001", "muse1", 9)
        self.assertEqual(len(self.bib.atrasos(10)), 1)
        self.assertEqual(len(self.bib.atrasos(9)), 0)

    def test_escolha_prefere_uso_provado(self):
        self.bib.emprestar("VID-002", "muse1", 9)
        self.bib.devolver(
            "VID-002", "funcionou", "uso",
            "comando: python -m unittest | saida: OK",
        )
        ordem = [f["codigo"] for f in self.bib.escolher("Vídeo")]
        self.assertEqual(ordem[0], "VID-002")


class TestBibliotecaRodada011(unittest.TestCase):
    """Rodada 011, escapes E18 a E22: um teste por item de 7b (a a e),
    cada um quebrando no código anterior e passando depois. Pastas
    temporárias: nada grava em prototipo/rodadas."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.caminho = os.path.join(self.tmp, "biblioteca.json")
        self.bib = Biblioteca(self.caminho)
        self.bib.registrar_ficha("VID-001", "Vídeo", "github", "MIT")
        self.bib.registrar_ficha("VID-002", "Vídeo", "youtube", "MIT")

    def test_a_emprestimo_concorrente_da_mesma_ficha_e_recusado(self):
        # E18: duas instâncias sobre o mesmo arquivo não emprestam a
        # mesma ficha, e a escrita da primeira não é perdida.
        outra = Biblioteca(self.caminho)
        self.bib.emprestar("VID-001", "muse1", 11)
        with self.assertRaises(ErroBiblioteca):
            outra.emprestar("VID-001", "muse2", 11)
        disco = json.load(open(self.caminho, encoding="utf-8"))
        self.assertEqual(
            [e["executora"] for e in disco["emprestimos"]], ["muse1"]
        )
        # Escrita de outra ficha pela segunda instância não apaga a
        # primeira: a gravação parte do disco relido.
        outra.emprestar("VID-002", "muse2", 11)
        disco = json.load(open(self.caminho, encoding="utf-8"))
        self.assertEqual(len(disco["emprestimos"]), 2)

    def test_b_falha_de_gravacao_nao_muda_memoria_nem_disco(self):
        # E19 e E24: gravação que falha deixa memória e disco como
        # estavam, sai como ErroBiblioteca (nunca OSError cru), não
        # deixa temporário para trás e a retentativa se comporta como
        # se nada tivesse acontecido.
        with mock.patch.object(
            biblioteca.os, "replace", side_effect=OSError("disco cheio simulado")
        ):
            with self.assertRaises(ErroBiblioteca):
                self.bib.emprestar("VID-001", "muse1", 11)
        self.assertEqual(self.bib.dados["emprestimos"], [])
        disco = json.load(open(self.caminho, encoding="utf-8"))
        self.assertEqual(disco["emprestimos"], [])
        self.assertEqual(
            [n for n in os.listdir(self.tmp) if n.endswith(".tmp")], []
        )
        self.bib.emprestar("VID-001", "muse1", 11)
        with mock.patch.object(
            biblioteca.os, "replace", side_effect=OSError("disco cheio simulado")
        ):
            with self.assertRaises(ErroBiblioteca):
                self.bib.devolver(
                    "VID-001", "funcionou", "uso", "prototipo/motor.py:10"
                )
        disco = json.load(open(self.caminho, encoding="utf-8"))
        self.assertIsNone(disco["emprestimos"][0]["devolucao"])
        self.assertEqual(
            [n for n in os.listdir(self.tmp) if n.endswith(".tmp")], []
        )
        devolucao = self.bib.devolver(
            "VID-001", "funcionou", "uso", "prototipo/motor.py:10"
        )
        self.assertEqual(devolucao["devolucao"]["resultado"], "funcionou")
        disco = json.load(open(self.caminho, encoding="utf-8"))
        self.assertEqual(len(disco["fichas"]["VID-001"]["historico"]), 1)

    def test_c_tipo_e_forma_invalida_viram_erro_da_biblioteca(self):
        # E20: nenhuma exceção crua sai; tipo errado e arquivo fora da
        # forma viram ErroBiblioteca, e veneno de tipo não persiste.
        self.bib.emprestar("VID-001", "muse1", 11)
        for evidencia in (5, ["a.py:1"], b"a.py:1", None):
            with self.assertRaises(ErroBiblioteca):
                self.bib.devolver("VID-001", "funcionou", "uso", evidencia)
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("VID-002", "muse1", "9")
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("VID-002", "muse1", True)
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("VID-002", "", 11)
        with self.assertRaises(ErroBiblioteca):
            self.bib.emprestar("VID-002", 7, 11)
        with self.assertRaises(ErroBiblioteca):
            self.bib.atrasos("11")
        for conteudo in ('{"fichas": ', "[]", "{}"):
            caminho = os.path.join(tempfile.mkdtemp(), "y.json")
            open(caminho, "w", encoding="utf-8").write(conteudo)
            with self.assertRaises(ErroBiblioteca):
                Biblioteca(caminho)
        # Rodada texto gravada por fora não entra: a forma do arquivo
        # é conferida na leitura e atrasos nunca levanta TypeError.
        caminho = os.path.join(tempfile.mkdtemp(), "z.json")
        veneno = {
            "fichas": {
                "X-1": {
                    "codigo": "X-1", "categoria": "Vídeo", "origem": "g",
                    "licenca": "MIT", "historico": [],
                }
            },
            "emprestimos": [
                {
                    "codigo": "X-1", "executora": "muse1", "rodada": "9",
                    "instante_emprestimo": "2026-12-19T01:00:00+00:00",
                    "devolucao": None,
                }
            ],
        }
        open(caminho, "w", encoding="utf-8").write(json.dumps(veneno))
        with self.assertRaises(ErroBiblioteca):
            Biblioteca(caminho)

    def test_d_evidencia_e_conferida_na_arvore(self):
        # E21: formato sozinho não vale. Arquivo e linha precisam
        # existir na árvore, comando precisa da saída registrada, e
        # quebra de linha final ou dígito fora do ASCII não passam.
        raiz = tempfile.mkdtemp()
        open(os.path.join(raiz, "prova.py"), "w", encoding="utf-8").write(
            "um\ndois\ntres\n"
        )
        bib = Biblioteca(os.path.join(self.tmp, "com-raiz.json"), raiz=raiz)
        bib.registrar_ficha("VID-001", "Vídeo", "github", "MIT")
        bib.emprestar("VID-001", "muse1", 11)
        for falsa in (
            "nao/existe.py:1",
            "prova.py:99",
            "prova.py:0",
            "prova.py:1\n",
            "prova.py:٣",
            "comando: nunca executado",
            "../fora.py:1",
        ):
            with self.assertRaises(ErroBiblioteca, msg=falsa):
                bib.devolver("VID-001", "funcionou", "uso", falsa)
        bib.devolver("VID-001", "funcionou", "uso", "prova.py:2")
        bib.emprestar("VID-001", "muse1", 11)
        bib.devolver(
            "VID-001", "funcionou", "uso",
            "comando: python -m unittest | saida: OK",
        )
        self.assertEqual(len(bib.dados["fichas"]["VID-001"]["historico"]), 2)

    def test_e_registro_preserva_campo_omitido_e_historico(self):
        # E22: registrar de novo sem licença preserva a anterior; só o
        # campo informado troca, e o histórico fica intacto.
        self.bib.emprestar("VID-001", "muse1", 11)
        self.bib.devolver("VID-001", "funcionou", "uso", "prototipo/motor.py:10")
        self.bib.registrar_ficha("VID-001", "Vídeo", "github")
        ficha = self.bib.dados["fichas"]["VID-001"]
        self.assertEqual(ficha["licenca"], "MIT")
        self.assertEqual(len(ficha["historico"]), 1)
        self.bib.registrar_ficha("VID-001", None, None, "Apache-2.0")
        ficha = self.bib.dados["fichas"]["VID-001"]
        self.assertEqual(ficha["licenca"], "Apache-2.0")
        self.assertEqual(ficha["categoria"], "Vídeo")
        self.assertEqual(ficha["origem"], "github")
        self.assertEqual(len(ficha["historico"]), 1)


class TestBibliotecaRodada012(unittest.TestCase):
    """Rodada 012, escapes E23 a E25: trava de arquivo na seção
    crítica inteira, temporário de nome único com OSError virando
    ErroBiblioteca, e leitura que relê o disco. Cada teste quebra
    no código anterior e passa depois (regra 10)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.caminho = os.path.join(self.tmp, "biblioteca.json")
        self.bib = Biblioteca(self.caminho)
        self.bib.registrar_ficha("VID-001", "Vídeo", "github", "MIT")
        self.bib.registrar_ficha("VID-002", "Vídeo", "youtube", "MIT")

    def test_a_processos_reais_disputam_a_mesma_ficha(self):
        # E23 e E24 com processos reais (complemento da reapreciação
        # 013): 50 subprocessos empurram o mesmo instante com
        # relógio comum e disputam a mesma ficha, 3 repetições. A
        # propriedade afirmada: exatamente um "ok", os demais
        # recusam com ErroBiblioteca, nenhuma exceção crua, e o
        # disco guarda exatamente um empréstimo aberto.
        import subprocess
        import time
        from pathlib import Path

        pasta_trabalhador = tempfile.mkdtemp()
        trabalhador = Path(pasta_trabalhador) / "w.py"
        trabalhador.write_text(
            "import sys, time\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "import biblioteca as B\n"
            "caminho, nome, go = sys.argv[2], sys.argv[3], float(sys.argv[4])\n"
            "b = B.Biblioteca(caminho)\n"
            "while time.time() < go: pass\n"
            "try:\n"
            "    b.emprestar('VID-001', nome, 12); print('ok')\n"
            "except B.ErroBiblioteca: print('recusa')\n"
            "except BaseException as e: print('CRUA ' + type(e).__name__)\n",
            encoding="utf-8",
        )
        prototipo = os.path.join(os.path.dirname(__file__), "..", "prototipo")
        for repeticao in range(3):
            pasta = tempfile.mkdtemp()
            caminho = os.path.join(pasta, "b.json")
            Biblioteca(caminho).registrar_ficha("VID-001", "Vídeo", "g", "MIT")
            go = time.time() + 0.5
            processos = [
                subprocess.Popen(
                    [sys.executable, "-I", str(trabalhador), prototipo,
                     caminho, f"muse{i}", str(go)],
                    stdout=subprocess.PIPE, text=True,
                )
                for i in range(50)
            ]
            saidas = [p.communicate()[0].strip() for p in processos]
            self.assertEqual(saidas.count("ok"), 1, f"repeticao {repeticao}: {saidas}")
            self.assertEqual(saidas.count("recusa"), 49, f"repeticao {repeticao}: {saidas}")
            disco = json.load(open(caminho, encoding="utf-8"))
            Biblioteca(caminho)  # propriedade (3) da regra 22
            abertos = [e for e in disco["emprestimos"] if e["devolucao"] is None]
            self.assertEqual(len(abertos), 1)
            self.assertEqual(
                [n for n in os.listdir(pasta) if n.endswith(".tmp")], []
            )

    def test_b_segunda_instancia_na_janela_recusa_por_trava(self):
        # E23 determinístico: o gancho em _ler_disco injeta a segunda
        # instância na janela entre ler e gravar da primeira. Com a
        # trava ocupada e espera curta, a segunda recusa com
        # ErroBiblioteca e a primeira termina; um único empréstimo.
        a = Biblioteca(self.caminho)
        b = Biblioteca(self.caminho)
        b.espera_trava = 0.2
        original = Biblioteca._ler_disco
        resposta = {}

        def ler_com_intruso(instancia):
            dados = original(instancia)
            if instancia is a and resposta.get("armado") and "feito" not in resposta:
                resposta["feito"] = True
                try:
                    b.emprestar("VID-001", "muse2", 12)
                    resposta["b"] = "ok"
                except ErroBiblioteca:
                    resposta["b"] = "recusa"
                except BaseException as erro:  # noqa: BLE001
                    resposta["b"] = f"crua {type(erro).__name__}"
            return dados

        Biblioteca._ler_disco = ler_com_intruso
        try:
            resposta["armado"] = True
            a.emprestar("VID-001", "muse1", 12)
        finally:
            Biblioteca._ler_disco = original
        self.assertTrue(resposta.get("feito"), "gancho nao disparou")
        self.assertEqual(resposta.get("b"), "recusa")
        disco = json.load(open(self.caminho, encoding="utf-8"))
        self.assertEqual(
            [e["executora"] for e in disco["emprestimos"]], ["muse1"]
        )

    def test_c_temporario_unico_e_sem_residuo(self):
        # E24: a gravação de outra instância dentro da janela do
        # os.replace não quebra a primeira com FileNotFoundError; o
        # temporário tem nome único por gravação e nenhum sobra.
        a = Biblioteca(self.caminho)
        b = Biblioteca(self.caminho)
        b.espera_trava = 0.2
        replace_real = biblioteca.os.replace
        estado = {"feito": False, "origens": []}

        def replace_com_intruso(origem, destino):
            estado["origens"].append(origem)
            if not estado["feito"]:
                estado["feito"] = True
                try:
                    b.emprestar("VID-002", "muse2", 12)
                    estado["b"] = "ok"
                except ErroBiblioteca:
                    estado["b"] = "recusa"
            return replace_real(origem, destino)

        with mock.patch.object(biblioteca.os, "replace", replace_com_intruso):
            a.emprestar("VID-001", "muse1", 12)
        self.assertEqual(estado.get("b"), "recusa")
        self.assertTrue(estado["origens"])
        for origem in estado["origens"]:
            self.assertNotEqual(origem, self.caminho + ".tmp")
        self.assertEqual(
            [n for n in os.listdir(self.tmp) if n.endswith(".tmp")], []
        )
        disco = json.load(open(self.caminho, encoding="utf-8"))
        self.assertEqual(len(disco["emprestimos"]), 1)

    def test_d_diretorio_sem_escrita_vira_erro_da_biblioteca(self):
        # E24: diretório sem permissão de escrita levanta
        # ErroBiblioteca, nunca PermissionError cru; memória e disco
        # intactos. Como root o chmod não restringe: pula.
        if os.geteuid() == 0:
            self.skipTest("executado como root; chmod nao restringe")
        import stat

        os.chmod(self.tmp, stat.S_IRUSR | stat.S_IXUSR)
        try:
            with self.assertRaises(ErroBiblioteca):
                self.bib.emprestar("VID-001", "muse1", 12)
            self.assertEqual(self.bib.dados["emprestimos"], [])
        finally:
            os.chmod(self.tmp, stat.S_IRWXU)
        disco = json.load(open(self.caminho, encoding="utf-8"))
        self.assertEqual(disco["emprestimos"], [])

    def test_e_leitura_rele_o_disco(self):
        # E25: instância criada antes do empréstimo de outra enxerga
        # o atraso e a ordem nova de uso provado.
        leitora = Biblioteca(self.caminho)
        self.bib.emprestar("VID-001", "muse1", 5)
        self.assertEqual(
            [e["codigo"] for e in leitora.atrasos(12)], ["VID-001"]
        )
        self.bib.emprestar("VID-002", "muse1", 5)
        self.bib.devolver(
            "VID-002", "funcionou", "uso",
            "comando: python -m unittest | saida: OK",
        )
        ordem = [f["codigo"] for f in leitora.escolher("Vídeo")]
        self.assertEqual(ordem[0], "VID-002")

    def test_f_enospc_no_meio_da_escrita_nao_deixa_residuo(self):
        # E24 (reapreciação 013, M2b e M2b'): falha de disco cheio
        # injetada no meio de json.dump não deixa .tmp parcial, não
        # muda memória nem disco, e sai como ErroBiblioteca.
        antes_mem = json.dumps(self.bib.dados, sort_keys=True)
        antes_disco = open(self.caminho, encoding="utf-8").read()

        def despejar_quebrado(dados, arquivo, **kwargs):
            arquivo.write('{"fichas": ')
            raise OSError(28, "No space left on device")

        with mock.patch.object(biblioteca.json, "dump", despejar_quebrado):
            with self.assertRaises(ErroBiblioteca):
                self.bib.emprestar("VID-001", "muse1", 12)
        self.assertEqual(json.dumps(self.bib.dados, sort_keys=True), antes_mem)
        self.assertEqual(
            open(self.caminho, encoding="utf-8").read(), antes_disco
        )
        self.assertEqual(
            [n for n in os.listdir(self.tmp) if n.endswith(".tmp")], []
        )
        # A retentativa funciona como se nada tivesse acontecido.
        self.bib.emprestar("VID-001", "muse1", 12)

    def test_g_processos_reais_fichas_distintas(self):
        # E23 com fichas DISTINTAS (complemento da reapreciação
        # 014, regra 22): 50 subprocessos, cada um emprestando a
        # sua ficha, 5 repetições. Três propriedades: (2) todo
        # "ok" devolvido está gravado no disco (número de ok igual
        # ao de empréstimos abertos; quem não consegue a trava no
        # prazo recusa com ErroBiblioteca e não conta como ok);
        # (3) depois da disputa o arquivo definitivo continua
        # JSON válido, Biblioteca(caminho) abre sem erro e nenhum
        # .tmp sobra. No código anterior esta prova quebra:
        # ok=36 e disco=28, ok=36 e disco=22, e JSON inválido
        # numa terceira repetição (prova-antes-014 da ponte).
        import subprocess
        import time
        from pathlib import Path

        pasta_trabalhador = tempfile.mkdtemp()
        trabalhador = Path(pasta_trabalhador) / "w.py"
        trabalhador.write_text(
            "import sys, time\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "import biblioteca as B\n"
            "caminho, codigo, nome, go = sys.argv[2], sys.argv[3], sys.argv[4], float(sys.argv[5])\n"
            "b = B.Biblioteca(caminho)\n"
            "while time.time() < go: pass\n"
            "try:\n"
            "    b.emprestar(codigo, nome, 12); print('ok')\n"
            "except B.ErroBiblioteca: print('recusa')\n"
            "except BaseException as e: print('CRUA ' + type(e).__name__)\n",
            encoding="utf-8",
        )
        prototipo = os.path.join(os.path.dirname(__file__), "..", "prototipo")
        for repeticao in range(5):
            pasta = tempfile.mkdtemp()
            caminho = os.path.join(pasta, "b.json")
            bib = Biblioteca(caminho)
            for i in range(50):
                bib.registrar_ficha(f"VID-{i:03d}", "Vídeo", "g", "MIT")
            go = time.time() + 0.6
            processos = [
                subprocess.Popen(
                    [sys.executable, "-I", str(trabalhador), prototipo,
                     caminho, f"VID-{i:03d}", f"muse{i}", str(go)],
                    stdout=subprocess.PIPE, text=True,
                )
                for i in range(50)
            ]
            saidas = [p.communicate()[0].strip() for p in processos]
            cruas = [s for s in saidas if s.startswith("CRUA")]
            self.assertEqual(cruas, [], f"repeticao {repeticao}: {saidas}")
            # Propriedade (3): JSON válido e Biblioteca abre.
            disco = json.load(open(caminho, encoding="utf-8"))
            Biblioteca(caminho)
            abertos = [e for e in disco["emprestimos"] if e["devolucao"] is None]
            # Propriedade (2): ok devolvido == empréstimo no disco.
            self.assertEqual(
                saidas.count("ok"), len(abertos),
                f"repeticao {repeticao}: ok={saidas.count('ok')} disco={len(abertos)}",
            )
            self.assertEqual(
                sorted(e["codigo"] for e in abertos),
                sorted(f"VID-{i:03d}" for i, s in enumerate(saidas) if s == "ok"),
            )
            self.assertEqual(
                [n for n in os.listdir(pasta) if n.endswith(".tmp")], []
            )


if __name__ == "__main__":
    unittest.main()
