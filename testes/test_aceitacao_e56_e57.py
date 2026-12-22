import subprocess
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


class TestAceitacaoE56E57(unittest.TestCase):
    def test_aceitacao_E56(self):
        resultado = subprocess.run(
            [sys.executable, '-I', 'provas/aceitacao_e56_e57.py'],
            cwd=RAIZ,
            capture_output=True,
            text=True,
        )
        linhas = resultado.stdout.splitlines()
        selecionadas = [
            linha for linha in linhas
            if linha.startswith('CONFIRMADO | E56')
            or linha.startswith('NAO CONFIRMADO | E56')
        ]
        self.assertEqual(len(selecionadas), 1)
        self.assertFalse(any(linha.startswith('NAO RODOU') for linha in linhas))

    def test_aceitacao_E57(self):
        resultado = subprocess.run(
            [sys.executable, '-I', 'provas/aceitacao_e56_e57.py'],
            cwd=RAIZ,
            capture_output=True,
            text=True,
        )
        linhas = resultado.stdout.splitlines()
        selecionadas = [
            linha for linha in linhas
            if linha.startswith('CONFIRMADO | E57')
            or linha.startswith('NAO CONFIRMADO | E57')
        ]
        self.assertEqual(len(selecionadas), 1)
        self.assertFalse(any(linha.startswith('NAO RODOU') for linha in linhas))


if __name__ == '__main__':
    unittest.main()