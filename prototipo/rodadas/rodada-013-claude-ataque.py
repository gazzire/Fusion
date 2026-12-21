"""Rodada 013 | Claude | Reapreciacao: as 5 objecoes da interpelacao 013 do Gemini
contra a construcao inalterada desde a rodada 012 (prototipo/biblioteca.py).

Uso, da raiz, com FUSION_SENTINELA e historico completo do git:
  python3 -I prototipo/rodadas/rodada-013-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha; 0 se nenhum se confirma.
INFORMATIVO nao conta como falha. Ataque que nao consegue medir diz isso (NAO MEDIDO)
e conta como falha do ataque, nunca passa em silencio (regra 18).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "prototipo"))
resultados = []


def registrar(nome, confirmado, detalhe, informativo=False, nao_medido=False):
    if nao_medido:
        rotulo = "NAO MEDIDO"
    elif informativo:
        rotulo = "INFORMATIVO"
    else:
        rotulo = "CONFIRMADO" if confirmado else "NAO CONFIRMADO"
    resultados.append((nome, rotulo))
    print(f"{rotulo} | {nome} | {detalhe}")


import biblioteca as B  # noqa: E402

TRABALHADOR = r"""
import json, sys, time
sys.path.insert(0, sys.argv[1])
import biblioteca as B
caminho, inicio, modo, nome = sys.argv[2], float(sys.argv[3]), sys.argv[4], sys.argv[5]
b = B.Biblioteca(caminho)
while time.time() < inicio:
    pass
try:
    if modo == "emprestar":
        b.emprestar("VID-001", nome, 7)
    else:
        for i in range(int(modo)):
            b.registrar_ficha("VID-002", "Video", "origem-" + nome + "-" + str(i), "MIT")
    print(json.dumps({"r": "ok"}))
except B.ErroBiblioteca as e:
    print(json.dumps({"r": "ErroBiblioteca", "m": str(e)[:80]}))
except BaseException as e:
    print(json.dumps({"r": "CRUA", "t": type(e).__name__, "m": str(e)[:80]}))
"""


def disparar(caminho, modo, n, atraso=4.0):
    inicio = time.time() + atraso
    procs = [
        subprocess.Popen(
            [sys.executable, "-I", "-c", TRABALHADOR, str(RAIZ / "prototipo"),
             caminho, repr(inicio), modo, f"p{i}"],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for i in range(n)
    ]
    saidas = []
    for p in procs:
        out, err = p.communicate(timeout=120)
        try:
            saidas.append(json.loads(out.strip().splitlines()[-1]))
        except Exception:
            saidas.append({"r": "SEM_SAIDA", "m": (err or out)[-80:]})
    return saidas


def nova(tmp, nome="b.json"):
    caminho = os.path.join(tmp, nome)
    b = B.Biblioteca(caminho)
    b.registrar_ficha("VID-001", "Video", "github", "MIT")
    b.registrar_ficha("VID-002", "Video", "youtube", "MIT")
    return caminho, b


def abertos(caminho):
    with open(caminho, encoding="utf-8") as f:
        d = json.load(f)
    return [e for e in d["emprestimos"] if e["codigo"] == "VID-001" and e["devolucao"] is None]


# ------------------------------------------------ M1 (O1 do Gemini 013 = E23 e E24)
# 50 processos reais, mesmo instante, mesma ficha, repetido 3 vezes. Cobre
# prototipo/biblioteca.py:181 (leitura) e prototipo/biblioteca.py:163 (gravacao) sem trava.
dupla, cruas, legais, medidas = 0, 0, 0, 0
amostra = []
for rep in range(3):
    tmp = tempfile.mkdtemp()
    caminho, _ = nova(tmp)
    saidas = disparar(caminho, "emprestar", 50)
    medidas += 1
    oks = sum(1 for s in saidas if s["r"] == "ok")
    c = [s for s in saidas if s["r"] in ("CRUA", "SEM_SAIDA")]
    cruas += len(c)
    legais += sum(1 for s in saidas if s["r"] == "ErroBiblioteca")
    try:
        ab = len(abertos(caminho))
    except Exception as erro:
        ab = f"arquivo ilegivel: {type(erro).__name__}"
    if oks > 1 or (isinstance(ab, int) and ab != 1):
        dupla += 1
    if len(amostra) < 2 and c:
        amostra.append(f"{c[0].get('t')}: {c[0].get('m')}")
    print(f"  rep {rep}: ok={oks} ErroBiblioteca={sum(1 for s in saidas if s['r']=='ErroBiblioteca')} "
          f"cruas={len(c)} emprestimos_abertos_no_disco={ab}")
registrar("M1a dupla concessao com 50 processos reais (O1, E23)", dupla > 0,
          f"{dupla} de {medidas} repeticoes com mais de um ok ou disco sem exatamente um emprestimo; "
          "prototipo/biblioteca.py:181 e prototipo/biblioteca.py:163 sem trava; "
          "a dupla concessao pura e probabilistica, o caso determinista e L1 da rodada 012")
registrar("M1b excecao crua com 50 processos reais (E24)", cruas > 0,
          f"{cruas} processos de {50 * medidas} sairam com excecao crua ou sem saida "
          f"(prototipo/biblioteca.py:169, .tmp de nome fixo); amostra: {amostra}")

# ------------------------------------------------ M2 (O2 do Gemini 013): disco cheio (ENOSPC)
# 2a: open do .tmp falha com OSError 28. 2b: falha no meio de json.dump (escrita parcial).
tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
antes_mem = json.dumps(b.dados, sort_keys=True)
antes_disco = open(caminho, encoding="utf-8").read()
abrir_real = open


def abrir_falho(arquivo, modo="r", *a, **k):
    if str(arquivo).endswith(".tmp") and "w" in modo:
        raise OSError(28, "No space left on device")
    return abrir_real(arquivo, modo, *a, **k)


tipo = None
with mock.patch("builtins.open", abrir_falho):
    try:
        b.emprestar("VID-001", "muse1", 5)
    except B.ErroBiblioteca:
        tipo = "ErroBiblioteca"
    except BaseException as erro:
        tipo = type(erro).__name__
mem_igual = json.dumps(b.dados, sort_keys=True) == antes_mem
disco_igual = open(caminho, encoding="utf-8").read() == antes_disco
sobra_a = [f for f in os.listdir(tmp) if f.endswith(".tmp")]
registrar("M2a memoria e disco apos ENOSPC no open (afirmacao de memoria inconsistente)",
          not mem_igual or not disco_igual,
          f"memoria igual={mem_igual}, disco igual={disco_igual}, tmp restante={sobra_a} "
          "(prototipo/biblioteca.py:173 so troca a memoria depois do replace)")
registrar("M2a' ENOSPC sai como excecao crua (E24)", tipo != "ErroBiblioteca",
          f"tipo que saiu de emprestar: {tipo} (prototipo/biblioteca.py:170, open sem tratamento)")


class MeioArquivo:
    """Arquivo que aceita alguns bytes e depois levanta ENOSPC, como disco que enche no meio."""

    def __init__(self, real):
        self.real, self.n = real, 0

    def write(self, texto):
        self.n += 1
        if self.n > 3:
            raise OSError(28, "No space left on device")
        return self.real.write(texto)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.real.close()
        return False

    def __getattr__(self, nome):
        return getattr(self.real, nome)


def abrir_meio(arquivo, modo="r", *a, **k):
    real = abrir_real(arquivo, modo, *a, **k)
    if str(arquivo).endswith(".tmp") and "w" in modo:
        return MeioArquivo(real)
    return real


tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
antes_mem = json.dumps(b.dados, sort_keys=True)
antes_disco = open(caminho, encoding="utf-8").read()
with mock.patch("builtins.open", abrir_meio):
    try:
        b.emprestar("VID-001", "muse1", 5)
    except BaseException:
        pass
mem_igual = json.dumps(b.dados, sort_keys=True) == antes_mem
disco_igual = open(caminho, encoding="utf-8").read() == antes_disco
sobra = [f for f in os.listdir(tmp) if f.endswith(".tmp")]
registrar("M2b memoria e disco apos ENOSPC no meio da escrita", not mem_igual or not disco_igual,
          f"memoria igual={mem_igual}, disco igual={disco_igual}")
registrar("M2b' .tmp parcial fica para tras apos falha de escrita (E24)", bool(sobra),
          f"temporarios que sobraram: {sobra}; prototipo/biblioteca.py:169 a :172 sem "
          "try/finally que remova o temporario (a objecao pede 'nenhuma versao parcial deixada para tras')")

# ------------------------------------------------ M3 (O3 do Gemini 013): leitura sem trava
# Controle: 1 escritor + leitores (arquivo definitivo so troca por os.replace, atomico).
# Teste: 4 escritores no mesmo .tmp (prototipo/biblioteca.py:169) com historico grande.
def preparar_grande(tmp):
    caminho, b = nova(tmp)
    with open(caminho, encoding="utf-8") as f:
        d = json.load(f)
    d["fichas"]["VID-002"]["historico"] = [
        {"executora": "x", "rodada": 1, "resultado": "funcionou", "aplicacao": "a" * 200,
         "evidencia": "FUSION-DESENHO-OFICIAL.md:1", "instante": "2026-12-19T00:00:00+00:00"}
        for _ in range(1500)
    ]
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(d, f)
    return caminho


LEITOR = r"""
import json, sys, time
sys.path.insert(0, sys.argv[1])
import biblioteca as B
fim = float(sys.argv[3]); ok = ileg = crua = 0
while time.time() < fim:
    try:
        B.Biblioteca(sys.argv[2]); ok += 1
    except B.ErroBiblioteca:
        ileg += 1
    except BaseException:
        crua += 1
print(json.dumps({"ok": ok, "ErroBiblioteca": ileg, "crua": crua}))
"""


def escritores_e_leitores(n_escritores):
    tmp = tempfile.mkdtemp()
    caminho = preparar_grande(tmp)
    fim = time.time() + 12
    leitores = [subprocess.Popen([sys.executable, "-I", "-c", LEITOR, str(RAIZ / "prototipo"),
                                  caminho, repr(fim)], stdout=subprocess.PIPE, text=True)
                for _ in range(2)]
    saidas = disparar(caminho, "25", n_escritores, atraso=1.5)
    lidos = [json.loads(p.communicate(timeout=60)[0].strip().splitlines()[-1]) for p in leitores]
    try:
        with open(caminho, encoding="utf-8") as f:
            json.load(f)
        final = "valido"
    except Exception as erro:
        final = f"INVALIDO ({type(erro).__name__})"
    return saidas, lidos, final


saidas, lidos, final = escritores_e_leitores(1)
ileg = sum(x["ErroBiblioteca"] + x["crua"] for x in lidos)
registrar("M3a leitor ve JSON truncado com 1 escritor (controle, O3 como o Gemini descreve)",
          ileg > 0 or final != "valido",
          f"leituras ok={sum(x['ok'] for x in lidos)}, falhas={ileg}, arquivo final {final}; "
          "o arquivo definitivo so muda por os.replace atomico (prototipo/biblioteca.py:172), "
          "entao a falta de trava de leitura nao produz meio-arquivo")
saidas, lidos, final = escritores_e_leitores(4)
ileg = sum(x["ErroBiblioteca"] + x["crua"] for x in lidos)
leit_cruas = sum(x["crua"] for x in lidos)
cruas_e = [s for s in saidas if s["r"] in ("CRUA", "SEM_SAIDA")]
registrar("M3b leitor ve JSON truncado ou arquivo definitivo corrompido com 4 escritores (E24)",
          ileg > 0 or final != "valido",
          f"leituras ok={sum(x['ok'] for x in lidos)}, falhas de leitura={ileg} (dessas, cruas={leit_cruas}; o resto "
          f"e ErroBiblioteca, ou seja, o leitor rejeitou o JSON truncado como a objecao pede), arquivo final {final}, "
          f"escritores com excecao crua={len(cruas_e)} de {len(saidas)}; causa: .tmp de nome fixo "
          "(prototipo/biblioteca.py:169), nao a falta de trava de leitura")

# ------------------------------------------------ M4 (O4 do Gemini 013): confinamento da evidencia
tmp = tempfile.mkdtemp()
raiz_falsa = os.path.join(tmp, "repo")
os.makedirs(raiz_falsa)
with open(os.path.join(raiz_falsa, "dentro.txt"), "w", encoding="utf-8") as f:
    f.write("linha\n")
alvo_fora = os.path.join(tmp, "fora.txt")
with open(alvo_fora, "w", encoding="utf-8") as f:
    f.write("segredo\n")
os.symlink(alvo_fora, os.path.join(raiz_falsa, "atalho.txt"))
casos = {
    "../fora.txt:1": "travessia ..",
    "../../../../etc/passwd:1": "travessia profunda",
    "/etc/passwd:1": "caminho absoluto",
    "atalho.txt:1": "symlink para fora",
    "sub/../../fora.txt:1": "travessia disfarcada",
}
aceitos, motivos = [], {}
for ev, rotulo in casos.items():
    b = B.Biblioteca(os.path.join(tmp, f"m4-{abs(hash(ev))}.json"), raiz=raiz_falsa)
    b.registrar_ficha("VID-001", "Video")
    b.emprestar("VID-001", "muse1", 1)
    try:
        b.devolver("VID-001", "funcionou", "x", ev)
        aceitos.append(ev)
    except B.ErroBiblioteca as erro:
        motivos[ev] = str(erro)[:60]
antes_da_existencia = all("fora da arvore" in m for m in motivos.values())
registrar("M4 evidencia com travessia, caminho absoluto ou symlink e aceita (O4)", bool(aceitos),
          f"aceitos={aceitos}; recusados={len(motivos)} de {len(casos)}; recusa por confinamento "
          f"antes da checagem de existencia={antes_da_existencia} "
          "(prototipo/biblioteca.py:277 e prototipo/biblioteca.py:278 antes de :280)")
registrar("M4b premissa 'se o parametro de raiz for manipulado externamente'", False,
          "a raiz e argumento do construtor (prototipo/biblioteca.py:135), de quem chama o modulo; "
          "quem controla o construtor ja controla o codigo. Nao e entrada nao confiavel; limite declarado",
          informativo=True)

# ------------------------------------------------ M5 (O5 do Gemini 013): clone limpo, suite inteira
destino = tempfile.mkdtemp()
clone = os.path.join(destino, "limpo")
cl = subprocess.run(["git", "clone", "-q", f"file://{RAIZ}", clone], capture_output=True, text=True)
env = dict(os.environ, FUSION_SENTINELA=str(RAIZ / "sentinela"))
if cl.returncode != 0:
    registrar("M5 clone limpo", False, f"clone falhou: {cl.stderr[-120:]}", nao_medido=True)
else:
    r = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes"],
                       cwd=clone, capture_output=True, text=True, env=env, timeout=300)
    m = re.search(r"Ran (\d+) tests?", r.stderr)
    n = int(m.group(1)) if m else 0
    ok = r.returncode == 0 and n >= 98
    registrar("M5 suite em clone limpo do HEAD (O5, 'todos os 98 sem desculpa de ambiente')", not ok,
              f"clone de file://repo em pasta nova, python -I -m unittest discover -s testes: "
              f"Ran {n} tests, saida {r.returncode}. Unica dependencia externa: FUSION_SENTINELA "
              "apontando para a Sentinela fixada (o CI a faz checkout em ci.yml:31; aqui ela e untracked)")

linha69 = (RAIZ / "testes/test_biblioteca.py").read_text(encoding="utf-8").splitlines()[68]
res011 = json.loads((RAIZ / "prototipo/rodadas/resultado-muse-rodada-011.json").read_text(encoding="utf-8"))
lim = " ".join(res011.get("limites_declarados", []))
cita_git = bool(re.search(r"hist[oó]rico (do )?git|git ausente", lim, re.I))
cita_403 = "403" in lim
registrar("M5b formato da evidencia da objecao 5 (defeito da objecao, nao da construcao)", False,
          f"a citacao 'RESULTADO DA MUSE: limites_declarados' nao e arquivo:linha (regra 2 do desenho); "
          f"testes/test_biblioteca.py:69 contem '{linha69.strip()}', que e a assinatura de um teste e nao "
          f"afirma que a suite rodou; limites_declarados do resultado 011 menciona historico git ausente="
          f"{cita_git} e 403={cita_403}", informativo=True)

confirmados = [n for n, r in resultados if r in ("CONFIRMADO", "NAO MEDIDO")]
print(f"\nResumo: {len(resultados)} itens, {len(confirmados)} confirmados ou nao medidos: {confirmados}")
sys.exit(1 if confirmados else 0)
