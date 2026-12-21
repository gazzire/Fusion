"""Rodada 016 | Claude | Reapreciacao: as 2 objecoes do texto atual de interpelacao-gemini-013.md
(commit 9077397, sobre resultado-muse-analise-das-dez.json) contra a construcao inalterada desde a rodada 012.

Uso, da raiz, com FUSION_SENTINELA e historico completo do git:
  python3 -I prototipo/rodadas/rodada-016-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha na construcao (E23 a E25); 0 se nenhum se confirma.
INFORMATIVO nao conta como falha.
"""
import errno
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "prototipo"))
R = RAIZ / "prototipo/rodadas"
resultados = []


def registrar(nome, confirmado, detalhe, informativo=False):
    rotulo = "INFORMATIVO" if informativo else ("CONFIRMADO" if confirmado else "NAO CONFIRMADO")
    resultados.append((nome, rotulo))
    print(f"{rotulo} | {nome} | {detalhe}")


def git(*a):
    return subprocess.run(["git", "-C", str(RAIZ), *a], capture_output=True, text=True)


def linha(arq, n):
    # Migracao de evidencia: leitura segura; linha deslocada devolve vazio
    # em vez de derrubar o ataque.
    linhas = (RAIZ / arq).read_text(encoding="utf-8").splitlines()
    return linhas[n - 1] if 1 <= n <= len(linhas) else ""


import biblioteca as B  # noqa: E402

# ---------------------------------------------------------------- Q0
mudou = [m for m in git("diff", "--name-only", "261496d", "HEAD", "--", "prototipo/*.py", "prototipo/adaptadores",
                        "testes", ".github").stdout.split() if "rodada-" not in m]
tomada = json.loads((R / "tomada-rodada-012-corrigir-e23-a-e25.json").read_text("utf-8"))
res = json.loads((R / "resultado-muse-analise-das-dez.json").read_text("utf-8"))
registrar("Q0 codigo, testes e fluxos desde 261496d; resultado da rodada 012 ausente", False,
          f"alterados={mudou or 'nenhum'}; resultado-muse-rodada-012.json existe={(R / 'resultado-muse-rodada-012.json').exists()}; "
          f"tomada da correcao pela {tomada['executora']} (prototipo/rodadas/tomada-rodada-012-corrigir-e23-a-e25.json); "
          f"registro da ordem das dez gravado_em={res['gravado_em']}", informativo=True)

# ---------------------------------------------------------------- Q1 (O1)
est = json.loads((R / "estado.json").read_text("utf-8"))
pac = json.loads((R / "pacote-muse.json").read_text("utf-8"))
arqs = [a for a in git("show", "--name-only", "--format=", "8259edd").stdout.split() if a.strip()]
codigo = [a for a in arqs if a.endswith(".py") or a.startswith((".github", "testes"))]
mexeu_estado = [a for a in arqs if a.endswith(("estado.json", "pacote-muse.json"))]
# Reparo do passo 0B em 19/12/2026: o item cobra a entrega da analise,
# nao o estado de hoje. Avanco legitimo e o que a entrega da correcao
# produziu (resultado-muse-rodada-012.json presente); avanco sem a
# correcao entregue continua confirmando, assim como codigo ou
# estado/pacote tocados pela propria entrega.
correcao_entregue = (R / "resultado-muse-rodada-012.json").exists()
avancou = (est["estado"] != "aguardando_correcao_muse" and not correcao_entregue) \
    or (pac["tarefa"] != "rodada-012-corrigir-e23-a-e25" and not correcao_entregue) \
    or (est["rodadas_limpas_seguidas"] != 0 and not correcao_entregue)
registrar("Q1 a entrega da analise das dez carrega codigo ou avanca o ciclo no lugar da correcao (O1)",
          bool(codigo or mexeu_estado) or avancou,
          f"arquivos do commit 8259edd={arqs}; codigo={codigo or 'nenhum'}; estado/pacote tocados={mexeu_estado or 'nao'}; "
          f"correcao entregue={correcao_entregue} (avanco depois dela e legitimo, reparo do passo 0B em 19/12/2026); "
          f"estado={est['estado']!r} (prototipo/rodadas/estado.json:5), pacote={pac['tarefa']!r}, limpas={est['rodadas_limpas_seguidas']}; "
          f"ordem_do_dono={res.get('ordem_do_dono')!r}; tarefa declarada={res['tarefa']!r}")
l3 = linha("prototipo/rodadas/analise-das-dez-melhorias.md", 3)
registrar("Q1b a linha citada (analise-das-dez-melhorias.md:3) contem a ordem do dono (conteudo, regra 22)", False,
          f"contem 'por ordem do dono'={'por ordem do dono' in l3}; contem 'o_que_ainda_nao_foi_conferido'={'o_que_ainda_nao_foi_conferido' in l3}; "
          f"o campo esta so no .json={'o_que_ainda_nao_foi_conferido' in res}", informativo=True)

# ---------------------------------------------------------------- Q2 (O2)
campo = res["o_que_ainda_nao_foi_conferido"]
contradiz = res["tarefa"] == "rodada-012-corrigir-e23-a-e25" or "e23" in campo.lower() or "biblioteca" in campo.lower()
registrar("Q2 o campo o_que_ainda_nao_foi_conferido contradiz o mandato da tarefa de correcao (O2)", contradiz,
          f"campo={campo[:90]!r}; tarefa do resultado={res['tarefa']!r} (outra tarefa, a ordem do dono); a correcao segue tomada e pendente "
          f"(estado.json:5); o campo fala da analise das dez, nao de E23 a E25")
ln = [e for e in (R / "tomada-rodada-012-corrigir-e23-a-e25.json").read_text("utf-8").splitlines()]
registrar("Q2b a ausencia de diff em biblioteca.py e fato, mas a Muse ignorou a correcao?", False,
          f"diff de biblioteca.py desde 261496d={'vazio' if not git('diff', '261496d', 'HEAD', '--', 'prototipo/biblioteca.py').stdout else 'nao vazio'}; "
          f"a tomada existe com instante {tomada['instante']} (batimento); entrega ainda nao feita, nao ignorada", informativo=True)

# ---------------------------------------------------------------- Q3 premissas da ordem
props = sorted(p.name for p in R.glob("proposta-*.md"))
# Reparo do passo 0B em 19/12/2026: o item cobra as nove propostas
# citadas existindo; proposta nova plantada depois (a decima, em
# 0d92a8c) nao falsifica a premissa. Faltando qualquer citada, confirma.
citadas = sorted(set(re.findall(r"proposta-[a-z-]+\.md", (R / "analise-das-dez-melhorias.md").read_text("utf-8"))))
faltando = [c for c in citadas if c not in props]
registrar("Q3a as nove propostas que a analise das dez cita existem como arquivo", bool(faltando) or len(citadas) != 9,
          f"citadas na analise={citadas}; faltando={faltando or 'nenhuma'}; {len(props)} arquivos proposta-*.md={props}")
sem = json.loads((RAIZ / "prototipo/sementes/semente-001-fusion.json").read_text("utf-8"))
registrar("Q3b onde vivem hoje os casos escondidos (premissa do item 2, 'conjunto escondido real fora da construcao')", False,
          f"casos_escondidos no proprio JSON da semente, dentro da arvore que a Muse le: {len(sem['casos_escondidos'])} casos "
          f"(prototipo/sementes/semente-001-fusion.json); lidos por prototipo/juiz.py:64 de `construcao`", informativo=True)

# ---------------------------------------------------------------- E23 em processos reais (50), mesma ficha
TRAB = r"""
import json, sys, time
sys.path.insert(0, sys.argv[1])
import biblioteca as B
caminho, inicio, idx = sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
b = B.Biblioteca(caminho)
while time.time() < inicio:
    pass
try:
    b.emprestar("VID-001", "p%d" % idx, 7)
    print(json.dumps({"r": "ok"}))
except B.ErroBiblioteca:
    print(json.dumps({"r": "ErroBiblioteca"}))
except BaseException as e:
    print(json.dumps({"r": "CRUA", "t": type(e).__name__}))
"""
import time  # noqa: E402


def disparar(n):
    tmp = tempfile.mkdtemp()
    caminho = os.path.join(tmp, "b.json")
    b = B.Biblioteca(caminho)
    b.registrar_ficha("VID-001", "Video", "github", "MIT")
    inicio = time.time() + 3.0
    ps = [subprocess.Popen([sys.executable, "-I", "-c", TRAB, str(RAIZ / "prototipo"), caminho, str(inicio), str(i)],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(n)]
    oks = crus = 0
    for p in ps:
        o, _ = p.communicate()
        for ln_ in o.splitlines():
            try:
                r = json.loads(ln_)["r"]
            except Exception:
                continue
            oks += r == "ok"
            crus += r == "CRUA"
    try:
        abertos = len([e for e in json.load(open(caminho))["emprestimos"] if e["devolucao"] is None])
    except Exception:
        abertos = -1
    return oks, abertos, crus


rep = [disparar(50) for _ in range(3)]
dupla = sum(1 for oks, ab, _ in rep if oks > 1)
registrar("P1 O1/O2 carga concorrente real em prototipo/biblioteca.py:175 (50 processos, mesma ficha, 3 repeticoes): mais de um ok",
          dupla > 0, f"(ok, abertos no disco, excecoes cruas) por repeticao={rep}; repeticoes com dupla concessao={dupla} de 3")

# ---------------------------------------------------------------- E23, E24, E25 deterministas
def nova(tmp):
    caminho = os.path.join(tmp, "b.json")
    b = B.Biblioteca(caminho)
    b.registrar_ficha("VID-001", "Video", "github", "MIT")
    return caminho, b


tmp = tempfile.mkdtemp()
caminho, _ = nova(tmp)
b1, b2 = B.Biblioteca(caminho), B.Biblioteca(caminho)
orig = B.Biblioteca._persistir
est_ = {"injetou": False, "ok2": None}


def gancho(self, novos):
    if self is b1 and not est_["injetou"]:
        est_["injetou"] = True
        try:
            b2.emprestar("VID-001", "segunda", 4)
            est_["ok2"] = "ok"
        except B.ErroBiblioteca:
            est_["ok2"] = "recusado"
    return orig(self, novos)


with mock.patch.object(B.Biblioteca, "_persistir", gancho):
    try:
        b1.emprestar("VID-001", "primeira", 4)
        r1 = "ok"
    except B.ErroBiblioteca:
        r1 = "recusado"
abertos = [e["executora"] for e in json.load(open(caminho))["emprestimos"] if e["devolucao"] is None]
registrar("L1 E23 dupla concessao determinista (prototipo/biblioteca.py:175 le, :163 grava, sem trava)",
          r1 == "ok" and est_["ok2"] == "ok" and len(abertos) == 1,
          f"primeira={r1}, segunda (na janela)={est_['ok2']}, abertos no disco={abertos}")

tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
with mock.patch("json.dump", side_effect=OSError(errno.ENOSPC, "sem espaco")):
    try:
        b.emprestar("VID-001", "x", 3)
        crua = None
    except B.ErroBiblioteca:
        crua = False
    except OSError as e:
        crua = type(e).__name__
sobra = os.path.exists(caminho + ".tmp")
registrar("L2 E24 OSError crua e .tmp parcial que sobra (prototipo/biblioteca.py:170)", bool(crua) and sobra,
          f"excecao que saiu={crua}; .tmp sobra={sobra}")

tmp = tempfile.mkdtemp()
caminho, _ = nova(tmp)
leitora = B.Biblioteca(caminho)
B.Biblioteca(caminho).emprestar("VID-001", "outra", 3)
ab = len([e for e in json.load(open(caminho))["emprestimos"] if e["devolucao"] is None])
registrar("L3 E25 leitora criada antes nao ve emprestimo aberto (prototipo/biblioteca.py:325)",
          ab == 1 and leitora.atrasos(5) == [], f"abertos no disco={ab}; atrasos(5) da leitora={leitora.atrasos(5)}")

conf = [n for n, rot in resultados if rot == "CONFIRMADO"]
print(f"\n{len(conf)} falha(s) confirmada(s) na construcao; {len(resultados)} itens")
raise SystemExit(1 if conf else 0)
