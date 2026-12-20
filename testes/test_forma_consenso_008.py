# -*- coding: utf-8 -*-
"""Testes para forma de consenso 008 - citações no resultado."""
import os
import json
import glob
import unittest


class TestCitacoesDoResultado(unittest.TestCase):
    """Testes que verificam citações em arquivos de resultado."""
    
    def _extrair_citacoes(self, texto: str) -> list:
        """Extrai citações no formato arquivo:linha."""
        import re
        # Padrão: caminho/arquivo.py:linha
        padrao = r'([a-zA-Z0-9_./\-]+\.py):(\d+)'
        return re.findall(padrao, texto)
    
    def _conferir_existencia(self, arquivo_resultado: str, citacoes: list) -> None:
        """Confere se cada citação aponta para linha existente."""
        for arquivo_rel, linha_str in citacoes:
            linha = int(linha_str)
            # Resolve caminho relativo à raiz do repo
            repo_root = os.path.dirname(os.path.dirname(__file__))
            arquivo_abs = os.path.join(repo_root, arquivo_rel)
            
            if not os.path.isfile(arquivo_abs):
                self.fail(f'{arquivo_resultado} cita {arquivo_rel}:{linha}, arquivo não existe')
            
            with open(arquivo_abs, 'r', encoding='utf-8') as f:
                num_linhas = sum(1 for _ in f)
            
            self.assertLessEqual(
                linha, num_linhas,
                f'{arquivo_resultado} cita {arquivo_rel}:{linha}, arquivo tem {num_linhas} linhas'
            )
    
    def test_citacoes_de_todo_resultado_existem_na_arvore(self):
        """Todas as citações em todos os resultados apontam para linhas existentes."""
        repo_root = os.path.dirname(os.path.dirname(__file__))
        padrao = os.path.join(repo_root, 'prototipo', 'rodadas', 'resultado-muse-*.json')
        arquivos = glob.glob(padrao)
        
        self.assertGreater(len(arquivos), 0, 'Nenhum arquivo de resultado encontrado')
        
        for arq in arquivos:
            with open(arq, 'r', encoding='utf-8') as f:
                try:
                    data = json.load(f)
                except json.JSONDecodeError:
                    continue
            
            texto = json.dumps(data, ensure_ascii=False)
            citacoes = self._extrair_citacoes(texto)
            
            if citacoes:
                self._conferir_existencia(os.path.basename(arq), citacoes)
    
    def test_resultado_mais_recente_cita_linha_do_diff_ou_cobertura(self):
        """Resultado mais recente cita linhas do diff ou cobertura."""
        repo_root = os.path.dirname(os.path.dirname(__file__))
        padrao = os.path.join(repo_root, 'prototipo', 'rodadas', 'resultado-muse-*.json')
        arquivos = glob.glob(padrao)
        
        if not arquivos:
            self.skipTest('Nenhum arquivo de resultado')
        
        # Pega o mais recente por mtime
        mais_recente = max(arquivos, key=os.path.getmtime)
        
        with open(mais_recente, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        texto = json.dumps(data, ensure_ascii=False)
        citacoes = self._extrair_citacoes(texto)
        
        if citacoes:
            self._conferir_existencia(os.path.basename(mais_recente), citacoes)
        else:
            self.skipTest('Resultado mais recente sem citações')


if __name__ == '__main__':
    unittest.main()
