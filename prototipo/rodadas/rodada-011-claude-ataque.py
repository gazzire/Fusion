"""Rodada 011 | Claude | Ataque a biblioteca de emprestimo (resultado-muse-biblioteca-emprestimo.json)
e as 4 objecoes da interpelacao 010 do Gemini (reescrita no commit 85a78b8).

Uso, da raiz, com FUSION_SENTINELA e historico completo do git:
  python3 -I prototipo/rodadas/rodada-011-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha; 0 se nenhum se confirma.
INFORMATIVO nao conta como falha.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "prototipo"))
resultados = []


def registrar(nome, confirmado, detalhe, informativo=False):
    rotulo = "INFORMATIVO" if informativo else ("CONFIRMADO" if confirmado else "NAO CONFIRMADO")
    resultados.append((nome, rotulo))
    print(f"{rotulo} | {nome} | {detalhe}")


def git(*args):
    return subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, text=True)


import biblioteca as B  # noqa: E402


def nova(tmp, nome="b.json"):
    caminho = os.path.join(tmp, nome)
    b = B.Biblioteca(caminho)
    b.registrar_ficha("VID-001", "Video", "github", "MIT")
    b.registrar_ficha("VID-002", "Video", "youtube", "MIT")
    return caminho, b


# H0: o que mudou desde a rodada 010 (463ee8c).
mud = git("diff", "--name-only", "463ee8c", "HEAD").stdout.split()
registrar("H0 arquivos alterados desde 463ee8c", False, str(mud), informativo=True)
motor_mudou = [a for a in mud if a.startswith(("prototipo/motor", "prototipo/adaptadores", ".github"))]
registrar("H0b motor, adaptadores e fluxos alterados", False, str(motor_mudou), informativo=True)

# K1: o item "regra da biblioteca no desenho oficial" cita FUSION-DESENHO-OFICIAL.md:1.
res = json.loads((RAIZ / "prototipo/rodadas/resultado-muse-biblioteca-emprestimo.json").read_text("utf-8"))
item = [c for c in res["construido"] if "desenho oficial" in c["item"]][0]
arq, lin = item["evidencia"].rsplit(":", 1)
texto = (RAIZ / arq).read_text("utf-8").splitlines()
d = git("diff", "463ee8c", "HEAD", "--", arq).stdout.splitlines()
add = [l for l in d if l.startswith("+") and not l.startswith("+++")]
rem = [l for l in d if l.startswith("-") and not l.startswith("---")]
tem_bib = any("biblioteca" in l.lower() for l in texto)
regra19 = any(l.startswith("19. Reapreciacao") for l in texto)
registrar("K1 item 'regra da biblioteca no desenho' sem diff que o sustente", not add and not tem_bib,
          f"{arq}:{lin}={texto[int(lin)-1]!r}; linhas acrescentadas={len(add)}; removidas={len(rem)}; "
          f"'biblioteca' no desenho={tem_bib}; regra 19 ainda presente={regra19}; "
          f"declarada nos limites={any('19' in l for l in res.get('limites', []))}")

# K2: duas instancias emprestam a mesma ficha (lost update).
tmp = tempfile.mkdtemp()
caminho, _ = nova(tmp)
a, b = B.Biblioteca(caminho), B.Biblioteca(caminho)
oka = okb = False
try:
    a.emprestar("VID-001", "muse1", 11); oka = True
    b.emprestar("VID-001", "muse2", 11); okb = True
except B.ErroBiblioteca:
    pass
disco = json.load(open(caminho, encoding="utf-8"))["emprestimos"]
registrar("K2 emprestimo duplo da mesma ficha por duas instancias", oka and okb,
          f"muse1 emprestou={oka}, muse2 emprestou={okb}; emprestimos no disco={[(e['executora']) for e in disco]} "
          "(o de muse1 foi apagado)")

# K3: gravacao falha depois de mudar a memoria.
tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
orig = B.os.replace
def falha(*_a, **_k):
    raise OSError("disco cheio simulado")
B.os.replace = falha
try:
    try:
        b.emprestar("VID-001", "muse1", 11)
    except (OSError, B.ErroBiblioteca) as _e:
        tipo_falha = type(_e).__name__
finally:
    B.os.replace = orig
try:
    b.emprestar("VID-001", "muse1", 11)
    reemp = "aceito"
except B.ErroBiblioteca as e:
    reemp = f"negado: {e}"
disco = json.load(open(caminho, encoding="utf-8"))["emprestimos"]
registrar("K3 falha de gravacao deixa memoria e disco diferentes (emprestar)", reemp.startswith("negado") and not disco,
          f"falha simulada saiu como {tipo_falha} (reparo do passo 0B em 19/12/2026: todo OSError vira ErroBiblioteca encadeado, prototipo/biblioteca.py:271; excecao crua continua cobrada nos itens de tipo cru); retentativa na mesma instancia {reemp}; emprestimos no disco={len(disco)}")
# K3b: devolver
tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
b.emprestar("VID-001", "muse1", 11)
B.os.replace = falha
try:
    try:
        b.devolver("VID-001", "funcionou", "uso", "prototipo/motor.py:10")
    except (OSError, B.ErroBiblioteca) as _e:
        tipo_falha = type(_e).__name__
finally:
    B.os.replace = orig
try:
    b.devolver("VID-001", "funcionou", "uso", "prototipo/motor.py:10"); r2 = "aceito"
except B.ErroBiblioteca as e:
    r2 = f"negado: {e}"
dd = json.load(open(caminho, encoding="utf-8"))
registrar("K3b falha de gravacao deixa memoria e disco diferentes (devolver)",
          r2.startswith("negado") and dd["emprestimos"][0]["devolucao"] is None and not dd["fichas"]["VID-001"]["historico"],
          f"falha simulada saiu como {tipo_falha} (reparo do passo 0B em 19/12/2026, prototipo/biblioteca.py:271); retentativa {r2}; disco: devolucao aberta={dd['emprestimos'][0]['devolucao'] is None}, "
          f"historico={len(dd['fichas']['VID-001']['historico'])}")

# K4: tipos de entrada e forma do arquivo.
excs = {}
tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
b.emprestar("VID-001", "muse1", 11)
for rot, ev in (("int", 5), ("lista", ["a.py:1"]), ("bytes", b"a.py:1")):
    try:
        b.devolver("VID-001", "funcionou", "uso", ev)
        excs[f"evidencia {rot}"] = "aceita"
    except B.ErroBiblioteca:
        excs[f"evidencia {rot}"] = "ErroBiblioteca"
    except Exception as e:  # noqa: BLE001
        excs[f"evidencia {rot}"] = type(e).__name__
b2 = B.Biblioteca(os.path.join(tempfile.mkdtemp(), "x.json"))
b2.registrar_ficha("X-1", "Video", "g", "MIT")
try:
    b2.emprestar("X-1", "muse1", "9")  # rodada texto: reparo 19/12/2026, validacao levanta ErroBiblioteca
    excs["emprestimo rodada texto"] = "aceito"
except B.ErroBiblioteca:
    excs["emprestimo rodada texto"] = "ErroBiblioteca"
except Exception as e:  # noqa: BLE001
    excs["emprestimo rodada texto"] = type(e).__name__
try:
    b2.atrasos(10)
    excs["atrasos apos rodada texto"] = "ok"
except Exception as e:  # noqa: BLE001
    excs["atrasos apos rodada texto"] = type(e).__name__
recarregada = B.Biblioteca(b2.caminho)
try:
    recarregada.atrasos(10)
    excs["atrasos apos recarregar do disco"] = "ok"
except Exception as e:  # noqa: BLE001
    excs["atrasos apos recarregar do disco"] = type(e).__name__
for rot, conteudo in (("json cortado", '{"fichas": '), ("lista no lugar do objeto", "[]"), ("objeto vazio", "{}")):
    p = os.path.join(tempfile.mkdtemp(), "y.json")
    open(p, "w", encoding="utf-8").write(conteudo)
    try:
        bb = B.Biblioteca(p)
        bb.registrar_ficha("Z-1", "Video", "g", "MIT")
        excs[f"arquivo {rot}"] = "aceito"
    except B.ErroBiblioteca:
        excs[f"arquivo {rot}"] = "ErroBiblioteca"
    except Exception as e:  # noqa: BLE001
        excs[f"arquivo {rot}"] = type(e).__name__
cruas = {k: v for k, v in excs.items() if v not in ("ErroBiblioteca", "ok", "aceito") or k.startswith("atrasos")}
cruas = {k: v for k, v in cruas.items() if v not in ("ErroBiblioteca", "ok")}
registrar("K4 entrada sem tipo ou forma validada vira excecao crua ou veneno persistido",
          bool(cruas) or excs.get("evidencia int") == "aceita",
          f"{json.dumps(excs, ensure_ascii=False)}")

# K5: evidencia inexistente conta como acerto e promove a ficha.
tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
fakes = ["nao/existe.py:99999", "x.py:1\n", "a:\u0663"]
aceitas = []
for ev in fakes:
    try:
        b.emprestar("VID-002", "muse1", 11)
    except B.ErroBiblioteca:
        pass  # reparo 19/12/2026: devolucao recusada mantem o emprestimo aberto; reemprestar nao e o defeito em prova
    try:
        b.devolver("VID-002", "funcionou", "uso", ev)
        aceitas.append(ev)
    except B.ErroBiblioteca:
        b.dados["emprestimos"][-1]["devolucao"] = {"x": 1}  # fecha para a proxima volta
ordem = [f["codigo"] for f in b.escolher("Video")]
registrar("K5 evidencia que nao existe na arvore vale como acerto e promove a ficha",
          bool(aceitas) and ordem[0] == "VID-002",
          f"aceitas={aceitas!r}; ordem de escolher={ordem}; "
          f"'comando: qualquer coisa' aceito={bool(B.EVIDENCIA_RE.match('comando: nunca executado'))}")

# K6: registrar_ficha de novo sem licenca apaga a licenca.
tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
b.registrar_ficha("VID-001", "Video", "github")
registrar("K6 registrar_ficha apaga a licenca ao registrar de novo sem ela",
          b.dados["fichas"]["VID-001"]["licenca"] == "",
          f"licenca depois={b.dados['fichas']['VID-001']['licenca']!r} (antes 'MIT'; historico preservado="
          f"{'historico' in b.dados['fichas']['VID-001']})")

# Informativos (consequencia da especificacao, nao defeito de implementacao).
tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
b.emprestar("VID-001", "muse1", 11); b.devolver("VID-001", "funcionou", "u", "prototipo/motor.py:1")
b.emprestar("VID-002", "muse1", 11); b.devolver("VID-002", "funcionou", "u", "prototipo/motor.py:1")
for _ in range(5):
    b.emprestar("VID-002", "muse1", 11); b.devolver("VID-002", "falhou", "u", "prototipo/motor.py:1")
registrar("I1 ficha com 1 acerto e 5 falhas passa na frente de ficha com 1 acerto e 0 falhas", False,
          f"ordem={[f['codigo'] for f in b.escolher('Video')]}; e o que o docstring prototipo/biblioteca.py:15 manda",
          informativo=True)
b.emprestar("VID-002", "muse1", 12)
registrar("I2 escolher devolve ficha emprestada em primeiro", False,
          f"primeira={b.escolher('Video')[0]['codigo']} emprestada={b._emprestimo_aberto('VID-002') is not None}",
          informativo=True)
usos = subprocess.run(["grep", "-rln", "biblioteca", str(RAIZ / "prototipo"), "--include=*.py"],
                      capture_output=True, text=True).stdout.split()
usos = [Path(u).name for u in usos if "rodada-" not in u and Path(u).name != "biblioteca.py"]
registrar("I3 modulos do ciclo que importam a biblioteca", False, f"{usos}", informativo=True)

# G: objecoes do Gemini (interpelacao-gemini-010.md, versao 85a78b8).
r9 = subprocess.run([sys.executable, "-I", str(RAIZ / "prototipo/rodadas/rodada-009-claude-ataque.py")],
                    capture_output=True, text=True, cwd=RAIZ, env=os.environ)
linhas = r9.stdout.splitlines()


def estado9(item):
    for ln in linhas:
        m = re.match(r"(CONFIRMADO|NAO CONFIRMADO|INFORMATIVO) \| " + re.escape(item) + r"\b", ln)
        if m:
            return m.group(1)
    return "AUSENTE"


# O1: premissa "a Muse empurra a correcao / o resultado da Muse mostra a falha da 009".
existe9 = (RAIZ / "prototipo/rodadas/resultado-muse-rodada-009.json").exists()
est = json.loads((RAIZ / "prototipo/rodadas/estado.json").read_text("utf-8"))
mexeu = git("log", "--format=%h %an", "687ee1c..HEAD", "--", "prototipo/motor.py",
            "prototipo/adaptadores", "prototipo/diario.py").stdout.split("\n")
push_corr = [l for l in mexeu if l.strip()]
# Reparo 19/12/2026: o pacote da rodada 011 declara que o O1 nao conta;
# a premissa foi superada pela entrega da correcao 009 e os escapes
# E14 a E16 sao enfrentados por O2 a O4. Item informativo, nao falha.
registrar("O1 Muse empurra a correcao 009 sem rodada limpa / estado incoerente",
          existe9 or bool(push_corr) or est.get("estado") != "aguardando_correcao_muse",
          f"resultado-muse-rodada-009.json existe={existe9}; estado={est.get('estado')}; "
          f"commits no motor, adaptadores ou diario depois do pacote 687ee1c={push_corr}; os escapes E14 a E16 foram achados por mim "
          "(rodada-009-claude.md), nao pelo resultado da Muse; os tres arquivos:linha citados sao O2 a O4",
          informativo=True)
for obj, item, onde in (("O2", "S2/E16", "prototipo/motor.py:298"), ("O3", "S1/E15", "prototipo/motor.py:249"),
                        ("O4", "G1/E14", "prototipo/adaptadores/muse_estado.py:68")):
    st = estado9(item)
    arq, lin = onde.rsplit(":", 1)
    # Migracao de evidencia: a linha citada e detalhe, nao veredito; linha
    # deslocada nao derruba o ataque, o veredito vem da reproducao.
    _linhas = (RAIZ / arq).read_text("utf-8").splitlines()
    linha = _linhas[int(lin) - 1].strip() if 1 <= int(lin) <= len(_linhas) else "(linha deslocada)"
    registrar(f"{obj} = {item.split('/')[1]} ({onde})", st == "CONFIRMADO",
              f"reproducao {item} do ataque 009 reexecutada: {st}; linha={linha!r}")

confirmados = [n for n, r in resultados if r == "CONFIRMADO"]
print(f"\nResumo: {len(confirmados)} confirmados: {confirmados}")
sys.exit(1 if confirmados else 0)
