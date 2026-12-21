import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ_TESTE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_TESTE / "prototipo"))
sys.path.insert(0, str(RAIZ_TESTE / "kernel"))

from exportacao_reunioes import (
    exportar_ata_via_porteiro,
    gerar_docx_ata,
    gerar_pdf_ata,
    reler_e_conferir_docx,
    reler_e_conferir_pdf,
)
from porteiro_incremental import PorteiroIncremental


class TestExportacaoReunioes(unittest.TestCase):
    def _dados_reuniao(self):
        reuniao = {
            "titulo": "Alinhamento semanal",
            "data_hora": "2026-12-22 10:00",
            "participantes": ["Ana", "Andre"],
            "pauta": "Fechar metas e exportacao",
        }
        trechos = [
            {
                "falante": "Andre",
                "tempo": "00:02:15",
                "texto": "Precisamos da exportacao sem biblioteca externa.",
                "prova": "ATA-TRECHO-001",
            },
            {
                "falante": "Ana",
                "tempo": "00:05:40",
                "texto": "Aprovado com teste que rele o arquivo gerado.",
                "prova": "ATA-TRECHO-002",
            },
        ]
        return reuniao, trechos

    def test_1_gerar_e_reler_pdf_em_biblioteca_padrao(self):
        reuniao, trechos = self._dados_reuniao()
        pdf_bytes = gerar_pdf_ata(reuniao, trechos)
        prova = reler_e_conferir_pdf(
            pdf_bytes,
            ["Alinhamento semanal", "Andre", "00:02:15", "ATA-TRECHO-001", "ATA-TRECHO-002"],
        )
        self.assertTrue(prova["ok"])
        self.assertTrue(prova["cabecalho_ok"])
        self.assertTrue(prova["eof_ok"])
        self.assertEqual(prova["faltando"], [])

    def test_2_gerar_e_reler_docx_em_biblioteca_padrao(self):
        reuniao, trechos = self._dados_reuniao()
        docx_bytes = gerar_docx_ata(reuniao, trechos)
        prova = reler_e_conferir_docx(
            docx_bytes,
            ["Alinhamento semanal", "Ana", "00:05:40", "ATA-TRECHO-001", "ATA-TRECHO-002"],
        )
        self.assertTrue(prova["ok"])
        self.assertTrue(prova["estrutura_ok"])
        self.assertEqual(prova["faltando"], [])

    def test_3_exportar_via_porteiro_gera_prova_executada_e_sem_palavra_proibida(self):
        reuniao, trechos = self._dados_reuniao()
        with tempfile.TemporaryDirectory() as tmp:
            porteiro = PorteiroIncremental(
                Path(tmp),
                "ideia-reunioes-exportacao",
                ["PROVA_EXPORTACAO.json"],
            )
            prova = exportar_ata_via_porteiro(porteiro, reuniao, trechos)
            self.assertEqual(prova["status"], "provado")
            self.assertTrue(prova["pdf"]["ok"])
            self.assertTrue(prova["docx"]["ok"])

            dir_out = Path(tmp) / "ideia-reunioes-exportacao"
            self.assertTrue((dir_out / "ATA_REUNIAO.pdf").exists())
            self.assertTrue((dir_out / "ATA_REUNIAO.docx").exists())
            texto_prova = (dir_out / "PROVA_EXPORTACAO.json").read_text(encoding="utf-8")
            self.assertNotIn("cartão", texto_prova.lower())
            self.assertNotIn("cartao", texto_prova.lower())
            dados = json.loads(texto_prova)
            self.assertEqual(dados["status"], "provado")

    def test_4_primeira_ideia_troca_sem_prova_pela_prova_executada(self):
        from primeira_ideia_reunioes import executar_primeira_ideia_reunioes

        with tempfile.TemporaryDirectory() as tmp:
            rel = executar_primeira_ideia_reunioes(
                Path(tmp), rodada_id="ideia-reunioes-exportacao")
            self.assertTrue(rel["entregue"])
            self.assertEqual(rel["exportacao"]["status"], "provado")
            self.assertTrue(rel["exportacao"]["pdf"]["ok"])
            self.assertTrue(rel["exportacao"]["docx"]["ok"])
            self.assertEqual(rel["sem_prova"], [])

            dir_out = Path(tmp) / "ideia-reunioes-exportacao"
            for arq in ("ATA_REUNIAO.pdf", "ATA_REUNIAO.docx",
                        "PROVA_EXPORTACAO.json", "RELATORIO_FINAL.json"):
                self.assertTrue((dir_out / arq).exists(), f"faltou {arq}")
            dados = json.loads(
                (dir_out / "RELATORIO_FINAL.json").read_text(encoding="utf-8"))
            self.assertEqual(dados["exportacao"]["status"], "provado")
            self.assertEqual(dados["sem_prova"], [])


if __name__ == "__main__":
    unittest.main()
