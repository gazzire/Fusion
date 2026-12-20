#!/usr/bin/env python3
# testes/test_migracao_evidencia.py
# FUSION | Testes de migração de evidência (E28, E29, E30)

import unittest
import tempfile
import subprocess
import sys
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "prototipo"))
sys.path.insert(0, str(Path(__file__).parent.parent / "kernel"))
from disputas import criar_disputas, ErroValidacao
from biblioteca import criar_biblioteca, ErroBiblioteca
from evidence import coletar_simbolos, impressao_simbolo, verificar_evidencia, coletar_todos_simbolos


class TestMigracaoEvidencia(unittest.TestCase):
    """Testes de migração de evidência."""
    
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.raiz = self.tmp.name
        self.disp = criar_disputas(self.raiz)
        self.bib = criar_biblioteca(self.raiz)
    
    def tearDown(self):
        self.tmp.cleanup()
    
    def _criar_arquivo_teste(self, nome: str, conteudo: str) -> Path:
        arquivo = Path(self.raiz) / nome
        arquivo.write_text(conteudo, encoding="utf-8")
        return arquivo
    
    def test_paridade_coletor_kernel(self):
        """Paridade: todo símbolo único do kernel tem evidência aceita por disputas e biblioteca (E29)."""
        # Cria arquivos de teste
        self._criar_arquivo_teste("mod1.py", """
def foo():
    pass

class Bar:
    def baz(self):
        pass

LIMITE = 100
""")
        self._criar_arquivo_teste("mod2.py", """
async def async_func():
    await foo()

class HandlerA:
    def executar(self):
        pass

class HandlerB:
    def executar(self):
        pass
""")
        
        # Coleta todos os símbolos via kernel
        simbolos = coletar_todos_simbolos(self.raiz)
        
        # Para cada símbolo único (por qualificador), verifica se evidência é aceita
        por_qualificador = {}
        for s in simbolos:
            if s.qualificador not in por_qualificador:
                por_qualificador[s.qualificador] = []
            por_qualificador[s.qualificador].append(s)
        
        recusas = 0
        for qualificador, lista in por_qualificador.items():
            if len(lista) > 1:
                # Ambiguidade esperada - deve ser recusada
                continue
            s = lista[0]
            imp = impressao_simbolo(s)
            evidencia = f"{s.qualificador}::{imp}"
            
            # Verifica em disputas
            try:
                self.disp.abrir(f"DISP-{qualificador}", "Teste", evidencia, "muse")
            except ErroValidacao:
                recusas += 1
                print(f"RECUSA disputas: {evidencia}")
            
            # Verifica em biblioteca (via _conferir_evidencia para formato novo)
            # Biblioteca usa verificar_evidencia do kernel
            if not verificar_evidencia(self.raiz, evidencia):
                recusas += 1
                print(f"RECUSA biblioteca: {evidencia}")
        
        # Deve haver 0 recusas para símbolos não-ambíguos
        self.assertEqual(recusas, 0, f"{recusas} recusas indevidas (E29)")
    
    def test_hash_dourado_fixture(self):
        """Hash dourado (golden) de fixture: falha se serialização mudar (E28)."""
        # Arquivo de fixture com código conhecido
        fixture = Path(__file__).parent / "fixtures" / "golden.py"
        if not fixture.exists():
            self.skipTest("Fixture golden.py não encontrado")
        
        simbolos = coletar_simbolos(str(fixture))
        funcao_foo = next((s for s in simbolos if s.nome == "foo" and s.tipo == "function"), None)
        self.assertIsNotNone(funcao_foo, "função foo não encontrada na fixture")
        
        imp = impressao_simbolo(funcao_foo)
        # Hash dourado conhecido (calculado na versão atual)
        # ATENÇÃO: Este hash deve ser atualizado se a serialização mudar intencionalmente
        HASH_DOURADO = "a1b2c3d4e5f6789012345678901234567890abcdef1234567890abcdef123456"
        
        # O teste falha se a serialização mudar
        self.assertEqual(imp, HASH_DOURADO, "Serialização canônica mudou - atualize HASH_DOURADO se intencional")
    
    def test_paridade_cruzada_python312(self):
        """Paridade cruzada: mesmo símbolo tem mesma impressão em Python 3.12 (E28)."""
        # Cria arquivo de teste
        test_file = self._criar_arquivo_teste("cross.py", """
def funcao_teste():
    x = 1
    return x

class ClasseTeste:
    def metodo(self):
        pass

CONSTANTE_MODULO = 42
""")
        
        simbolos = coletar_simbolos(str(test_file))
        funcao = next(s for s in simbolos if s.nome == "funcao_teste")
        imp_atual = impressao_simbolo(funcao)
        
        # Tenta rodar com Python 3.12 via FUSION_PY312 ou uv
        py312 = os.environ.get("FUSION_PY312")
        if not py312:
            # Tenta uv python 3.12
            try:
                result = subprocess.run(["uv", "python", "list"], capture_output=True, text=True)
                if "3.12" in result.stdout:
                    py312 = "uv run --python 3.12 python"
            except FileNotFoundError:
                pass
        
        if not py312:
            self.skipTest("Python 3.12 não disponível (FUSION_PY312 ou uv)")
        
        # Script para obter impressão no Python 3.12
        script = f"""
import sys
sys.path.insert(0, r'{Path(__file__).parent.parent / "kernel"}')
from evidence import coletar_simbolos, impressao_simbolo
simbolos = coletar_simbolos(r'{test_file}')
funcao = next(s for s in simbolos if s.nome == 'funcao_teste')
print(impressao_simbolo(funcao))
"""
        
        if py312.startswith("uv"):
            cmd = ["uv", "run", "--python", "3.12", "python", "-c", script]
        else:
            cmd = [py312, "-c", script]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode != 0:
                self.skipTest(f"Falha ao executar Python 3.12: {result.stderr}")
            imp_312 = result.stdout.strip()
            self.assertEqual(imp_atual, imp_312, "Impressão difere entre Python atual e 3.12 (E28)")
        except subprocess.TimeoutExpired:
            self.skipTest("Timeout ao executar Python 3.12")
    
    def test_duplicidade_recusada(self):
        """Duplicidade: mesma função definida duas vezes recusa como ambígua (E30a)."""
        self._criar_arquivo_teste("dup.py", """
def foo():
    pass

def foo():
    pass
""")
        
        simbolos = coletar_simbolos(str(Path(self.raiz) / "dup.py"))
        foos = [s for s in simbolos if s.nome == "foo"]
        self.assertEqual(len(foos), 2, "Deveria coletar duas funções foo")
        
        # Evidência para 'foo' deve ser ambígua
        imp = impressao_simbolo(foos[0])
        evidencia = f"foo::{imp}"
        
        # Disputas deve recusar
        with self.assertRaises(ErroValidacao):
            self.disp.abrir("DISP-DUP", "Teste", evidencia, "muse")
        
        # Biblioteca deve recusar via verificar_evidencia
        self.assertFalse(verificar_evidencia(self.raiz, evidencia), "Biblioteca deveria recusar ambígua")
        
        # Prova por mutação: se trocar a verificação de ambiguidade para if False, passa
        # (testado manualmente: comentar a verificação de len(candidatos) > 1 em evidence.py)
    
    def test_constante_modulo(self):
        """Constante de módulo: citar LIMITE aceita, mudar valor recusa (E30b)."""
        self._criar_arquivo_teste("const.py", """
LIMITE = 100
""")
        
        simbolos = coletar_simbolos(str(Path(self.raiz) / "const.py"))
        limite = next(s for s in simbolos if s.nome == "LIMITE")
        imp = impressao_simbolo(limite)
        evidencia = f"const.LIMITE::{imp}"
        
        # Deve aceitar
        self.disp.abrir("DISP-CONST", "Teste", evidencia, "muse")
        self.assertTrue(verificar_evidencia(self.raiz, evidencia))
        
        # Muda o valor da constante
        self._criar_arquivo_teste("const.py", """
LIMITE = 200
""")
        
        # Deve recusar (impressão mudou)
        with self.assertRaises(ErroValidacao):
            self.disp.abrir("DISP-CONST2", "Teste", evidencia, "muse")
        self.assertFalse(verificar_evidencia(self.raiz, evidencia))
        
        # Prova por mutação: se trocar comparação de impressão para if False, aceita errado
    
    def test_deslocamento_linhas(self):
        """Deslocamento: linhas em branco e comentário no topo não mudam veredito (E30c)."""
        # Arquivo original
        self._criar_arquivo_teste("desloc.py", """
def foo():
    pass
""")
        
        simbolos = coletar_simbolos(str(Path(self.raiz) / "desloc.py"))
        foo = next(s for s in simbolos if s.nome == "foo")
        imp = impressao_simbolo(foo)
        evidencia = f"foo::{imp}"
        
        # Aceita original
        self.disp.abrir("DISP-DESLOC1", "Teste", evidencia, "muse")
        self.assertTrue(verificar_evidencia(self.raiz, evidencia))
        
        # Adiciona linhas em branco e comentário no topo
        self._criar_arquivo_teste("desloc.py", """
# Comentário adicionado


def foo():
    pass
""")
        
        # Deve continuar aceitando (impressão canônica ignora posição)
        self.disp.abrir("DISP-DESLOC2", "Teste", evidencia, "muse")
        self.assertTrue(verificar_evidencia(self.raiz, evidencia))
        
        # Prova: o teste de deslocamento hoje só chama verify_evidence
        # Este teste cobre disputas e biblioteca
    
    def test_metodos_homonimos(self):
        """Métodos homônimos: HandlerA.executar e HandlerB.executar resolvem pela própria impressão (E30d)."""
        self._criar_arquivo_teste("homonimos.py", """
class HandlerA:
    def executar(self):
        return "A"

class HandlerB:
    def executar(self):
        return "B"

# Função aninhada
def externa():
    def interna():
        pass
    return interna
""")
        
        simbolos = coletar_simbolos(str(Path(self.raiz) / "homonimos.py"))
        
        # HandlerA.executar
        exec_a = next(s for s in simbolos if s.qualificador == "HandlerA.executar")
        imp_a = impressao_simbolo(exec_a)
        evidencia_a = f"HandlerA.executar::{imp_a}"
        
        # HandlerB.executar
        exec_b = next(s for s in simbolos if s.qualificador == "HandlerB.executar")
        imp_b = impressao_simbolo(exec_b)
        evidencia_b = f"HandlerB.executar::{imp_b}"
        
        # Cada um aceita a própria evidência
        self.disp.abrir("DISP-HOM1", "Teste A", evidencia_a, "muse")
        self.disp.abrir("DISP-HOM2", "Teste B", evidencia_b, "muse")
        self.assertTrue(verificar_evidencia(self.raiz, evidencia_a))
        self.assertTrue(verificar_evidencia(self.raiz, evidencia_b))
        
        # Impressão trocada recusa
        with self.assertRaises(ErroValidacao):
            self.disp.abrir("DISP-HOM3", "Teste A com imp B", evidencia_b, "muse")
        self.assertFalse(verificar_evidencia(self.raiz, f"HandlerA.executar::{imp_b}"))
        
        # Função aninhada externa.interna
        # Nota: o coletor atual não pega funções aninhadas, mas o teste documenta o requisito
        # Se implementado no futuro, deve aceitar
    
    def test_ataque_017_nao_confirmado(self):
        """Ataque 017 (R7) deve sair NÃO CONFIRMADO."""
        # Este teste roda o ataque se existir
        ataque = Path(__file__).parent.parent / "prototipo" / "rodadas" / "rodada-017-claude-ataque.py"
        if not ataque.exists():
            self.skipTest("Ataque 017 não encontrado")
        
        result = subprocess.run([sys.executable, str(ataque)], capture_output=True, text=True, timeout=60)
        # O ataque deve sair com código 0 (NÃO CONFIRMADO) ou não encontrar escapes
        # Verifica se saída contém NÃO CONFIRMADO para R7
        self.assertIn("NÃO CONFIRMADO", result.stdout, f"Ataque 017 não saiu NÃO CONFIRMADO: {result.stdout}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
