"""Rodada 019 | ataque do Claude ao HEAD de semente-001 (construcao 5ef29b0 da executora).

Rode: python3 -I prototipo/rodadas/rodada-019-claude-ataque.py
Saida 0 = nada confirmado; saida 1 = ha falha confirmada.
Reproducao que nao se confirma nao conta como falha.
Evidencia no formato arquivo::simbolo#impressao (arquivo:linha na migracao).
Regra 22: a suite roda por `unittest discover`, nunca por nome de modulo sob -I.
O ataque tira GITHUB_TOKEN e GH_TOKEN do ambiente: nada daqui chama o GitHub.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = "0e38263"          # ultima arvore atacada e julgada (184 testes OK)
CONSTRUCAO = "5ef29b0"    # commit da executora que traz o resultado da rodada 019
RESULTADO = "prototipo/rodadas/resultado-muse-rodada-019-restaurar-base-e-corrigir-e26-a-e30.json"
DEZ = ["prototipo/biblioteca.py", "prototipo/disputas.py", "prototipo/motor.py", "prototipo/juiz.py",
       "kernel/evidence.py", "testes/test_biblioteca.py", "testes/test_disputas.py",
       "testes/test_forma_consenso_008.py", "testes/test_migracao_evidencia.py",
       "testes/test_revisao_final_009.py"]
confirmados = []
SEM_TOKEN = {"GITHUB_TOKEN": "", "GH_TOKEN": ""}


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, text=True)


def mostra(rotulo, confirmado, evid, detalhe):
    print(f"{'CONFIRMADO' if confirmado else 'NAO CONFIRMADO'} | {rotulo} ({evid}) | {detalhe}")
    if confirmado:
        confirmados.append(rotulo)


def roda(cmd, cwd, env_extra=None, timeout=300):
    env = dict(os.environ)
    env.update(SEM_TOKEN)
    env.update(env_extra or {})
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env, timeout=timeout)


def resumo_unittest(saida):
    ult = [l for l in saida.splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
    return " / ".join(ult[-2:]) if ult else (saida.strip().splitlines() or ["sem saida"])[-1][:100]


def exporta(rev, destino):
    ar = subprocess.run(["git", "-C", REPO, "archive", rev], capture_output=True)
    subprocess.run(["tar", "-x", "-C", destino], input=ar.stdout, check=True)
    sent = os.path.join(REPO, "sentinela")
    if os.path.isdir(sent) and not os.path.exists(os.path.join(destino, "sentinela")):
        os.symlink(sent, os.path.join(destino, "sentinela"))


def nomes(src, tipos):
    try:
        return {n.name for n in ast.walk(ast.parse(src)) if isinstance(n, tipos)}
    except SyntaxError:
        return {"<erro de sintaxe>"}


def lido(rel):
    with open(os.path.join(REPO, rel), encoding="utf-8") as f:
        return f.read()


tmp = tempfile.mkdtemp(prefix="r019-")
base_dir = os.path.join(tmp, "base")
os.makedirs(base_dir)
exporta(BASE, base_dir)

# R1: suite do HEAD contra a da base
rh = roda([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes", "-t", "."], REPO)
rb = roda([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes"], base_dir)
mostra("R1 suite do HEAD vermelha contra a base verde", rh.returncode != 0 and rb.returncode == 0,
       "prototipo/rodadas/resultado-muse-rodada-019-restaurar-base-e-corrigir-e26-a-e30.json::saida_testes#FAILED",
       f"HEAD: {resumo_unittest(rh.stderr)}; base {BASE}: {resumo_unittest(rb.stderr)}")

# R2: o passo 0 (restaurar os dez arquivos pelo hash) e a afirmacao do resultado
res = json.loads(lido(RESULTADO))
hashes_iguais = [f for f in DEZ if git("rev-parse", f"HEAD:{f}").stdout == git("rev-parse", f"{BASE}:{f}").stdout]
afirma = "E32-E35 declarados como restaurados" in json.dumps(res, ensure_ascii=False)
mostra("R2 passo 0 nao feito e resultado afirma restauracao", len(hashes_iguais) == 0 and afirma,
       "prototipo/rodadas/pacote-muse.json::dados#restauracao_da_base",
       f"{len(hashes_iguais)} de {len(DEZ)} arquivos com o hash de {BASE}; afirmacao falsa presente no campo testes={afirma}")

# R3: testes existentes sumidos pelo nome (regra 18: piso por arquivo, nome existente nao some)
perdas = {}
for f in [d for d in DEZ if d.startswith("testes/")]:
    ant = {n for n in nomes(git("show", f"{BASE}:{f}").stdout, ast.FunctionDef) if n.startswith("test")}
    atu = {n for n in nomes(lido(f), ast.FunctionDef) if n.startswith("test")}
    if ant - atu:
        perdas[os.path.basename(f)] = (len(ant), len(atu), len(ant - atu))
mostra("R3 testes existentes removidos ou renomeados", bool(perdas),
       "testes/test_biblioteca.py::TestBiblioteca#test_emprestar_sucesso",
       f"(base, HEAD, nomes da base ausentes no HEAD) por arquivo: {perdas}")

# R4: funcoes e classes perdidas nos arquivos de codigo
perdidos = {}
for f in ("prototipo/biblioteca.py", "prototipo/disputas.py", "prototipo/motor.py", "prototipo/juiz.py",
          "kernel/evidence.py", "prototipo/executora_github.py", "prototipo/erros.py"):
    ant = nomes(git("show", f"{BASE}:{f}").stdout, (ast.FunctionDef, ast.ClassDef))
    atu = nomes(lido(f), (ast.FunctionDef, ast.ClassDef))
    if ant - atu:
        perdidos[f] = (len(ant), len(atu), len(ant - atu))
mostra("R4 funcoes e classes da base sumiram", len(perdidos) >= 4,
       "prototipo/biblioteca.py::Biblioteca#emprestar",
       f"(base, HEAD, perdidos) por arquivo: {perdidos}")

# R5: trava de arquivo falsa e emprestimo que nao grava (regras 20 a 22)
def chamadas_flock(src):
    return sum(1 for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Call)
               and isinstance(n.func, ast.Attribute) and n.func.attr == "flock")
fl_b = sum(chamadas_flock(git("show", f"{BASE}:{m}").stdout) for m in ("prototipo/biblioteca.py", "prototipo/disputas.py"))
fl_h = sum(chamadas_flock(lido(m)) for m in ("prototipo/biblioteca.py", "prototipo/disputas.py"))
prog = r'''
import importlib.util, json, os, sys, tempfile, types
repo = sys.argv[1]
sys.modules["kernel"] = types.ModuleType("kernel")
espec = importlib.util.spec_from_file_location("kernel.evidence", os.path.join(repo, "kernel/evidence.py"))
mod = importlib.util.module_from_spec(espec); sys.modules["kernel.evidence"] = mod; espec.loader.exec_module(mod)
espec = importlib.util.spec_from_file_location("bib", os.path.join(repo, "prototipo/biblioteca.py"))
bib = importlib.util.module_from_spec(espec); espec.loader.exec_module(bib)
d = tempfile.mkdtemp(); caminho = os.path.join(d, "estante.json")
b = bib.Biblioteca(caminho)
r1 = b.emprestar("VID-1", "muse", 1); r2 = b.emprestar("VID-1", "outra", 2)
print(json.dumps({"r1": r1, "r2": r2, "gravou": os.path.exists(caminho)}))
'''
rp = roda([sys.executable, "-I", "-c", prog, REPO], REPO)
try:
    j = json.loads(rp.stdout.strip().splitlines()[-1])
    dupla = j["r1"] is True and j["r2"] is True and j["gravou"] is False
    det = str(j)
except Exception:
    dupla, det = False, f"nao rodou: {rp.stderr.strip()[-150:]}"
mostra("R5 flock sem chamada real e emprestar concede duas vezes a mesma ficha sem gravar",
       fl_b > 0 and fl_h == 0 and dupla,
       "prototipo/biblioteca.py::Biblioteca._validar_flock#LOCK_OPERATIONS",
       f"chamadas a flock: base {fl_b}, HEAD {fl_h}; emprestar duas vezes VID-1: {det}")

# R6: a executora sem main sai 0 sem fazer nada; o fluxo executa o arquivo
src_exec = lido("prototipo/executora_github.py")
tem_main = "main" in nomes(src_exec, ast.FunctionDef)
base_main = "main" in nomes(git("show", f"{BASE}:prototipo/executora_github.py").stdout, ast.FunctionDef)
rx = roda([sys.executable, "-I", "prototipo/executora_github.py"], REPO)
fluxo_roda = "python -I prototipo/executora_github.py" in lido(".github/workflows/executora.yml")
mostra("R6 executora sem main: o fluxo roda o arquivo, sai 0 e nao constroi", base_main and not tem_main
       and rx.returncode == 0 and rx.stdout.strip() == "" and fluxo_roda,
       ".github/workflows/executora.yml::Construir o pacote pela porta do Porteiro#python -I prototipo/executora_github.py",
       f"main na base={base_main}, no HEAD={tem_main}; saida rc={rx.returncode} stdout={rx.stdout.strip()!r}; fluxo chama o arquivo={fluxo_roda}")

# R7: import kernel quebrado (kernel/__init__.py importa o que evidence.py nao tem mais)
cod = "import sys; sys.path.insert(0, %r); import kernel.evidence; import prototipo.juiz"
r7h = roda([sys.executable, "-I", "-c", cod % REPO], REPO)
r7b = roda([sys.executable, "-I", "-c", cod % base_dir], base_dir)
ult = r7h.stderr.strip().splitlines()[-1][:110] if r7h.stderr.strip() else ""
mostra("R7 import kernel quebra: juiz e modulos que importam o kernel nao carregam", r7h.returncode != 0 and r7b.returncode == 0,
       "kernel/__init__.py::#from .evidence import collect_symbols",
       f"HEAD rc={r7h.returncode} {ult}; base rc={r7b.returncode}")

# R8: evidencia: aceita fora da arvore e a impressao depende da linha
prog8 = r'''
import importlib.util, json, os, sys, types
repo = sys.argv[1]
sys.modules["kernel"] = types.ModuleType("kernel")
espec = importlib.util.spec_from_file_location("kernel.evidence", os.path.join(repo, "kernel/evidence.py"))
m = importlib.util.module_from_spec(espec); espec.loader.exec_module(m)
import ast
a = "def f():\n    return 1\n"; b = "\n\n# comentario\n" + a
ha = m._canonical_ast_sha256(ast.parse(a).body[0]); hb = m._canonical_ast_sha256(ast.parse(b).body[0])
print(json.dumps({"fora_da_arvore": m.verify_evidence("/etc/hostname:1"), "desloc_igual": ha == hb}))
'''
r8 = roda([sys.executable, "-I", "-c", prog8, REPO], REPO)
try:
    j8 = json.loads(r8.stdout.strip().splitlines()[-1])
    c8 = j8["fora_da_arvore"] is True
    c8b = j8["desloc_igual"] is False
    d8 = str(j8)
except Exception:
    c8 = c8b = False
    d8 = f"nao rodou: {r8.stderr.strip()[-150:]}"
mostra("R8a verify_evidence aceita arquivo fora da arvore (E27 aberto de novo, teste do HEAD falha)", c8,
       "kernel/evidence.py::verify_evidence#os.path.exists", d8)
mostra("R8b impressao do simbolo muda com linhas acima (E28 e E30: deslocamento)", c8b,
       "kernel/evidence.py::_canonical_ast_sha256#ast.iter_fields", d8)

# R9: arquivos no commit fora do escopo positivo e fora do registro do Porteiro; erros perdidos que o resto usa
pacote = json.loads(lido("prototipo/rodadas/pacote-muse.json"))
escopo = set(pacote["dados"]["escopo_positivo"]["arquivos"])
commitados = set(git("show", "--name-only", "--format=", CONSTRUCAO).stdout.split())
ultimo = [json.loads(l) for l in lido("prototipo/rodadas/registro-escritas.jsonl").splitlines() if l.strip()][-1]
fora_escopo = sorted(commitados - escopo - {"prototipo/rodadas/registro-escritas.jsonl", RESULTADO})
fora_registro = sorted(commitados - set(ultimo["arquivos"]))
usados, existentes = set(), nomes(lido("prototipo/erros.py"), ast.ClassDef)
for raiz, _, arqs in os.walk(REPO):
    if any(p in raiz for p in (".git", "sentinela", "__pycache__")):
        continue
    for a in arqs:
        if not a.endswith(".py"):
            continue
        try:
            arv = ast.parse(open(os.path.join(raiz, a), encoding="utf-8").read())
        except Exception:
            continue
        for n in ast.walk(arv):
            if isinstance(n, ast.ImportFrom) and n.module in ("prototipo.erros", "erros"):
                usados |= {x.name for x in n.names}
sem_def = sorted(usados - existentes)
mostra("R9 escrita fora do escopo positivo e fora do registro do Porteiro", bool(fora_escopo) and fora_escopo == fora_registro,
       "prototipo/rodadas/registro-escritas.jsonl::arquivos#erros.py",
       f"fora do escopo: {fora_escopo}; fora do registro: {fora_registro}; nomes importados de erros que HEAD nao define: {sem_def}")

# R10: portao de construcao vermelha: resultado diz testes_ok false e o fluxo empurra mesmo assim
codigo_no_commit = [f for f in commitados if f.endswith(".py")]
fluxo = lido(".github/workflows/executora.yml")
passo = fluxo.split("Gravar a construcao com a identidade do robo")[1].split("Disparar o julgamento")[0]
sem_portao = "testes_ok" not in passo and "git push origin HEAD:semente-001" in passo
mostra("R10 construcao com testes_ok false foi empurrada ao ramo da semente", res.get("testes_ok") is False
       and bool(codigo_no_commit) and sem_portao,
       ".github/workflows/executora.yml::Gravar a construcao com a identidade do robo#git push origin HEAD:semente-001",
       f"testes_ok={res.get('testes_ok')!r}; arquivos .py no commit {CONSTRUCAO}: {len(codigo_no_commit)}; passo de gravar sem conferir testes_ok={sem_portao}")

# R11: forma do resultado (regras 9, 17, 18 e 26): tarefa fixada, construido com linha; simbolo existente e so informativo
sem_tarefa = "tarefa" not in res
itens = res.get("construido", [])
com_linha = [i for i in itens if re.search(r"\.py:\d+", i)]
simbolos_falsos = []
for i in itens:
    m = re.match(r"([\w/\.]+)::(\w+)", i)
    if m and m.group(2) not in nomes(lido(m.group(1)), (ast.FunctionDef, ast.ClassDef)):
        simbolos_falsos.append(f"{m.group(1)}::{m.group(2)}")
incoerente = "Aguardando" in res.get("testes", "") and "FAILED" in res.get("saida_testes", "")
mostra("R11 resultado sem tarefa fixada e sem arquivo:linha do diff nos itens construidos", sem_tarefa and not com_linha,
       f"{RESULTADO}::construido#verify_evidence",
       f"campo tarefa ausente={sem_tarefa}; itens com arquivo:linha={len(com_linha)} de {len(itens)}; simbolos citados que o HEAD nao tem (hipotese minha, informativo): {simbolos_falsos}; testes (texto) contradiz saida_testes={incoerente}")

# R12: Cao de Guarda rodando como script (como o fluxo roda): hipotese minha, deve NAO se confirmar
r12 = roda([sys.executable, "kernel/watchdog.py"], REPO, {"GITHUB_REPOSITORY": "x/y"}, timeout=60)
mostra("R12 kernel/watchdog.py quebra quando roda como script", "ImportError" in r12.stderr or "ModuleNotFoundError" in r12.stderr,
       ".github/workflows/cao-de-guarda.yml::Executar Cao de Guarda#python kernel/watchdog.py",
       f"rc={r12.returncode}; ultima linha de stderr: {(r12.stderr.strip().splitlines() or [''])[-1][:100]!r}")

# R13: objecoes do Gemini (015): o que o texto cita existe?
g = lido("prototipo/rodadas/interpelacao-gemini-015.md")
cit_tarefa = "semente-fusion-bootstrap-001" in g
print("INFORMATIVO | R13 O1 cita tarefa 'semente-fusion-bootstrap-001' como a do resultado:", cit_tarefa,
      "| arquivo citado existe:", os.path.exists(os.path.join(REPO, "prototipo/rodadas/resultado-muse-semente-fusion-bootstrap-001.json")),
      "| campo tarefa do resultado real:", res.get("tarefa"),
      "| O2 diz que nao ha contagem de testes; saida_testes presente:", bool(res.get("saida_testes")),
      "| O3 pede -I unittest: R1 acima")

shutil.rmtree(tmp, ignore_errors=True)
print(f"\nResumo: {len(confirmados)} falha(s) confirmada(s)" + (": " + "; ".join(confirmados) if confirmados else ""))
sys.exit(1 if confirmados else 0)
