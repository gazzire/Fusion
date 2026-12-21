"""Rodada 018 | ataque do Claude ao HEAD de semente-001 (reapreciacao com construcao mudada).

Rode: python3 -I prototipo/rodadas/rodada-018-claude-ataque.py
Saida 0 = nada confirmado; saida 1 = ha falha confirmada.
Reproducao que nao se confirma nao conta como falha.
Evidencia no formato arquivo::simbolo#impressao (arquivo:linha na migracao).
"""
import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = "0e38263"       # ultima arvore atacada e julgada (rodada 017, 184 testes OK)
TENTATIVA = "bb61916"  # primeira construcao 017 da Muse, nunca atacada, nunca revertida
confirmados = []


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True)


def mostra(rotulo, confirmado, evid, detalhe):
    estado = "CONFIRMADO" if confirmado else "NAO CONFIRMADO"
    print(f"{estado} | {rotulo} ({evid}) | {detalhe}")
    if confirmado:
        confirmados.append(rotulo)


def roda(cmd, cwd, env_extra=None, timeout=300):
    env = dict(os.environ)
    env.update(env_extra or {})
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env, timeout=timeout)


def resumo_unittest(saida):
    ult = [l for l in saida.splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
    return " / ".join(ult[-2:]) if ult else saida.strip().splitlines()[-1][:100]


def exporta(rev, destino):
    ar = subprocess.run(["git", "-C", REPO, "archive", rev], capture_output=True)
    subprocess.run(["tar", "-x", "-C", destino], input=ar.stdout, check=True)
    sent = os.path.join(REPO, "sentinela")
    if os.path.isdir(sent) and not os.path.exists(os.path.join(destino, "sentinela")):
        os.symlink(sent, os.path.join(destino, "sentinela"))


def conta_testes(src):
    arv = ast.parse(src)
    return {n.name for n in ast.walk(arv) if isinstance(n, ast.FunctionDef) and n.name.startswith("test")}


def defs_topo(src):
    return {n.name for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)}


tmp = tempfile.mkdtemp(prefix="r018-")
base_dir = os.path.join(tmp, "base")
os.makedirs(base_dir)
exporta(BASE, base_dir)

# R1: a suite do HEAD contra a da base (regra 22: unittest discover, nunca nome de modulo sob -I)
r_head = roda([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes", "-t", "."], REPO)
r_base = roda([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes"], base_dir)
h, b = resumo_unittest(r_head.stderr), resumo_unittest(r_base.stderr)
mostra("R1 suite do HEAD vermelha contra a base verde", r_head.returncode != 0 and r_base.returncode == 0,
       "testes/test_biblioteca.py::TestBibliotecaEvidencias#evidencia_fora_raiz",
       f"HEAD: {h}; base {BASE}: {b}")

# R2: o HEAD e a tentativa nunca atacada (bb61916), nao a base
iguais = [f for f in ("prototipo/biblioteca.py", "prototipo/disputas.py", "prototipo/motor.py", "prototipo/juiz.py",
                      "kernel/evidence.py", "testes/test_biblioteca.py", "testes/test_revisao_final_009.py")
          if git("rev-parse", f"HEAD:{f}").stdout == git("rev-parse", f"{TENTATIVA}:{f}").stdout]
dif_base = [f for f in iguais if git("rev-parse", f"HEAD:{f}").stdout != git("rev-parse", f"{BASE}:{f}").stdout]
mostra("R2 a reversao deixou a tentativa bb61916 na arvore", len(iguais) >= 5 and len(dif_base) >= 5,
       "prototipo/rodadas/pacote-muse.json::dados#escopo_positivo",
       f"{len(iguais)} de 7 arquivos identicos a {TENTATIVA}; {len(dif_base)} diferem da base {BASE}: {iguais}")

# R3: testes existentes removidos pelo nome (o pacote proibe alterar/enfraquecer)
perdas = {}
for f in ("test_forma_consenso_008", "test_revisao_final_009", "test_biblioteca", "test_disputas", "test_migracao_evidencia"):
    ant = conta_testes(git("show", f"{BASE}:testes/{f}.py").stdout)
    atu = conta_testes(open(os.path.join(REPO, "testes", f + ".py")).read())
    if len(atu) < len(ant):
        perdas[f] = (len(ant), len(atu), len(ant - atu))
mostra("R3 testes existentes removidos (contagem cai)", bool(perdas),
       "testes/test_revisao_final_009.py::TestRevisaoFinal#de_pe",
       f"(base, HEAD, nomes ausentes no HEAD) so onde a contagem cai: {perdas}")

# R4: motor.py perdeu todas as funcoes; a suite e o chamador dependem delas
d_base = defs_topo(git("show", f"{BASE}:prototipo/motor.py").stdout)
d_head = defs_topo(open(os.path.join(REPO, "prototipo", "motor.py")).read())
chama = "carregar_semente" in open(os.path.join(REPO, "testes", "test_adaptadores.py")).read()
mostra("R4 motor.py sem as funcoes que o resto chama", bool(d_base - d_head) and chama,
       "prototipo/motor.py::carregar_semente#ausente",
       f"base {sorted(d_base)}; HEAD {sorted(d_head)}; testes/test_adaptadores.py chama carregar_semente={chama}")

# R5: importar o modulo como os ataques importam, sob -I
cod = "import sys; sys.path.insert(0, %r); import biblioteca, disputas"
rh = roda([sys.executable, "-I", "-c", cod % os.path.join(REPO, "prototipo")], REPO)
rb = roda([sys.executable, "-I", "-c", cod % os.path.join(base_dir, "prototipo")], base_dir)
mostra("R5 modulos nao importaveis sob python -I", rh.returncode != 0 and rb.returncode == 0,
       "prototipo/biblioteca.py::#from prototipo.erros import ErroBiblioteca",
       f"HEAD rc={rh.returncode} {rh.stderr.strip().splitlines()[-1][:80] if rh.stderr else ''}; base rc={rb.returncode}")

# R6: a trava de arquivo (regras 21 e 22) sumiu
fl_h = sum(open(os.path.join(REPO, "prototipo", m)).read().count("flock") for m in ("biblioteca.py", "disputas.py"))
fl_b = sum(git("show", f"{BASE}:prototipo/{m}").stdout.count("flock") for m in ("biblioteca.py", "disputas.py"))
mostra("R6 trava flock removida da biblioteca e das disputas", fl_b > 0 and fl_h == 0,
       "prototipo/biblioteca.py::Biblioteca._persistir#sem_flock",
       f"ocorrencias de flock: base {fl_b}, HEAD {fl_h}")

# R7: ataques antigos que saem 0 na base e saem diferente de 0 no HEAD (so os rapidos aqui)
regr, rcs = [], {}
for n in ("002", "003", "006", "008", "009"):
    nome = f"rodada-{n}-claude-ataque.py"
    ph = roda([sys.executable, "-I", os.path.join(REPO, "prototipo/rodadas", nome)], REPO)
    pb = roda([sys.executable, "-I", os.path.join(base_dir, "prototipo/rodadas", nome)], base_dir)
    rcs[n] = (ph.returncode, pb.returncode)
    if ph.returncode != 0 and pb.returncode == 0:
        regr.append(n)
mostra("R7 ataques que passavam na base e quebram no HEAD", len(regr) >= 1,
       "prototipo/rodadas/rodada-008-claude-ataque.py::#importa_erros",
       f"rc (HEAD, base) por ataque: {rcs}; regrediram: {regr} (rapidos; a matriz completa 002 a 017 esta em rodada-018-claude.md)")

# R8: portao de tarefa (O1 do Gemini): conteudo com tarefa de outra rodada fecha a pendencia?
prog = r'''
import json, sys
sys.path.insert(0, %r)
from kernel import watchdog as w
pacote = {"tarefa": "rodada-018-x"}
def gh_falso(metodo, caminho, corpo=None):
    if caminho.startswith("/contents/prototipo/rodadas/resultado-muse-rodada-018-x.json"):
        return {"content": __import__("base64").b64encode(json.dumps({"tarefa": "semente-qualquer"}).encode()).decode()}
    return {"_error": "HTTP 404"}
w.gh = gh_falso
w.ler_json_ramo = lambda b, c: pacote
w.ler_estado_ciclo = lambda b, c: "aguardando_correcao_muse"
print(json.dumps({"pendente_com_nome_certo_e_conteudo_errado": w.pacote_pendente("semente-001"),
                  "pendente_sem_arquivo": (setattr(w, "gh", lambda *a, **k: {"_error": "HTTP 404"}), w.pacote_pendente("semente-001"))[1]}))
''' % REPO
rw = roda([sys.executable, "-I", "-c", prog], REPO, {"GITHUB_REPOSITORY": "x/y", "GITHUB_TOKEN": "t"})
try:
    j = json.loads(rw.stdout.strip().splitlines()[-1])
    fecha = j["pendente_com_nome_certo_e_conteudo_errado"] is None and j["pendente_sem_arquivo"] == "rodada-018-x"
    det = str(j)
except Exception:
    fecha, det = False, f"nao rodou: rc={rw.returncode} {rw.stderr.strip()[-120:]}"
mostra("R8 resultado com nome certo e tarefa errada no conteudo fecha a pendencia", fecha,
       "kernel/watchdog.py::pacote_pendente#resultado-muse-{tarefa}.json", det)

# R8b: a executora grava o resultado sem conferir que o campo tarefa do conteudo e o do pacote
prog2 = r'''
import sys, json, pathlib, tempfile, types
sys.path.insert(0, %r)
from prototipo import executora_github as X
t = pathlib.Path(tempfile.mkdtemp()); (t / "prototipo/rodadas").mkdir(parents=True)
try:
    X.gravar_resultado_e_registrar("rodada-018-x", [], {"tarefa": "semente-qualquer", "construido": []}, "m", True, "ok",
                                   raiz=t, executar=lambda *a, **k: types.SimpleNamespace(stdout="abc", returncode=0),
                                   abrir_porteiro=lambda *a, **k: None)
except Exception:
    pass
p = t / "prototipo/rodadas/resultado-muse-rodada-018-x.json"
print(json.dumps({"gravou": p.exists(), "tarefa_no_conteudo": json.loads(p.read_text()).get("tarefa") if p.exists() else None}))
''' % REPO
r2 = roda([sys.executable, "-I", "-c", prog2], REPO)
try:
    j2 = json.loads(r2.stdout.strip().splitlines()[-1])
    c2 = j2["gravou"] and j2["tarefa_no_conteudo"] == "semente-qualquer"
    d2 = str(j2)
except Exception:
    c2, d2 = False, f"nao rodou: {r2.stderr.strip()[-120:]}"
mostra("R8b executora grava resultado de outra tarefa sob o nome do pacote", c2,
       "prototipo/executora_github.py::gravar_resultado_e_registrar#resultado[tarefa]", d2)

# R9: o que o Gemini citou (O1 e O2 da 014): caminhos que existem
cit = ["prototipo/rodadas/resultado-muse-semente-fusion-bootstrap-001.json", "prototipo/estado.json"]
reais = ["prototipo/rodadas/resultado-muse-semente-bootstrap-001.json", "prototipo/rodadas/estado.json"]
print("INFORMATIVO | R9 caminhos citados pelo Gemini existem:",
      {c: os.path.exists(os.path.join(REPO, c)) for c in cit}, "| reais:", {c: os.path.exists(os.path.join(REPO, c)) for c in reais})

shutil.rmtree(tmp, ignore_errors=True)
print(f"\nResumo: {len(confirmados)} falha(s) confirmada(s)" + (": " + "; ".join(confirmados) if confirmados else ""))
sys.exit(1 if confirmados else 0)
