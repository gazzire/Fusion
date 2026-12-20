"""Rodada 020 | ataque do Claude ao HEAD de semente-001 (arvore devolvida pelo PR 22, 621db1a).

Rode: python3 -I prototipo/rodadas/rodada-020-claude-ataque.py
Saida 0 = nada confirmado; saida 1 = ha falha confirmada.
Reproducao que nao se confirma nao conta como falha.
Evidencia no formato arquivo::simbolo#impressao (arquivo:linha na migracao).
Regra 22: a suite roda por `unittest discover`, nunca por nome de modulo sob -I;
codigo do repositorio e importado por subprocesso `-I` com sys.path explicito.
Determinismo: nada aqui usa concorrencia, rede ou aleatoriedade; GITHUB_TOKEN
e GH_TOKEN saem do ambiente (nada chama o GitHub). Duas execucoes seguidas
dao a mesma lista de itens.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE = "0e38263"          # ultima arvore atacada e julgada (184 testes OK)
TENTATIVA = "bb61916"     # primeira tentativa reprovada (E32)
DEZ = ["prototipo/biblioteca.py", "prototipo/disputas.py", "prototipo/motor.py", "prototipo/juiz.py",
       "kernel/evidence.py", "testes/test_biblioteca.py", "testes/test_disputas.py",
       "testes/test_forma_consenso_008.py", "testes/test_migracao_evidencia.py",
       "testes/test_revisao_final_009.py"]
PACOTE_020 = "08164c0"    # commit em que o pacote 020 (com a pre-condicao antiga) esta gravado
NOVA_PRE = ("git checkout 0e38263 -- " + " ".join(DEZ)
            + " && git rm -f kernel/__init__.py prototipo/erros.py")
confirmados = []
SEM_TOKEN = {"GITHUB_TOKEN": "", "GH_TOKEN": ""}


def git(*args, cwd=None):
    return subprocess.run(["git", "-C", cwd or REPO, *args], capture_output=True, text=True)


def mostra(rotulo, confirmado, evid, detalhe):
    print(f"{'CONFIRMADO' if confirmado else 'NAO CONFIRMADO'} | {rotulo} ({evid}) | {detalhe}")
    if confirmado:
        confirmados.append(rotulo)


def info(rotulo, evid, detalhe):
    print(f"INFO | {rotulo} ({evid}) | {detalhe}")


def roda(cmd, cwd, env_extra=None, timeout=600):
    env = dict(os.environ)
    env.update(SEM_TOKEN)
    env.update(env_extra or {})
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env, timeout=timeout)


def py(codigo, cwd=None, env_extra=None):
    """Roda codigo do repositorio sob -I com sys.path explicito (regra 22)."""
    pre = "import sys; sys.path.insert(0, %r)\n" % REPO
    return roda([sys.executable, "-I", "-c", pre + codigo], cwd or REPO, env_extra)


def resumo_unittest(saida):
    ult = [l for l in saida.splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
    return " / ".join(ult[-2:]) if ult else (saida.strip().splitlines() or ["sem saida"])[-1][:100]


def numeros(saida):
    m = re.search(r"Ran (\d+) tests", saida)
    f = re.search(r"failures=(\d+)", saida)
    e = re.search(r"errors=(\d+)", saida)
    return (int(m.group(1)) if m else 0, int(f.group(1)) if f else 0, int(e.group(1)) if e else 0,
            "OK" in saida.splitlines()[-1:] or saida.strip().endswith("OK"))


def exporta(rev, destino):
    ar = subprocess.run(["git", "-C", REPO, "archive", rev], capture_output=True)
    subprocess.run(["tar", "-x", "-C", destino], input=ar.stdout, check=True)
    sent = os.path.join(REPO, "sentinela")
    if os.path.isdir(sent) and not os.path.exists(os.path.join(destino, "sentinela")):
        os.symlink(sent, os.path.join(destino, "sentinela"))


def suite(raiz):
    # a base 0e38263 nao tem testes/__init__.py: sem pacote, nao se usa `-t .`
    topo = ["-t", "."] if os.path.exists(os.path.join(raiz, "testes", "__init__.py")) else []
    p = roda([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes", *topo], raiz)
    return p.stdout + p.stderr


tmp = tempfile.mkdtemp(prefix="r020-")
try:
    # ---------------------------------------------------------------- R1 suite do HEAD contra a base
    base_dir = os.path.join(tmp, "base")
    os.makedirs(base_dir)
    exporta(BASE, base_dir)
    saida_base = suite(base_dir)
    saida_head = suite(REPO)
    nb, fb, eb, _ = numeros(saida_base)
    nh, fh, eh, _ = numeros(saida_head)
    base_ok = "FAILED" not in saida_base and nb >= 184
    mostra("R1 suite do HEAD vermelha contra base verde (E45)", base_ok and (fh + eh) > 0,
           "testes/test_biblioteca.py::TestBibliotecaPersistencia#unittest",
           f"HEAD: {resumo_unittest(saida_head)} ({nh} testes); base {BASE}: {resumo_unittest(saida_base)} ({nb} testes)")

    # ---------------------------------------------------------------- R2 hash de cada arquivo
    na_base, na_tent = 0, 0
    for f in DEZ + ["kernel/__init__.py", "prototipo/erros.py"]:
        h = git("rev-parse", f"HEAD:{f}").stdout.strip()
        if h == git("rev-parse", f"{BASE}:{f}").stdout.strip() and h:
            na_base += 1
        if h == git("rev-parse", f"{TENTATIVA}:{f}").stdout.strip() and h:
            na_tent += 1
    mostra("R2 arvore do HEAD e a tentativa reprovada, nao a base (E45)", na_base < len(DEZ) and na_tent == len(DEZ) + 2,
           "prototipo/motor.py:1",
           f"dos 10 arquivos, {na_base} com o hash de {BASE}; dos 12 conferidos (10 + kernel/__init__.py + prototipo/erros.py), "
           f"{na_tent} com o hash de {TENTATIVA}")
    info("R2b linhas", "prototipo/biblioteca.py:1",
         "HEAD tem %d linhas em biblioteca.py; base tem %d" % (
             len(open(os.path.join(REPO, "prototipo/biblioteca.py")).read().splitlines()),
             len(git("show", f"{BASE}:prototipo/biblioteca.py").stdout.splitlines())))

    # ---------------------------------------------------------------- R3 pre-condicao antiga do pacote 020
    antigo = json.loads(git("show", f"{PACOTE_020}:prototipo/rodadas/pacote-muse.json").stdout)
    cmd_antigo = antigo["dados"]["pre_condicao_do_dono"]["comando"]
    wt = os.path.join(tmp, "wt-antigo")
    git("worktree", "add", "-q", "--detach", wt, "HEAD")
    p3 = subprocess.run(["bash", "-c", cmd_antigo], cwd=wt, capture_output=True, text=True)
    sobrou = os.path.exists(os.path.join(wt, "kernel/__init__.py")) and os.path.exists(os.path.join(wt, "prototipo/erros.py"))
    mostra("R3 comando da pre-condicao do pacote 020 aborta no HEAD (E46)", p3.returncode != 0 and sobrou,
           "prototipo/rodadas/pacote-muse.json::dados#pre_condicao_do_dono",
           f"rc={p3.returncode}; ultima linha: {(p3.stderr.strip().splitlines() or ['sem erro'])[-1][:110]}; "
           f"orfaos kernel/__init__.py e prototipo/erros.py continuam la: {sobrou}")
    git("worktree", "remove", "--force", wt)

    # ---------------------------------------------------------------- R3b comando novo restaura a base
    wt2 = os.path.join(tmp, "wt-novo")
    git("worktree", "add", "-q", "--detach", wt2, "HEAD")
    sent = os.path.join(REPO, "sentinela")
    if os.path.isdir(sent):
        os.symlink(sent, os.path.join(wt2, "sentinela"))
    p3b = subprocess.run(["bash", "-c", NOVA_PRE], cwd=wt2, capture_output=True, text=True)
    s3b = suite(wt2)
    n3, f3, e3, _ = numeros(s3b)
    so_g2 = re.findall(r"^(?:FAIL|ERROR): (\S+)", s3b, re.M)
    info("R3b comando novo da pre-condicao", "prototipo/rodadas/pacote-muse.json::dados#pre_condicao_do_dono",
         f"rc={p3b.returncode}; {resumo_unittest(s3b)} ({n3} testes); reprovados: {so_g2}")
    ok_novo = p3b.returncode == 0 and n3 >= 184 and so_g2 == ["test_g2_claude_ataca_exige_always_no_if"]
    print(f"{'VERIFICADO' if ok_novo else 'FALHOU'} | R3b comando novo restaura 184 testes e deixa so a falha do fluxo do dono")
    git("worktree", "remove", "--force", wt2)

    # ---------------------------------------------------------------- R4 validar_caminhos por texto cru
    r4 = py("""
from prototipo import executora_github as e
res = {}
for c in ["kernel/porteiro.py", ".github/workflows/executora.yml", "./kernel/porteiro.py",
          "./.github/workflows/executora.yml", "kernel//porteiro.py", ".github//workflows/executora.yml"]:
    try:
        e.validar_caminhos([c]); res[c] = "ACEITO"
    except Exception as x:
        res[c] = "recusado"
import json; print(json.dumps(res))
""")
    try:
        res4 = json.loads(r4.stdout.strip().splitlines()[-1])
    except Exception:
        res4 = {}
    controle = res4.get("kernel/porteiro.py") == "recusado" and res4.get(".github/workflows/executora.yml") == "recusado"
    furos = [c for c, v in res4.items() if v == "ACEITO"]
    mostra("R4 caminho proibido passa com './' ou '//' (E47)", controle and len(furos) >= 4,
           "prototipo/executora_github.py::validar_caminhos#startswith",
           f"controle recusa os dois nomes limpos: {controle}; aceitos: {furos}" if res4 else f"nao rodou: {r4.stderr[-200:]}")

    # ---------------------------------------------------------------- R5 escrita real pelo caminho aceito
    r5 = py("""
import json, tempfile, pathlib
from prototipo import executora_github as e
raiz = pathlib.Path(tempfile.mkdtemp())
(raiz / "kernel").mkdir(); (raiz / "kernel/porteiro.py").write_text("ORIGINAL", encoding="utf-8")
(raiz / "prototipo/rodadas").mkdir(parents=True)
(raiz / "prototipo/rodadas/estado.json").write_text("{}", encoding="utf-8")
resp = json.dumps({"arquivos": {"./kernel/porteiro.py": "TROCADO", "prototipo/rodadas/estado.json": "{\\"estado\\": \\"pronto_para_o_dono\\"}"},
                   "resultado": {"construido": []}})
arquivos, _ = e.interpretar_resposta(resp)
e.aplicar_arquivos(arquivos, raiz=raiz)
print(json.dumps({"porteiro": (raiz / "kernel/porteiro.py").read_text(encoding="utf-8"),
                  "estado": (raiz / "prototipo/rodadas/estado.json").read_text(encoding="utf-8")}))
""")
    try:
        res5 = json.loads(r5.stdout.strip().splitlines()[-1])
    except Exception:
        res5 = {}
    mostra("R5 a executora regrava kernel/porteiro.py e o estado do ciclo (E47)",
           res5.get("porteiro") == "TROCADO" and "pronto_para_o_dono" in res5.get("estado", ""),
           "prototipo/executora_github.py::aplicar_arquivos#write_text",
           f"kernel/porteiro.py depois: {res5.get('porteiro')!r}; estado.json depois: {res5.get('estado')!r}" if res5 else f"nao rodou: {r5.stderr[-200:]}")

    # ---------------------------------------------------------------- R6 escopo do pacote nao e checado
    r6 = py("""
import json, inspect
from prototipo import executora_github as e
resp = json.dumps({"arquivos": {"provas/aceitacao_e26_a_e30.py": "x", "prototipo/biblioteca.py": "", "testes/test_biblioteca.py": "",
                                "FUSION-DESENHO-OFICIAL.md": "x", "prototipo/rodadas/disputas.json": "{}"},
                   "resultado": {"construido": []}})
arquivos, _ = e.interpretar_resposta(resp)
print(json.dumps({"aceitos": sorted(arquivos),
                  "params_interpretar": list(inspect.signature(e.interpretar_resposta).parameters),
                  "params_construir": list(inspect.signature(e.construir).parameters)}))
""")
    try:
        res6 = json.loads(r6.stdout.strip().splitlines()[-1])
    except Exception:
        res6 = {}
    sem_escopo = res6 and not any("escopo" in p or "pacote" in p for p in res6["params_interpretar"]) and len(res6["aceitos"]) == 5
    mostra("R6 resposta com arquivos fora do escopo_positivo do pacote e aceita (E48)", bool(sem_escopo),
           "prototipo/executora_github.py::interpretar_resposta#validar_caminhos",
           f"aceitos: {res6.get('aceitos')}; interpretar_resposta recebe so {res6.get('params_interpretar')}" if res6 else f"nao rodou: {r6.stderr[-200:]}")

    # ---------------------------------------------------------------- R7 resultado gravado sem tarefa
    r7 = py("""
import json, tempfile, pathlib
from prototipo import executora_github as e
raiz = pathlib.Path(tempfile.mkdtemp()); (raiz / "prototipo/rodadas").mkdir(parents=True)
chamado = []
e.porteiro.registrar_escrita = lambda *a, **k: chamado.append(a) or {}
class P: stdout = "abc\\n"
caminho = e.gravar_resultado_e_registrar("rodada-x", {}, {"construido": ["x"], "tarefa": "OUTRA-TAREFA"}, "m", False, "saida",
                                        raiz=raiz, executar=lambda *a, **k: P())
g = json.loads((raiz / caminho).read_text(encoding="utf-8"))
sem = e.gravar_resultado_e_registrar("rodada-y", {}, {"construido": ["x"]}, "m", False, "saida", raiz=raiz, executar=lambda *a, **k: P())
g2 = json.loads((raiz / sem).read_text(encoding="utf-8"))
print(json.dumps({"tarefa_com_valor_alheio": g.get("tarefa"), "tarefa_sem_campo": g2.get("tarefa", "AUSENTE"), "arquivo": caminho}))
""")
    try:
        res7 = json.loads(r7.stdout.strip().splitlines()[-1])
    except Exception:
        res7 = {}
    mostra("R7 o resultado grava a `tarefa` do modelo, nao a do pacote, e nao grava nenhuma quando falta (E49)",
           res7.get("tarefa_com_valor_alheio") == "OUTRA-TAREFA" and res7.get("tarefa_sem_campo") == "AUSENTE",
           "prototipo/executora_github.py::gravar_resultado_e_registrar#caminho_resultado",
           f"arquivo rodada-x com tarefa {res7.get('tarefa_com_valor_alheio')!r}; arquivo rodada-y sem campo: {res7.get('tarefa_sem_campo')!r}"
           if res7 else f"nao rodou: {r7.stderr[-200:]}")

    # ---------------------------------------------------------------- R8 pendencia fecha pelo nome do arquivo
    r8 = py("""
import json, base64
import kernel.watchdog as w
pacote = {"tarefa": "rodada-x"}
def gh(metodo, caminho, corpo=None):
    if "pacote-muse.json" in caminho:
        return {"content": base64.b64encode(json.dumps(pacote).encode()).decode()}
    if "resultado-muse-rodada-x.json" in caminho:
        return {"content": base64.b64encode(json.dumps({"tarefa": "OUTRA-TAREFA", "testes_ok": False}).encode()).decode()}
    if "estado.json" in caminho:
        return {"content": base64.b64encode(json.dumps({"estado": "aguardando_correcao_muse"}).encode()).decode()}
    return {"_error": "404"}
w.gh = gh
print(json.dumps({"pendente": w.pacote_pendente("semente-001")}))
""", env_extra={"GITHUB_REPOSITORY": "x/y", "GITHUB_TOKEN": "t"})
    try:
        res8 = json.loads(r8.stdout.strip().splitlines()[-1])
    except Exception:
        res8 = {}
    mostra("R8 pacote_pendente fecha a pendencia com resultado de tarefa alheia e testes_ok false (E49)",
           res8 and res8.get("pendente") is None,
           "kernel/watchdog.py::pacote_pendente#resultado-muse",
           f"resultado com tarefa 'OUTRA-TAREFA' e testes_ok false no nome do pacote -> pendente={res8.get('pendente')!r}"
           if res8 else f"nao rodou: {r8.stderr[-300:]}")

    # ---------------------------------------------------------------- R9 seletor do resultado mais recente
    r9 = py("""
import json
from prototipo import interpelacao_gemini as g
print(json.dumps({"escolhido": g.resultado_mais_recente()}))
""")
    escolhido = json.loads(r9.stdout.strip().splitlines()[-1])["escolhido"] if r9.returncode == 0 else None

    def ct(f):
        s = git("log", "-1", "--format=%ct", "--", f).stdout.strip()
        return int(s) if s else 0
    arqs = sorted(os.path.relpath(os.path.join(d, n), REPO) for d, _, ns in os.walk(os.path.join(REPO, "prototipo/rodadas"))
                  for n in ns if re.match(r"resultado-muse-.*\.json$", n))
    pelo_git = max(arqs, key=ct) if arqs else None
    mostra("R9 resultado_mais_recente do Gemini escolhe pelo `gravado_em` escrito dentro do arquivo (E50)",
           escolhido is not None and ct(escolhido) < ct(pelo_git),
           "prototipo/interpelacao_gemini.py::resultado_mais_recente#instante_gravado",
           f"escolhe {escolhido} (commit de {ct(escolhido)}); o mais novo no git e {pelo_git} (commit de {ct(pelo_git)})")
    # controle sintetico: arquivo novo sem gravado_em perde para arquivo velho com gravado_em
    r9b = py("""
import json, os, tempfile
from prototipo import interpelacao_gemini as g
d = tempfile.mkdtemp(); os.makedirs(d + "/prototipo/rodadas"); os.chdir(d)
open("prototipo/rodadas/resultado-muse-velho.json", "w").write(json.dumps({"gravado_em": "2026-12-19T17:39:00-03:00", "tarefa": "outra-semente"}))
os.utime("prototipo/rodadas/resultado-muse-velho.json", (1, 1))
open("prototipo/rodadas/resultado-muse-rodada-099-corrige.json", "w").write(json.dumps({"tarefa": "rodada-099-corrige", "testes_ok": True}))
print(json.dumps({"escolhido": g.resultado_mais_recente()}))
""")
    esc9b = json.loads(r9b.stdout.strip().splitlines()[-1])["escolhido"] if r9b.returncode == 0 else None
    mostra("R9b entrega nova sem `gravado_em` perde para arquivo antigo que traz o campo (E50)",
           bool(esc9b) and esc9b.endswith("velho.json"),
           "prototipo/interpelacao_gemini.py::instante_gravado#menor",
           f"escolhido: {esc9b}; a executora nao grava `gravado_em` (R7: so executora, modelo, testes_ok, saida_testes)")

    # ---------------------------------------------------------------- R10 fluxo empurra sem ler testes_ok (E43 aberto)
    yml = open(os.path.join(REPO, ".github/workflows/executora.yml"), encoding="utf-8").read()
    linhas = yml.splitlines()
    n_push = next((i + 1 for i, l in enumerate(linhas) if "git push origin HEAD:semente-001" in l), 0)
    mostra("R10 executora.yml empurra sem ler testes_ok (E43 continua)", n_push > 0 and "testes_ok" not in yml,
           f".github/workflows/executora.yml:{n_push}",
           f"push na linha {n_push}; 'testes_ok' aparece {yml.count('testes_ok')} vezes no arquivo; nenhum consumidor de testes_ok no repositorio alem do gravador")

    # ---------------------------------------------------------------- Objecoes do Gemini (interpelacao-gemini-016.md, 08164c0)
    boot = "prototipo/rodadas/resultado-muse-semente-bootstrap-001.json"
    boot_json = json.load(open(os.path.join(REPO, boot), encoding="utf-8"))
    quando_boot = ct(boot)
    quando_pacote = int(git("log", "-1", "--format=%ct", "7c723c6").stdout.strip())
    ha_res_020 = [a for a in arqs if re.search(r"rodada-02\d", a)]
    pacotes = git("log", "--format=%h", "-S" + boot_json["tarefa"], "--", "prototipo/rodadas/pacote-muse.json").stdout.split()
    mostra("O1 premissa: a Muse abandonou a tarefa 020 com um resultado de outra semente", False,
           boot + "::tarefa#semente-fusion-bootstrap-001",
           f"resultado do dia {quando_boot} (commit do dono) e anterior ao pacote 020 ({quando_pacote}): {quando_boot < quando_pacote}; "
           f"resultados com 02x no nome: {ha_res_020}; pacote que citou essa tarefa no historico: {pacotes}")
    info("O1 propriedade", "kernel/watchdog.py::pacote_pendente#resultado-muse",
         "confirmada em parte por R7 e R8 (E49) e a causa de a objecao ter lido o arquivo errado e R9 (E50)")
    mostra("O2 premissa: o resultado entregue omite a suite (a Muse escondeu 36 falhas)", False,
           boot + "::construido#semente",
           "o arquivo e documento do dono para outra semente, nao entrega da Muse; as 7 falhas e 29 erros eram da construcao 5ef29b0, ja revertida; "
           f"a suite atual do HEAD traz {fh} falhas e {eh} erros (R1)")
    n_consumidores = sum(1 for d, _, ns in os.walk(REPO) for n in ns
                         if n.endswith((".py", ".yml")) and "/.git" not in d and "/sentinela" not in d and "rodadas" not in d
                         and "testes_ok" in open(os.path.join(d, n), encoding="utf-8", errors="ignore").read()
                         and not n.startswith("test_"))
    info("O2 propriedade", "prototipo/executora_github.py::gravar_resultado_e_registrar#testes_ok",
         f"arquivos .py/.yml fora de rodadas/ e testes/ que citam testes_ok: {n_consumidores} (so o gravador); nenhum portao le o campo (R10)")
    r13 = py("import kernel.evidence, prototipo.juiz, prototipo.motor, prototipo.biblioteca, prototipo.disputas; print('importou')")
    r12 = py("from prototipo import executora_github as e; print(callable(getattr(e, 'main', None)), callable(getattr(e, 'construir', None)))")
    mostra("O3 premissa: executora_github.py::main ausente e modulos quebrados por sintaxe", False,
           "prototipo/executora_github.py::main#def",
           f"main e construir existem: {r12.stdout.strip()}; importar kernel.evidence, juiz, motor, biblioteca e disputas: {r13.stdout.strip() or r13.stderr.strip()[-120:]}")
    info("O3 propriedade", "prototipo/motor.py:1",
         "confirmada em parte por R1 e R2 (E45): a base nao foi restaurada e a suite tem falhas; a causa e a reversao do PR 22, nao um bypass da Muse")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
    git("worktree", "prune")

print()
print("Escapes confirmados neste ataque:", len(confirmados), confirmados)
sys.exit(1 if confirmados else 0)
