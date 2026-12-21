"""Rodada 017 | Claude | Ataque a correcao E23 a E25 (resultado-muse-rodada-012.json) e a migracao de
evidencia (resultado-muse-desenvolvimento-migracao-evidencia.json); enfrenta as quatro objecoes do texto de
interpelacao-gemini-013.md (commits 2e8200a a a8e9d39) e ratifica ou reabre os hunks "passo 0B".

Uso, da raiz, com FUSION_SENTINELA e historico completo do git:
  python3 -I prototipo/rodadas/rodada-017-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha na construcao; 0 se nenhum se confirma.
INFORMATIVO nao conta como falha. Item R3 usa um segundo Python (3.12) se existir (variavel
FUSION_PY312 ou o caminho do uv); sem ele o item fica INFORMATIVO com a simulacao show_empty.
"""
import ast
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "prototipo"))
sys.path.insert(0, str(RAIZ / "kernel"))
R = RAIZ / "prototipo/rodadas"
resultados = []


def registrar(nome, confirmado, detalhe, informativo=False):
    rotulo = "INFORMATIVO" if informativo else ("CONFIRMADO" if confirmado else "NAO CONFIRMADO")
    resultados.append((nome, rotulo))
    print(f"{rotulo} | {nome} | {detalhe}")


def git(*a):
    return subprocess.run(["git", "-C", str(RAIZ), *a], capture_output=True, text=True)


def pasta():
    return Path(tempfile.mkdtemp())


import biblioteca as B  # noqa: E402
import disputas as D  # noqa: E402
import evidence as E  # noqa: E402

# ------------------------------------------------------------ R6: texto de fora com substituto isolado
t = pasta()
b = B.Biblioteca(str(t / "b.json"))
b.registrar_ficha("VID-1", "c")
tipos = {}
for nome, fn in (("emprestar", lambda: b.emprestar("VID-1", "muse\ud800", 1)),
                 ("registrar_ficha", lambda: b.registrar_ficha("VID-2", "cat\udfff"))):
    try:
        fn()
        tipos[nome] = "aceito"
    except B.ErroBiblioteca:
        tipos[nome] = "ErroBiblioteca"
    except BaseException as exc:  # noqa: BLE001
        tipos[nome] = type(exc).__name__
sobra = [p.name for p in t.iterdir() if p.name.endswith(".tmp")]
crua = [k for k, v in tipos.items() if v not in ("aceito", "ErroBiblioteca")]
registrar("R6/E26 texto com substituto isolado sai do modulo como excecao crua (prototipo/biblioteca.py::Biblioteca._persistir#captura so OSError)",
          bool(crua),
          f"retorno por chamada={tipos}; temporario que sobra={sobra}; disputas normaliza o mesmo texto "
          "(prototipo/disputas.py::_normalizar_texto) e a biblioteca nao; regras 14 e 16 e a frase 'nenhuma excecao crua' do resultado 012")

# ------------------------------------------------------------ R5: contrato de evidencia entre os dois modulos
t = pasta()
reg = D.RegistroDisputas(str(t / "d.json"))
aceitas = []
for ev in ("/etc/hostname:1", "prototipo/disputas.py:99999", "prototipo/disputas.py:0"):
    try:
        reg.abrir("t", "Claude", ev, "d")
        aceitas.append(ev)
    except D.ErroDisputa:
        pass
bib = B.Biblioteca.__new__(B.Biblioteca)
bib.raiz = RAIZ.resolve()
recusadas_bib = []
for ev in ("/etc/hostname:1", "prototipo/disputas.py:99999", "prototipo/disputas.py:0"):
    try:
        bib._conferir_evidencia(ev)
    except B.ErroBiblioteca:
        recusadas_bib.append(ev)
registrar("R5/E27 disputas aceita evidencia fora da arvore e linha inexistente que a biblioteca recusa (prototipo/disputas.py::_validar_evidencia)",
          len(aceitas) > 0 and len(recusadas_bib) == 3,
          f"disputas aceitou={aceitas}; biblioteca recusou={recusadas_bib}; regra 19: arquivo e linha existem na arvore")

# ------------------------------------------------------------ R3: impressao entre versoes do Python
py12 = os.environ.get("FUSION_PY312") or str(Path.home() / ".local/share/uv/python/cpython-3.12-linux-x86_64-gnu/bin/python3.12")
codigo = ("import sys,json;sys.path.insert(0,sys.argv[1]);import evidence;from pathlib import Path;"
          "print(evidence.symbol_sha256(Path(sys.argv[2])/'prototipo/biblioteca.py','_agora')[1])")
ok_a, h_aqui = E.symbol_sha256(RAIZ / "prototipo/biblioteca.py", "_agora")
if Path(py12).exists():
    out = subprocess.run([py12, "-I", "-c", codigo, str(RAIZ / "kernel"), str(RAIZ)], capture_output=True, text=True)
    h_12 = out.stdout.strip()
    registrar("R3/E28 mesma impressao de simbolo muda entre Python 3.12 e o atual (kernel/evidence.py::_canonical_ast_sha256, 'estavel entre versoes')",
              bool(h_12) and h_12 != h_aqui and sys.version_info >= (3, 13),
              f"python atual {sys.version.split()[0]}: {h_aqui[:16]}; python 3.12: {h_12[:16]}; o juiz do CI roda 3.12 e a matriz 3.11 a 3.13 "
              "(.github/workflows/ci.yml); evidencia cunhada num lado e recusada no outro")
else:
    no = [x for x in ast.parse((RAIZ / "prototipo/biblioteca.py").read_text()).body if getattr(x, "name", "") == "_agora"][0]
    h_sim = hashlib.sha256(ast.dump(no, include_attributes=False, show_empty=True).encode()).hexdigest() \
        if sys.version_info >= (3, 13) else h_aqui
    registrar("R3 impressao entre versoes (sem segundo Python; simulacao show_empty)", False,
              f"python 3.12 ausente; padrao={h_aqui[:16]} show_empty={h_sim[:16]}", informativo=True)

# ------------------------------------------------------------ R4: kernel gera, disputas recusa
rej = []
total = 0
for p in sorted((RAIZ / "prototipo").rglob("*.py")):
    rel = p.relative_to(RAIZ)
    try:
        ks = E._collect_symbols(ast.parse(p.read_text(encoding="utf-8")))
        ds = D._simbolos(str(p))
    except Exception:  # noqa: BLE001
        continue
    for nome, nos in ks.items():
        if len(nos) != 1:
            continue
        total += 1
        ok, ev = E.format_evidence(rel, nome)
        try:
            D._validar_evidencia(ev, raiz=str(RAIZ))
        except D.ErroDisputa as exc:
            rej.append((rel.as_posix(), nome, str(exc)[:40]))
registrar("R4/E29 simbolo unico para kernel/evidence.py e recusado como ambiguo por prototipo/disputas.py (tres coletores divergentes)",
          bool(rej),
          f"{total} simbolos unicos pelo kernel em prototipo/; recusados pela copia de disputas={len(rej)}; exemplos={rej[:3]}; "
          "a ordem do dono (desenvolvimento-migracao-evidencia.md, item 2) manda conferir com verify_evidence")

# ------------------------------------------------------------ R7: mutacao sobrevive aos testes novos
clone = pasta() / "r"
subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(RAIZ), str(clone)], check=True, capture_output=True)
alvo = clone / "prototipo/disputas.py"
fonte = alvo.read_text(encoding="utf-8")
assert "if len(achados[simbolo]) > 1:" in fonte
alvo.write_text(fonte.replace("if len(achados[simbolo]) > 1:", "if False:"), encoding="utf-8")
env = dict(os.environ)
res = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes", "-p", "test_migracao_evidencia.py"],
                     cwd=clone, capture_output=True, text=True, env=env)
sobrevive = res.returncode == 0
txt = (RAIZ / "testes/test_migracao_evidencia.py").read_text(encoding="utf-8")
registrar("R7/E30 remover a recusa por ambiguidade nao quebra nenhum teste novo (testes/test_migracao_evidencia.py; criterio da ordem: duplicidade e constante de modulo)",
          sobrevive and "ambig" not in txt.lower() and "duplic" not in txt.lower(),
          f"saida do unittest com a mutacao={res.returncode} ({res.stderr.strip().splitlines()[-1] if res.stderr.strip() else ''}); "
          f"o teste cita duplicidade={'duplic' in txt.lower()}; cita constante={'LIMITE' in txt and 'LIMITE' in txt.split('def test_')[1:][0] if False else any('LIMITE' in b for b in txt.split('def test_')[1:])}")

# ------------------------------------------------------------ R1/R2: G2 do ataque 009
alvo_008 = RAIZ / "prototipo/rodadas/rodada-008-claude-ataque.py"
original = git("show", "7281256:prototipo/rodadas/rodada-008-claude-ataque.py").stdout
exec_cmd = ["-I", "-c", "import sys;s=sys.stdin.read();F=sys.argv[1];exec(compile(s,F,'exec'),{'__file__':F,'__name__':'__main__'})", str(alvo_008)]
cru = subprocess.run([sys.executable, *exec_cmd], input=original, capture_output=True, text=True)
conf_cru = [l.split("|")[1].strip()[:2] for l in cru.stdout.splitlines() if l.startswith("CONFIRMADO")]
nao_cru = [l.split("|")[1].strip()[:2] for l in cru.stdout.splitlines() if l.startswith("NAO CONFIRMADO")]
x = pasta()
(x / "x.py").write_text("x = 1\n", encoding="utf-8")
prelude = textwrap.dedent(f"""
    import sys
    sys.path.insert(0, {str(RAIZ / 'prototipo')!r})
    import disputas as _d
    _d._raiz_do_repositorio = lambda: {str(x)!r}
""")
shim = subprocess.run([sys.executable, *exec_cmd], input=prelude + original, capture_output=True, text=True)
conf_shim = [l.split("|")[1].strip()[:2] for l in shim.stdout.splitlines() if l.startswith("CONFIRMADO")]
nao_shim = [l.split("|")[1].strip()[:2] for l in shim.stdout.splitlines() if l.startswith("NAO CONFIRMADO")]
registrar("R1 existe reparo do G2 que preserva a cobertura: original 008 com a raiz de disputas em pasta com x.py (prova de viabilidade, nao falha)",
          False,
          f"original cru: saida={cru.returncode}, confirmados={conf_cru}, nao confirmados={nao_cru} (quebra na preparacao do Q3, nada de Q3 a Q8 roda); "
          f"original com raiz apontada: saida={shim.returncode}, confirmados={conf_shim}, nao confirmados={nao_shim}. "
          "Se so o Q8 confirma, o reparo era possivel sem abrir mao de Q3 a Q8 do original contra a arvore", informativo=True)
stub = pasta() / "stub.py"
stub.write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
atual_stub = subprocess.run([sys.executable, "-I", str(stub)], capture_output=True, text=True)
quebra_declarada = (cru.returncode != 0 and conf_cru == [] and "evidencia aponta arquivo inexistente: x.py" in cru.stderr
                    and "Q1" in nao_cru and "Q2" in nao_cru)
fonte_009 = (R / "rodada-009-claude-ataque.py").read_text(encoding="utf-8")
no_commit = "quebra_declarada" in git("show", "aa23487:prototipo/rodadas/rodada-009-claude-ataque.py").stdout
ainda = "quebra_declarada" in fonte_009
passa_g2 = atual_stub.returncode == 0 and quebra_declarada and ainda
registrar("R2/E31 G2 do ataque 009 passa com o ataque 008 atual trocado por um que sai 0 (prototipo/rodadas/rodada-009-claude-ataque.py::quebra_declarada)",
          passa_g2,
          f"008 atual simulado por stub: saida={atual_stub.returncode}; quebra_declarada={quebra_declarada}; hunk presente no commit aa23487={no_commit}; "
          f"hunk presente na arvore={ainda} (a recalibragem do Claude na rodada 017 troca a quebra declarada por rodar o original inteiro com a raiz apontada; "
          "enquanto o hunk existir o item confirma). Antes do hunk o G2 provava Q3 a Q8 contra a arvore pelo original do git, independente de arquivo que a Muse edita",
          informativo=False)

# ------------------------------------------------------------ Objecoes do Gemini (interpelacao-gemini-013, texto de a8e9d39)
# G-O2: raiz da evidencia nao depende de cwd
t = pasta()
(t / "alvo.py").write_text("def f():\n    return 1\n", encoding="utf-8")
ok, imp = E.symbol_sha256(t / "alvo.py", "f")
roots = []
for cwd in (RAIZ / "testes", Path(tempfile.gettempdir()), Path("/")):
    old = os.getcwd()
    os.chdir(cwd)
    try:
        r = D.RegistroDisputas(str(t / f"d{len(roots)}.json"))
        r.abrir("t", "Claude", "prototipo/disputas.py:1", "d")
        roots.append("aceita")
    except D.ErroDisputa as exc:
        roots.append(f"ErroDisputa: {str(exc)[:40]}")
    finally:
        os.chdir(old)
registrar("G-O2 resolucao de evidencia em prototipo/disputas.py depende do diretorio corrente", any(r != "aceita" for r in roots),
          f"abrir() com evidencia relativa valida a partir de testes/, pasta temporaria e /: {roots}; a raiz vem de __file__ "
          "(prototipo/disputas.py::_raiz_do_repositorio), nao de os.getcwd()")

# G-O4: metodos homonimos em classes distintas
t = pasta()
(t / "m.py").write_text("class HandlerA:\n    def executar(self):\n        return 'a'\n\n\nclass HandlerB:\n    def executar(self):\n        return 'b'\n\n\n"
                        "def externa():\n    def interna():\n        return 1\n    return interna\n", encoding="utf-8")
ok_a, ha = E.symbol_sha256(t / "m.py", "HandlerA.executar")
ok_b, hb = E.symbol_sha256(t / "m.py", "HandlerB.executar")
ok_i, hi = E.symbol_sha256(t / "m.py", "externa.interna")
res4 = {}
r = D.RegistroDisputas(str(t / "d.json"), raiz=str(t))
for nome, ev in (("A", f"m.py::HandlerA.executar#{ha}"), ("B", f"m.py::HandlerB.executar#{hb}"), ("interna", f"m.py::externa.interna#{hi}"),
                 ("A com hash de B", f"m.py::HandlerA.executar#{hb}"), ("nome nao qualificado", f"m.py::executar#{ha}")):
    try:
        r.abrir("t", "Claude", ev, "d")
        res4[nome] = "aceita"
    except D.ErroDisputa as exc:
        res4[nome] = "recusa"
bib = B.Biblioteca.__new__(B.Biblioteca)
bib.raiz = t.resolve()
res4b = {}
for nome, ev in (("A", f"m.py::HandlerA.executar#{ha}"), ("B", f"m.py::HandlerB.executar#{hb}"), ("A com hash de B", f"m.py::HandlerA.executar#{hb}")):
    try:
        bib._conferir_evidencia(ev)
        res4b[nome] = "aceita"
    except B.ErroBiblioteca:
        res4b[nome] = "recusa"
esperado = {"A": "aceita", "B": "aceita", "interna": "aceita", "A com hash de B": "recusa", "nome nao qualificado": "recusa"}
registrar("G-O4 metodo homonimo em classes distintas e rejeitado por falsa ambiguidade ou confere a impressao errada (prototipo/disputas.py:125, prototipo/biblioteca.py:414)",
          res4 != esperado or res4b != {"A": "aceita", "B": "aceita", "A com hash de B": "recusa"},
          f"disputas={res4}; biblioteca={res4b}; escopo qualificado 'Classe.metodo' vale nos dois modulos (a prova existe aqui, nao nos testes: ver R7)")

# G-O3: trava nao vaza descritor nem fica presa depois de falha
import errno  # noqa: E402
from unittest import mock  # noqa: E402

t = pasta()
b = B.Biblioteca(str(t / "b.json"))
b.registrar_ficha("VID-1", "c")
fd_antes = len(os.listdir("/proc/self/fd")) if os.path.isdir("/proc/self/fd") else None
for i in range(200):
    try:
        b.emprestar("VID-1", "muse\ud800", 1) if i % 2 else b.emprestar("VID-9", "m", 1)
    except Exception:  # noqa: BLE001
        pass
with mock.patch.object(B.os, "replace", side_effect=OSError(errno.ENOSPC, "cheio")):
    for _ in range(50):
        try:
            b.emprestar("VID-1", "m", 1)
        except B.ErroBiblioteca:
            pass
fd_depois = len(os.listdir("/proc/self/fd")) if fd_antes is not None else None
outra = B.Biblioteca(str(t / "b.json"), espera_trava=0.2)
try:
    outra.emprestar("VID-1", "m", 2)
    liberou = True
except B.ErroBiblioteca:
    liberou = False
registrar("G-O3 vazamento de descritor ou trava presa depois de falha dentro da secao critica (prototipo/biblioteca.py::Biblioteca._secao_critica)",
          (fd_antes is not None and fd_depois > fd_antes) or not liberou,
          f"descritores antes={fd_antes}, depois de 250 falhas={fd_depois}; segunda instancia consegue a trava depois das falhas={liberou}; "
          "a conferencia da concorrencia real (50 processos) fica em testes/test_biblioteca.py e nos ataques 012 a 016, nao no test_migracao_evidencia.py")

# G-O1: fato de processo (editou ataque) - informativo; o veredito de cada hunk esta em rodada-017-claude.md
editados = [l for l in git("log", "--format=%h", "f15ce8c..HEAD", "--", "prototipo/rodadas/rodada-0*-claude-ataque.py").stdout.split()]
registrar("G-O1 a Muse editou arquivos de ataque do Claude depois do pacote (fato)", False,
          f"{len(editados)} commits em ataques desde f15ce8c: {editados}; pacote 012, instrucao 6: 'NAO edite arquivos rodada-00N'; "
          "ratificacao hunk a hunk em rodada-017-claude.md", informativo=True)

conf = [n for n, rot in resultados if rot == "CONFIRMADO"]
print(f"\n{len(conf)} falha(s) confirmada(s) na construcao; {len(resultados)} itens")
raise SystemExit(1 if conf else 0)
