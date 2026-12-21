import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'prototipo'))
import tempfile
import unittest
from pathlib import Path

from biblioteca_coletiva import BibliotecaColetiva, gravador_atomico_porteiro_padrao


class TestBibliotecaColetiva(unittest.TestCase):
    def test_fluxo_completo_registrar_buscar_revogar(self):
        with tempfile.TemporaryDirectory() as tmp:
            arq = Path(tmp) / "biblioteca_coletiva.json"
            bib = BibliotecaColetiva(arq)

            ficha = bib.registrar_ficha(
                problema="JSONDecodeError na fusão de estado",
                solucao="Unir dicionários de forma determinística e gravar atomicamente com allow_nan=False.",
                origem="gazzire/fusion",
                rodada="028",
                prova="test_correcao_pedido_28.py OK",
                sentinela_aprovou=True,
                prova_executavel=True,
                gravar_porteiro=gravador_atomico_porteiro_padrao,
            )

            achadas = bib.buscar_por_problema("JSONDecodeError")
            self.assertEqual(len(achadas), 1)
            self.assertEqual(achadas[0]["id"], ficha["id"])
            self.assertEqual(achadas[0]["proveniencia"]["rodada"], "028")

            bib.revogar_ficha(
                ficha_id=ficha["id"],
                motivo="Substituída por contrato de esquema estrito.",
                autor_julgamento="sentinela",
                gravar_porteiro=gravador_atomico_porteiro_padrao,
            )

            self.assertEqual(bib.buscar_por_problema("JSONDecodeError"), [])

    def test_recusa_sem_sentinela_ou_sem_prova_executavel(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = BibliotecaColetiva(Path(tmp) / "bib.json")
            with self.assertRaises(PermissionError):
                bib.registrar_ficha(
                    problema="p",
                    solucao="s",
                    origem="repo",
                    rodada="1",
                    prova="ok",
                    sentinela_aprovou=False,
                    prova_executavel=True,
                    gravar_porteiro=gravador_atomico_porteiro_padrao,
                )
            with self.assertRaises(ValueError):
                bib.registrar_ficha(
                    problema="p",
                    solucao="s",
                    origem="repo",
                    rodada="1",
                    prova="ok",
                    sentinela_aprovou=True,
                    prova_executavel=False,
                    gravar_porteiro=gravador_atomico_porteiro_padrao,
                )

    def test_recusa_dados_pessoais_e_drive_pessoal(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = BibliotecaColetiva(Path(tmp) / "bib.json")
            for texto_ruim in (
                "contato usuario@exemplo.com",
                "cpf 123.456.789-00",
                "chave sk-1234567890abcdef",
                "arquivo em https://drive.google.com/file/d/123",
                "caminho /Users/andre/projeto",
            ):
                with self.assertRaises(ValueError):
                    bib.registrar_ficha(
                        problema=texto_ruim,
                        solucao="solucao valida",
                        origem="repo",
                        rodada="1",
                        prova="teste ok",
                        sentinela_aprovou=True,
                        prova_executavel=True,
                        gravar_porteiro=gravador_atomico_porteiro_padrao,
                    )

    def test_recusa_escrita_sem_porteiro(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = BibliotecaColetiva(Path(tmp) / "bib.json")
            with self.assertRaises(PermissionError):
                bib.registrar_ficha(
                    problema="p",
                    solucao="s",
                    origem="repo",
                    rodada="1",
                    prova="ok",
                    sentinela_aprovou=True,
                    prova_executavel=True,
                    gravar_porteiro=None,  # type: ignore[arg-type]
                )


if __name__ == "__main__":
    unittest.main()
