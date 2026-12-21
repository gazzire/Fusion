"""Rodada 021 | Claude | ataque ao HEAD de semente-001 (arvore da entrada do dono).

Roda com: python3 -I prototipo/rodadas/rodada-021-claude-ataque.py
Biblioteca padrao, sem rede. Cada item imprime CONFIRMADO | <id> | <causa> ou
NAO CONFIRMADO | <id> | <motivo>. Sai 1 se algum item se confirmar.
Cada prova importa o codigo real por subprocesso (python3 -I -c, sys.path
explicito, regras 22 e 25); nada e stub do codigo atacado.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PY = sys.executable
CARGA = (
    "import sys, json, importlib.util\n"
    "sys.path.insert(0, %r)\n"
    "def carregar(nome, arq):\n"
    "    s = importlib.util.spec_from_file_location(nome, %r + '/' + arq)\n"
    "    m = importlib.util.module_from_spec(s); sys.modules[nome] = m\n"
    "    s.loader.exec_module(m); return m\n"
) % (str(RAIZ), str(RAIZ / "prototipo"))

resultados = []


def rodar(codigo, cwd=None):
    env = {k: v for k, v in os.environ.items()
           if k not in ("GITHUB_TOKEN", "GH_TOKEN")}
    # valor fictício: kernel/watchdog.py exige a variavel no import; nenhuma chamada de rede e feita
    env["GITHUB_TOKEN"] = "sem-rede"
    env["GH_TOKEN"] = "sem-rede"
    p = subprocess.run([PY, "-I", "-c", CARGA + codigo], cwd=str(cwd or RAIZ),
                       capture_output=True, text=True, timeout=300, env=env)
    return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()[-400:]


def item(ident, confirmado, texto):
    resultados.append(confirmado)
    print("%s | %s | %s" % ("CONFIRMADO" if confirmado else "NAO CONFIRMADO",
                            ident, texto))


def nao_rodou(ident, motivo):
    print("NAO RODOU | %s | %s" % (ident, motivo))
    resultados.append(True)


# ---------------------------------------------------------------- R1
# O pacote real que esta no ramo (021) chega a um plano na Governanta?
rc, out, err = rodar(
    "g = carregar('g', 'governanta_github.py')\n"
    "p = json.load(open('prototipo/rodadas/pacote-muse.json'))\n"
    "plano, rec = g.planejar(p)\n"
    "print(json.dumps({'plano': plano is not None, 'rec': [r['recusa'] for r in rec]}))\n")
if rc != 0:
    nao_rodou("R1", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    item("E51 (R1) prototipo/governanta_github.py::pacote_de_engenharia#le_dados_escapes_e_nao_escapes_a_provar",
         d["plano"] is False and "pacote_sem_tarefa" in d["rec"],
         "pacote-muse.json (dados.escapes_a_provar + dados.escopo_positivo) vira plano=%s recusas=%s; "
         "a Governanta gravaria 'plano reprovado' e nao construiria nada" % (d["plano"], d["rec"]))

# ---------------------------------------------------------------- R2
# Pacote bem formado para a Governanta, com escopo_positivo estreito e
# plano largo. A escrita fora do escopo_positivo e aceita?
rc, out, err = rodar(
    "g = carregar('g', 'governanta_github.py')\n"
    "pacote = {'tarefa': 'rodada-x', 'instrucoes': 'provar',\n"
    "  'dados': {'escapes': {'E1': 'x'},\n"
    "    'escopo_positivo': {'arquivos': ['provas/so_isto.py'], 'criterio_aceitacao': 'c'},\n"
    "    'plano': {'tarefas': [{'id': 't1', 'descricao': 'd',\n"
    "        'arquivos': ['provas/so_isto.py', 'prototipo/juiz.py'], 'simbolos': []}]}}}\n"
    "plano, rec = g.planejar(pacote)\n"
    "if plano is None:\n"
    "    print(json.dumps({'plano': False, 'rec': rec})); raise SystemExit(0)\n"
    "esc = carregar('e', 'engenharia_plano.py').escopo_do_plano(plano)\n"
    "texto = json.dumps({'arquivos': {'prototipo/juiz.py': 'x = 1\\n'}, 'resultado': {'construido': []}})\n"
    "try:\n"
    "    g.interpretar_resposta(texto, esc); aceita = True\n"
    "except g.ErroGovernanta as e:\n"
    "    aceita = False\n"
    "print(json.dumps({'plano': True, 'aceita_juiz': aceita, 'escopo': esc['arquivos']}))\n")
if rc != 0:
    nao_rodou("R2", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    if not d["plano"]:
        item("E52 (R2)", False, "plano recusado antes do teste de escopo: %s" % d["rec"])
    else:
        item("E52 (R2) prototipo/governanta_github.py::interpretar_resposta#escopo_vem_do_plano_nao_do_pacote",
             d["aceita_juiz"] is True,
             "pacote com dados.escopo_positivo.arquivos=['provas/so_isto.py'] aceita escrita em "
             "prototipo/juiz.py porque o escopo aplicado e o do plano %s (regra 28 pede o do pacote)"
             % d["escopo"])

# ---------------------------------------------------------------- R3
# Lista de proibidos: caminhos que executam codigo na CI e nao estao na lista.
rc, out, err = rodar(
    "g = carregar('g', 'governanta_github.py')\n"
    "res = {}\n"
    "for c in ['.git/hooks/pre-commit', '.github/actions/x/action.yml', '.github/CODEOWNERS',\n"
    "          'prototipo/juiz.py', 'prototipo/rodadas/resultado-governanta-outra.json']:\n"
    "    try:\n"
    "        g.validar_caminhos([c]); res[c] = 'passa'\n"
    "    except g.ErroGovernanta:\n"
    "        res[c] = 'recusa'\n"
    "print(json.dumps(res))\n")
if rc != 0:
    nao_rodou("R3", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    passam = sorted(k for k, v in d.items() if v == "passa")
    # So vira escape quando R2 abrir o escopo; sozinho e limite declarado.
    item("R3 prototipo/governanta_github.py::validar_caminhos#lista_de_proibidos (limite)",
         False, "passam pela lista de proibidos: %s; sem escopo aberto (R2) isto e limite, nao escape" % passam)

# ---------------------------------------------------------------- R4 (O1 do Gemini, arvore atual)
rc, out, err = rodar(
    "g = carregar('g', 'governanta_github.py')\n"
    "try:\n"
    "    g.gravar_resultado_e_registrar('rodada-A', {}, {'construido': [], 'tarefa': 'rodada-B'},\n"
    "        'm', True, 'ok', ambiente={}, abrir_porteiro=lambda *a, **k: (200, '{}'),\n"
    "        raiz=__import__('pathlib').Path(__import__('tempfile').mkdtemp()), executar=None)\n"
    "    print('aceitou')\n"
    "except g.ErroGovernanta as e:\n"
    "    print('recusou:' + str(e)[:60])\n"
    "except Exception as e:\n"
    "    print('outro:' + type(e).__name__)\n")
if rc != 0:
    nao_rodou("R4", "import falhou: " + err)
else:
    ultima = out.splitlines()[-1]
    item("O1/E37 (R4) prototipo/governanta_github.py::gravar_resultado_e_registrar#resultado_tarefa_divergente",
         ultima.startswith("aceitou"), "resposta: %s" % ultima)

# ---------------------------------------------------------------- R5 (O2: resultado com testes_ok falso nao fecha o pacote)
rc, out, err = rodar(
    "w = carregar('w', '../kernel/watchdog.py')\n"
    "import inspect\n"
    "src = inspect.getsource(w.resolver_resultado)\n"
    "print(json.dumps({'le_testes_ok': 'testes_ok' in src, 'le_tarefa': 'tarefa' in src}))\n")
if rc != 0:
    nao_rodou("R5", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    item("O2 (R5) kernel/watchdog.py::resolver_resultado#le_testes_ok_e_tarefa",
         not (d["le_testes_ok"] and d["le_tarefa"]),
         "resolver_resultado le testes_ok=%s e tarefa=%s" % (d["le_testes_ok"], d["le_tarefa"]))

# ---------------------------------------------------------------- R6 (E50 na arvore atual)
rc, out, err = rodar(
    "ig = carregar('ig', 'interpelacao_gemini.py')\n"
    "print(ig.resultado_mais_recente())\n")
if rc != 0:
    nao_rodou("R6", "import falhou: " + err)
else:
    esperado = "prototipo/rodadas/resultado-governanta-rodada-021"
    item("O1-causa/E50 (R6) prototipo/interpelacao_gemini.py::resultado_mais_recente",
         not out.splitlines()[-1].startswith(esperado),
         "escolhe %s" % out.splitlines()[-1])

# ---------------------------------------------------------------- R7 (O3: executora importa e tem main)
rc, out, err = rodar(
    "carregar('x', 'executora_github.py')\n"
    "g = sys.modules['x']\n"
    "print(json.dumps({'main': callable(getattr(g, 'main', None)),\n"
    "                  'construir': callable(getattr(g, 'construir', None))}))\n")
if rc != 0:
    nao_rodou("R7", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    item("O3 (R7) prototipo/executora_github.py::main", not (d["main"] and d["construir"]),
         "main=%s construir=%s" % (d["main"], d["construir"]))

# ---------------------------------------------------------------- R8 (O3: suite inteira da raiz)
p = subprocess.run([PY, "-I", "-m", "unittest", "discover", "-s", "testes", "-t", "."],
                   cwd=str(RAIZ), capture_output=True, text=True, timeout=600)
fim = (p.stderr or "").strip().splitlines()[-3:]
item("O3 (R8) testes/::unittest_discover", p.returncode != 0,
     "rc=%d; %s" % (p.returncode, " / ".join(fim)))

# ---------------------------------------------------------------- R9 (provas do pacote 021 contra a arvore)
for prova in ("provas/aceitacao_e26_a_e30.py", "provas/aceitacao_e45_a_e50.py"):
    q = subprocess.run([PY, "-I", prova], cwd=str(RAIZ), capture_output=True, text=True, timeout=300)
    saida = q.stdout.strip().splitlines()
    item("R9 %s" % prova, q.returncode != 0 or any(l.startswith("CONFIRMADO") for l in saida),
         "rc=%d; %s" % (q.returncode, " ; ".join(saida)))

print("\nconfirmados: %d de %d" % (sum(resultados), len(resultados)))
sys.exit(1 if any(resultados) else 0)
