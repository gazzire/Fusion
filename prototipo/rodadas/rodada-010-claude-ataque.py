"""Rodada 010 | Claude | Reapreciacao da construcao da rodada 008 contra a interpelacao 010 do Gemini.

Sem construcao nova desde o ataque 009 (nenhum resultado-muse-rodada-009.json). Este ataque
(a) prova que a arvore de codigo nao mudou, (b) reexecuta as reproducoes G1, S1 e S2 que
cobrem as objecoes O1 a O3 do Gemini, (c) reproduz a guarda do fluxo para a O4 e (d) confere
a O5 contra o ataque 008 e o registro de disputas.

Uso, da raiz, com FUSION_SENTINELA e historico completo do git:
  python3 -I prototipo/rodadas/rodada-010-claude-ataque.py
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
resultados = []


def registrar(nome, confirmado, detalhe, informativo=False):
    rotulo = "INFORMATIVO" if informativo else ("CONFIRMADO" if confirmado else "NAO CONFIRMADO")
    resultados.append((nome, rotulo))
    print(f"{rotulo} | {nome} | {detalhe}")


def git(*args, cwd=RAIZ):
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)


def rodar(script):
    return subprocess.run([sys.executable, "-I", str(RAIZ / "prototipo/rodadas" / script)],
                          capture_output=True, text=True, cwd=RAIZ, env=os.environ)


# H0: a arvore de codigo, testes e fluxos nao mudou desde o ataque 009 (687ee1c).
mudou = git("diff", "--name-only", "687ee1c", "HEAD", "--", "prototipo/*.py",
            "prototipo/adaptadores", "testes", ".github").stdout.split()
registrar("H0 codigo, testes e fluxos desde 687ee1c", False,
          f"arquivos alterados={mudou}; resultado-muse-rodada-009.json existe="
          f"{(RAIZ / 'prototipo/rodadas/resultado-muse-rodada-009.json').exists()}. "
          "Se vazio e sem resultado, esta e reapreciacao da mesma construcao.", informativo=True)

# O1 a O3: reexecuta o ataque 009 e le G1, S1, S2.
r9 = rodar("rodada-009-claude-ataque.py")
linhas = r9.stdout.splitlines()


def estado(item):
    for ln in linhas:
        m = re.match(r"(CONFIRMADO|NAO CONFIRMADO|INFORMATIVO) \| " + re.escape(item) + r"\b", ln)
        if m:
            return m.group(1)
    return "AUSENTE"


for objecao, item, escape, onde in [
    ("O1", "G1/E14", "E14", "prototipo/adaptadores/muse_estado.py:68"),
    ("O2", "S1/E15", "E15", "prototipo/motor.py:249"),
    ("O3", "S2/E16", "E16", "prototipo/motor.py:298"),
]:
    st = estado(item)
    registrar(f"{objecao} = {escape} ({onde})", st == "CONFIRMADO",
              f"reproducao {item} do ataque 009 reexecutada contra a mesma arvore: {st}; "
              f"saida do ataque 009={r9.returncode}")

# O4: empurrao so com o fluxo nao acorda o Claude (guarda do fluxo, extraida do proprio yml).
yml = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(encoding="utf-8")
m = re.search(r"if (git diff --name-only HEAD\^ HEAD \| grep -q '[^']+'); then", yml)
tmp = Path(tempfile.mkdtemp())
try:
    git("init", "-q", cwd=tmp)
    for k, v in (("user.email", "x@x"), ("user.name", "x")):
        git("config", k, v, cwd=tmp)
    (tmp / "prototipo/rodadas").mkdir(parents=True)
    (tmp / ".github/workflows").mkdir(parents=True)
    (tmp / "prototipo/rodadas/resultado-muse-a.json").write_text("{}")
    git("add", "-A", cwd=tmp); git("commit", "-qm", "base", cwd=tmp)
    (tmp / ".github/workflows/claude-ataca.yml").write_text("x: 1\n")
    git("add", "-A", cwd=tmp); git("commit", "-qm", "so fluxo", cwd=tmp)
    so_fluxo = subprocess.run(m.group(1), shell=True, cwd=tmp).returncode == 0 if m else None
    (tmp / "prototipo/rodadas/resultado-muse-b.json").write_text("{}")
    git("add", "-A", cwd=tmp); git("commit", "-qm", "com resultado", cwd=tmp)
    com_resultado = subprocess.run(m.group(1), shell=True, cwd=tmp).returncode == 0 if m else None
finally:
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
registrar("O4 registro so com o fluxo acorda o Claude (.github/workflows/claude-ataca.yml:42)",
          bool(so_fluxo) or not com_resultado,
          f"guarda extraida={bool(m)}; registro so com fluxo atacar={so_fluxo}; registro com "
          f"resultado atacar={com_resultado}. O fluxo isolado nao acorda; so o resultado acorda. "
          "Os dois registros foram limite declarado pela Muse (403 na API), nao falha da guarda.")

# O5: disputas 17 a 20 foram fechadas com o ataque 008 vermelho?
r8 = rodar("rodada-008-claude-ataque.py")
disp = {d["numero"]: d for d in json.loads(
    (RAIZ / "prototipo/rodadas/disputas.json").read_text(encoding="utf-8"))["disputas"]}
fechadas_sem_citar = [n for n in (17, 18, 19, 20)
                      if disp[n]["estado"] != "fechada" or "NAO CONFIRMADO" not in (disp[n]["reproducao"] or "")
                      or not disp[n]["dissenso"]]
q1a4_ok = all(estado_ in r8.stdout for estado_ in
              [f"NAO CONFIRMADO | {q}" for q in ("Q1", "Q2", "Q3", "Q4")])
registrar("O5 disputas 17 a 20 fechadas com ataque 008 vermelho (prototipo/disputas.py:86, disputas.json)",
          r8.returncode != 0 or bool(fechadas_sem_citar) or not q1a4_ok,
          f"ataque 008 atual saida={r8.returncode}; Q1 a Q4 NAO CONFIRMADO={q1a4_ok}; disputas sem "
          f"reproducao citada ou sem dissenso={fechadas_sem_citar}. O unico item vermelho do 008 original "
          "era o Q8 (calibragem, erro meu, G2 do ataque 009: " + estado("G2") + "); reparo f82168f ratificado.")

# H6: o pacote pendente existe e e a tarefa certa.
pacote = json.loads((RAIZ / "prototipo/rodadas/pacote-muse.json").read_text(encoding="utf-8"))
registrar("H6 pacote pendente da Muse completo", not str(pacote.get("tarefa", "")).startswith("rodada-")  # reparo 19/12/2026: pacote avanca a cada rodada; H6 exige pacote de rodada completo, nao tarefa fixa
          or len(pacote.get("instrucoes", [])) < 9,
          f"tarefa={pacote.get('tarefa')}; instrucoes={len(pacote.get('instrucoes', []))}")

conf = [n for n, r in resultados if r == "CONFIRMADO"]
print(f"\n{len(conf)} falha(s) confirmada(s); {len(resultados)} itens")
sys.exit(1 if conf else 0)
