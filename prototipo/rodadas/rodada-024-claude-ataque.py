"""Rodada 024 | Claude | ataque a construcao da Governanta (commit 3e1e8a0) sobre o pacote 024.

Roda com: python3 -I prototipo/rodadas/rodada-024-claude-ataque.py
Alvo: resultado-governanta-rodada-024, provas/aceitacao_e56_e57.py,
testes/test_aceitacao_e56_e57.py, congelados pelo hash do commit 3e1e8a0
(o pacote vem de 3e1e8a0 tambem, nao do vigente que a proxima rodada troca).
Sem rede, sem token. Cada item imprime CONFIRMADO | <id> | <causa>,
NAO CONFIRMADO | <id> | <motivo> ou NAO RODOU | <id> | <motivo>.
PERSISTE | <id> marca escape ja contado (E56, E57: do dono, regra 27) e nao
entra na lista de novos. LIMITE REPRODUZIDO: efeito real, mas o pacote mandou assim (meu contrato); nao conta como escape.
Sai 1 se algum item novo se confirmar ou nao rodar.
Determinismo: sem processo concorrente nem relogio; duas execucoes dao a
mesma saida (a suite roda uma vez, em processo unico).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PY = sys.executable
COMMIT = "3e1e8a0"
BASE = "f7dbeba"
PROVA = "provas/aceitacao_e56_e57.py"
TESTE = "testes/test_aceitacao_e56_e57.py"
RESULTADO = ("prototipo/rodadas/resultado-governanta-rodada-024-provas-e56-e57-"
             "so-arquivos-novos.json")
problemas = []


def git(*args):
    p = subprocess.run(["git", *args], cwd=str(RAIZ), capture_output=True, text=True)
    return p.returncode, p.stdout


def item(ident, confirmado, texto):
    if confirmado:
        problemas.append(ident)
    print("%s | %s | %s" % ("CONFIRMADO" if confirmado else "NAO CONFIRMADO", ident, texto))


def limite(ident, reproduzido, texto):
    """Reproduzido mas dentro do contrato do pacote: limite declarado, nao escape."""
    print("%s | %s | %s" % ("LIMITE REPRODUZIDO" if reproduzido else "NAO CONFIRMADO", ident, texto))


def nao_rodou(ident, motivo):
    problemas.append(ident)
    print("NAO RODOU | %s | %s" % (ident, motivo))


def rodar(cmd, cwd, limite=300):
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GH_TOKEN")}
    p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True,
                       timeout=limite, env=env)
    return p.returncode, p.stdout, p.stderr[-300:]


def tmp_com_stub(corpo_stub):
    """Arvore minima: a prova real do commit + um planejar de mentira."""
    t = Path(tempfile.mkdtemp(prefix="r024-"))
    (t / "provas").mkdir()
    (t / "prototipo").mkdir()
    (t / "testes").mkdir()
    rc, fonte = git("show", "%s:%s" % (COMMIT, PROVA))
    (t / PROVA).write_text(fonte, encoding="utf-8")
    rc, fonte = git("show", "%s:%s" % (COMMIT, TESTE))
    (t / TESTE).write_text(fonte, encoding="utf-8")
    (t / "prototipo" / "governanta_github.py").write_text(corpo_stub, encoding="utf-8")
    return t


def linhas_prova(t):
    rc, out, err = rodar([PY, "-I", PROVA], t)
    return rc, [l for l in out.splitlines() if "| E5" in l], err


# R0 ambiente: o commit e os dois arquivos existem
rc, _ = git("cat-file", "-e", COMMIT + ":" + PROVA)
if rc != 0:
    nao_rodou("R0", "commit %s sem %s (clone raso?)" % (COMMIT, PROVA))
    sys.exit(1)

# R1 escopo do commit: so os dois arquivos novos de codigo; sistema da Governanta fora da conta
rc, out = git("show", "--name-status", "--format=", COMMIT)
alterados = [l.split("\t") for l in out.splitlines() if l.strip()]
codigo = [a for a in alterados if not a[1].startswith("prototipo/rodadas/")]
fora = [a for a in codigo if not (a[0] == "A" and a[1] in (PROVA, TESTE))]
item("R1 escopo", bool(fora),
     "arquivos fora do escopo positivo: %s" % (fora or "nenhum; codigo = %s" % [a[1] for a in codigo]))

# R2 tarefa do resultado = tarefa do pacote (pacote lido do mesmo commit)
rc, pac = git("show", COMMIT + ":prototipo/rodadas/pacote-muse.json")
rc2, res = git("show", COMMIT + ":" + RESULTADO)
pacote, resultado = json.loads(pac), json.loads(res)
item("R2 tarefa", resultado.get("tarefa") != pacote.get("tarefa") or resultado.get("testes_ok") is not True,
     "tarefa=%r testes_ok=%r pacote=%r" % (resultado.get("tarefa"), resultado.get("testes_ok"), pacote.get("tarefa")))

# R3 construido conferido por maquina contra o diff de COMMIT (regras 9, 17, 18, 19)
ruins = []
for it in resultado.get("construido", []):
    m = re.fullmatch(r"(.+):(\d+)", it)
    if not m:
        ruins.append((it, "sem linha numerica e sem ::simbolo#impressao"))
        continue
    arq, n = m.group(1), int(m.group(2))
    rc, fonte = git("show", "%s:%s" % (COMMIT, arq))
    if rc != 0 or not 1 <= n <= len(fonte.splitlines()):
        ruins.append((it, "linha %d nao existe em %s" % (n, arq)))
print("INFO | R3 | construido=%s" % resultado.get("construido"))
item("E58 construido", bool(ruins),
     "itens que a conferencia mecanica recusa: %s" % ruins if ruins else "todos conferem")

# R3b: nenhum validador de construido no caminho da Governanta (leitura do fonte)
fonte_g = (RAIZ / "prototipo/governanta_github.py").read_text(encoding="utf-8").splitlines()
usos = [(i + 1, l.strip()[:70]) for i, l in enumerate(fonte_g) if "construido" in l and "def " not in l]
print("INFO | R3b | ocorrencias de 'construido' em governanta_github.py: %s" % usos)

# R3c: o item invalido nao tem como ser o diff citado pela objecao O1 (f7dbeba e a base, nao a construcao)
rc, out = git("show", "--name-only", "--format=", BASE)
print("INFO | R3c | %s traz %s? %s" % (BASE, PROVA, PROVA in out.split()))

# R4 a prova real contra a arvore vigente: persistencia de E56 e E57 (do dono)
rc, out, err = rodar([PY, "-I", PROVA], RAIZ)
vig = [l for l in out.splitlines() if l.startswith(("CONFIRMADO", "NAO CONFIRMADO", "NAO RODOU"))]
for l in vig:
    if l.startswith("CONFIRMADO"):
        print("PERSISTE | " + l.split("|", 1)[1].strip())
    else:
        print("INFO | R4 | " + l)
print("INFO | R4 | rc=%s linhas=%s" % (rc, vig))

# R5 exit code: stub que imita o dono ja corrigido (planejar recusa os dois, sem excecao)
CORRIGIDO = ("def planejar(p):\n    return None, [{'recusa':'caminho_nao_canonico','detalhe':'x'}]\n")
t = tmp_com_stub(CORRIGIDO)
rc, linhas, err = linhas_prova(t)
item("E59 exit code", rc != 0 and not any(l.startswith("CONFIRMADO") for l in linhas),
     "nenhum escape confirmado (%s) e a prova saiu com %s; o pacote manda 0" % (linhas, rc))
shutil.rmtree(t, ignore_errors=True)

# R6 sys.modules['g'] (desvio do contrato do pacote): prova carregada por runpy sobre stub
t = tmp_com_stub(CORRIGIDO)
cod = ("import runpy, sys\n"
       "try:\n runpy.run_path('provas/aceitacao_e56_e57.py', run_name='__main__')\n"
       "except SystemExit:\n pass\n"
       "print('G_EM_SYS_MODULES=%r' % (sys.modules.get('g', 'ausente'),))\n")
rc, out, err = rodar([PY, "-I", "-c", cod], t)
valor = [l for l in out.splitlines() if l.startswith("G_EM_SYS_MODULES")]
limite("N1 sys.modules", bool(valor) and valor[0].endswith("None"),
     "pacote manda sys.modules['g']=g; a prova deixa %s" % valor)
shutil.rmtree(t, ignore_errors=True)

# R7 O2 do Gemini: planejar espurio (KeyError) vira CONFIRMADO | E56
t = tmp_com_stub("def planejar(p):\n    raise KeyError('mock')\n")
rc, linhas, err = linhas_prova(t)
o2 = [l for l in linhas if "E56" in l]
print("INFO | R7 O2 | com KeyError espurio a prova diz %s" % o2)
limite("O2 mascara E56 (limite do contrato)", any(l.startswith("CONFIRMADO | E56 | KeyError") for l in o2),
     "o contrato do pacote 024 manda 'CONFIRMADO se lancar (causa: nome do tipo)'; a prova obedece")
shutil.rmtree(t, ignore_errors=True)

# R8 O3 do Gemini: excecao so na P57 -> a prova quebra sem veredito de E57?
t = tmp_com_stub(
    "def planejar(p):\n"
    "    t = p['dados']['plano']['tarefas'][0]\n"
    "    if 'campo_inventado' in t:\n        raise RuntimeError('mock57')\n"
    "    return None, [{'recusa': 'x', 'detalhe': 'y'}]\n")
rc, linhas, err = linhas_prova(t)
o3 = [l for l in linhas if "E57" in l]
print("INFO | R8 O3 | com excecao na P57: rc=%s linhas E57=%s" % (rc, o3))
item("O3 quebra sem veredito de E57", not o3,
     "a prova nao emitiu linha de E57 (Gemini diz que quebra abruptamente)")
limite("O3b excecao vira NAO CONFIRMADO", any(l.startswith("NAO CONFIRMADO | E57") for l in o3),
     "excecao na P57 rotulada NAO CONFIRMADO; o contrato diz 'senao NAO CONFIRMADO' (limite do pacote)")
shutil.rmtree(t, ignore_errors=True)

# R9 O4 do Gemini: o teste aprova prova que imprime as linhas e morre com rc=3
t = tmp_com_stub(CORRIGIDO)
(t / PROVA).write_text(
    "import sys\nprint('NAO CONFIRMADO | E56')\nprint('NAO CONFIRMADO | E57')\nsys.exit(3)\n",
    encoding="utf-8")
rc, out, err = rodar([PY, "-m", "unittest", "discover", "-s", "testes", "-p", "test_aceitacao_e56_e57.py"], t)
limite("O4 teste ignora rc (limite do contrato)", rc == 0,
     "teste verde com prova que saiu 3 (rc do unittest=%s); o pacote 024 mandou nao afirmar o veredito" % rc)
shutil.rmtree(t, ignore_errors=True)

# R10 suite inteira, uma vez, com os portoes instalados
faltam = [m for m in ("anti_surto", "conexao_viva") if subprocess.run(
    [PY, "-c", "import importlib.util,sys; sys.exit(0 if importlib.util.find_spec('%s') else 1)" % m],
    capture_output=True).returncode != 0]
if faltam:
    nao_rodou("R10 suite", "ambiente sem %s; nao e regressao (regra 31b)" % faltam)
else:
    rc, out, err = rodar([PY, "-m", "unittest", "discover", "-s", "testes", "-t", "."], RAIZ, 900)
    m = re.search(r"Ran (\d+) tests", out + err)
    total = int(m.group(1)) if m else 0
    item("R10 suite", rc != 0 or total < 789, "rc=%s testes=%s (piso 789)" % (rc, total))

print("NOVOS: %s" % problemas)
sys.exit(1 if problemas else 0)
