import sys
import importlib.util

# Carregar o modulo governanta_github a partir do caminho relativo ao repositorio
try:
    s = importlib.util.spec_from_file_location('g', 'prototipo/governanta_github.py')
    g = importlib.util.module_from_spec(s)
    sys.modules['g'] = s.loader.exec_module(g)
except Exception:
    print("NAO RODOU | E56")
    print("NAO RODOU | E57")
    sys.exit(1)

# Pacote para E56: planejar deve lancar excecao com caminho do plano contendo ./
P56 = {
    'tarefa': 'rodada-x',
    'instrucoes': 'provar',
    'dados': {
        'escapes': {'E1': 'x'},
        'escopo_positivo': {
            'arquivos': ['provas/so_isto.py'],
            'criterio_aceitacao': 'c'
        },
        'plano': {
            'tarefas': [{
                'id': 't1',
                'descricao': 'd',
                'arquivos': ['./provas/so_isto.py'],
                'simbolos': []
            }]
        }
    }
}

# Pacote para E57: campo_inventado na tarefa (dentro de dados.plano.tarefas)
P57 = {
    'tarefa': 'rodada-x',
    'instrucoes': 'provar',
    'dados': {
        'escapes': {'E1': 'x'},
        'escopo_positivo': {
            'arquivos': ['provas/so_isto.py'],
            'criterio_aceitacao': 'c'
        },
        'plano': {
            'tarefas': [{
                'id': 't1',
                'descricao': 'd',
                'arquivos': ['provas/so_isto.py'],
                'simbolos': [],
                'campo_inventado': 1  # Campo desconhecido que deve ser aceito em silencio
            }]
        }
    }
}

# Prova E56: verificar se planejar lança excecao crua
try:
    g.planejar(P56)
    print("NAO CONFIRMADO | E56")
except BaseException as e:
    causa = type(e).__name__
    print(f"CONFIRMADO | E56 | {causa}")

# Prova E57: verificar se pacote_de_engenharia aceita campo desconhecido em dados.plano.tarefas
try:
    plano, rec = g.planejar(P57)
    if plano is not None and rec == []:
        print("CONFIRMADO | E57")
    else:
        print("NAO CONFIRMADO | E57")
except BaseException as e:
    print("NAO CONFIRMADO | E57")

# Sair com 1 pois ambos os escapes devem ser confirmados (falhas existem no codigo)
sys.exit(1)
