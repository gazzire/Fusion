"""
Modulo de escopo positivo do FUSION.
Define os arquivos e criterios de aceitacao para o escopo positivo.
"""

ESCOPO_POSITIVO_ARQUIVOS = [
    "kernel/evidence.py",
    "prototipo/biblioteca.py",
    "prototipo/disputas.py",
    "prototipo/escopo_positivo.py",
    "prototipo/executora_github.py",
    "prototipo/juiz.py",
    "prototipo/motor.py",
    "prototipo/registrar_escrita_ciclo.py",
    "testes/test_biblioteca.py",
    "testes/test_disputas.py",
    "testes/test_escopo_positivo.py",
    "testes/test_forma_consenso_008.py",
    "testes/test_migracao_evidencia.py",
    "testes/test_revisao_final_009.py",
]

CRITERIO_ACEITACAO = (
    "os testes existentes passam sem alteracao nos arquivos de teste atuais, "
    "os testes novos do escopo positivo passam, "
    "e cada escape E26 a E30 tem teste de aceitacao nomeado no plano que passa"
)

def validar_escopo(arquivo: str) -> bool:
    """Valida se arquivo esta no escopo positivo."""
    return arquivo in ESCOPO_POSITIVO_ARQUIVOS

def listar_escopo() -> list:
    """Lista todos os arquivos do escopo positivo."""
    return ESCOPO_POSITIVO_ARQUIVOS.copy()
