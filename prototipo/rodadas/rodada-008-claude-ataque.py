"""Rodada 008 | Claude | Ataque a correcao do E9 (99bd1fc) e ao que ela nao varreu.

Alvo: resultado-muse-rodada-007.json, prototipo/motor.py, prototipo/disputas.py,
prototipo/adaptadores/muse_estado.py, prototipo/diario.py, prototipo/adaptadores/base.py.
Enfrenta as quatro objecoes de prototipo/rodadas/interpelacao-gemini-008.md
(O1 a O4 aqui sao R1, R8, R9, R10) e as hipoteses H1 a H7 de
analise-independente-claude-008.md (Q1 a Q7).

Uso, da raiz, com FUSION_SENTINELA e historico completo do git:
  python3 -I prototipo/rodadas/rodada-008-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha; 0 se nenhum se confirma.
Itens INFORMATIVO sao limites declarados e nao contam como falha.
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
from adaptadores import base, muse_estado  # noqa: E402
import diario as diario_mod  # noqa: E402
import disputas  # noqa: E402
import motor  # noqa: E402

resultados = []
env = dict(os.environ)


def registrar(nome, confirmado, detalhe, informativo=False):
    rotulo = "INFORMATIVO" if informativo else ("CONFIRMADO" if confirmado else "NAO CONFIRMADO")
    resultados.append((nome, rotulo, detalhe))
    print(f"{rotulo} | {nome} | {detalhe}")


def git(*args, **kw):
    return subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, text=True, **kw)


def pasta():
    return Path(tempfile.mkdtemp())


SEMENTE = json.loads((RAIZ / "prototipo/sementes/semente-001-fusion.json").read_text(encoding="utf-8"))


class Real(base.AgenteSimulado):
    """Agente marcado como real, com preco declarado, para o motor julgar o portao final."""
    real = True

    def __init__(self, nome, concorda=True):
        super().__init__(nome)
        self.concorda = concorda
        self.preco_entrada = 1
        self.preco_saida = 1

    def consenso(self, construcao, revisao):
        return {"concorda": self.concorda, "divergencia": "discordo: ha escape reproduzido"}


# Q1 / E10: consenso por veracidade de texto abre o portao final.
saidas = {}
for valor in (False, "false", "nao", "False", "0"):
    agentes = {"claude": Real("claude"), "muse": Real("muse", concorda=valor)}
    r = motor.rodar(SEMENTE, agentes, diario=diario_mod.DiarioRodada(pasta()))
    saidas[repr(valor)] = (r["estado"], r.get("pronto_para_o_dono"))
texto_pronto = [k for k, v in saidas.items() if k != "False" and v[1]]
registrar(
    "Q1 consenso com concorda em texto ('false', 'nao') que declara divergencia vira pronto_para_o_dono (prototipo/motor.py:283)",
    bool(texto_pronto) and not saidas["False"][1],
    f"saidas={saidas}; booleano False bloqueia, texto passa={texto_pronto}. Os adaptadores so fazem setdefault "
    "(prototipo/adaptadores/claude_api.py:136, prototipo/adaptadores/gemini_api.py:115, prototipo/adaptadores/muse_estado.py:83)")

# Q2 / E12: muse_estado apaga o resultado antes de validar a forma.
t = pasta()
agente = muse_estado.AgenteMuseEstado(t)
alvo = t / "resultado-muse-atacar.json"
alvo.write_text("[]", encoding="utf-8")
exc = None
try:
    agente.atacar({})
except BaseException as e:  # noqa: BLE001
    exc = e
registrar(
    "Q2 resultado da Muse em forma errada levanta e o arquivo ja foi apagado (prototipo/adaptadores/muse_estado.py:41-42)",
    exc is not None and not alvo.exists(),
    f"excecao={type(exc).__name__ if exc else None}, arquivo apagado={not alvo.exists()}: a Muse entregou, o motor perdeu, "
    "a proxima execucao pede de novo (invariante 9)")

# Q3 / E11: disputas.py trunca o registro permanente com texto de IA com substituto isolado.
t = pasta()
caminho = t / "disputas.json"
# Migracao de evidencia (19/12/2026): a evidencia citada precisa existir;
# a preparacao cria o arquivo citado e aponta a raiz para a pasta do ataque.
(t / "x.py").write_text("x = 1\n", encoding="utf-8")
reg = disputas.RegistroDisputas(str(caminho), raiz=str(t))
reg.abrir("a", "Gemini", "x.py:1", "ok")
exc = None
try:
    reg.abrir("b", "Gemini", "x.py:2", "texto de IA com \ud800 solto")
except BaseException as e:  # noqa: BLE001
    exc = e
corrompido = False
try:
    json.loads(caminho.read_text(encoding="utf-8", errors="replace"))
except ValueError:
    corrompido = True
registrar(
    "Q3 abrir disputa com texto de IA com '\\ud800' corrompe o registro permanente (prototipo/disputas.py:46-47)",
    exc is not None and corrompido,
    f"excecao={type(exc).__name__ if exc else None}, disputas.json deixou de ser JSON valido={corrompido}; "
    "abertura com 'w' trunca antes de gravar e nao ha normalizacao. Sem chamador no motor: alcance so por chamada direta")

# Q4 / E13: citacao da Muse fora do commit (regra 9).
txt = (RAIZ / "prototipo/rodadas/resultado-muse-rodada-007.json").read_text(encoding="utf-8")
cit = sorted(set(re.findall(r"((?:prototipo|testes|\.github)/[\w./-]+\.(?:py|yml|json)):(\d+)", txt)))
versionados = set(git("ls-files").stdout.split())
fora = [(a, n) for a, n in cit if a not in versionados]
alem = [(a, n) for a, n in cit if a in versionados
        and int(n) > len((RAIZ / a).read_text(encoding="utf-8").splitlines())]
registrar(
    "Q4 citacao do resultado da Muse a arquivo que o commit nao traz (prototipo/rodadas/resultado-muse-rodada-007.json:10)",
    bool(fora or alem),
    f"{len(cit)} citacoes; arquivo fora do controle de versao={fora}; linha alem do arquivo={alem}")

# Q5 informativo: aninhamento patologico depois da chamada.
janela = None
for prof in range(900, 1100, 5):
    corpo = '{"a":' + "[" * prof + "]" * prof + "}"
    try:
        import json as _j
        _j.loads(corpo)
    except RecursionError:
        break
    chamadas = [0]

    def f():
        chamadas[0] += 1
        return base.extrair_json(corpo, "x")
    try:
        diario_mod.DiarioRodada(pasta()).chamada("e", {}, f, papel="claude")
    except RecursionError:
        janela = prof
        break
registrar(
    "Q5 JSON valido muito aninhado levanta RecursionError fora de ErroAdaptador (prototipo/adaptadores/base.py:74,79)",
    False,
    f"primeira profundidade que quebra depois do json.loads aceitar={janela}. Resposta de falha fechada que o motor ja repete por "
    "desenho (ErroAdaptador, prototipo/motor.py:308); forma implausivel em resposta real. Limite declarado, nao escape",
    informativo=True)

# Q6 / O3: tuplas e colisao de chaves.
t = pasta()
exc = None
try:
    v1 = diario_mod.DiarioRodada(t).chamada("e", {}, lambda: {"chave": ("etapa", "\ud83d")}, papel="x")
    v2 = diario_mod.DiarioRodada(t).buscar("e", {}, papel="x")
except BaseException as e:  # noqa: BLE001
    exc = e
registrar(
    "Q6a O3 tupla com substituto isolado vaza para a gravacao do diario (prototipo/diario.py:158)",
    exc is not None,
    f"excecao={type(exc).__name__ if exc else None}; a ramificacao de tupla existe em prototipo/adaptadores/base.py:58 e prototipo/diario.py:67; "
    f"primeira execucao={v1!r}, retomada={v2!r}")
registrar(
    "Q6b tupla volta como tupla na primeira execucao e como lista na retomada (prototipo/diario.py:67-68)",
    False,
    f"{type(v1['chave']).__name__} contra {type(v2['chave']).__name__}; json.loads nunca produz tupla, entao nao vem de adaptador real",
    informativo=True)
colisao = base.extrair_json('{"\\ud800": 1, "\\ud801": 2}', "x")
registrar(
    "Q6c duas chaves com substituto isolado distinto colidem em U+FFFD e uma se perde (prototipo/adaptadores/base.py:51-55)",
    False,
    f"entrada com 2 chaves, saida={colisao}. Perda de dado em resposta que ja era invalida para gravar; limite declarado",
    informativo=True)

# R1 / O1: clone raso.
raso = pasta()
subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{RAIZ}", str(raso / "r")], check=True, capture_output=True)
saidas_raso = {}
for n in ("006", "007"):
    r = subprocess.run([sys.executable, "-I", str(raso / f"r/prototipo/rodadas/rodada-{n}-claude-ataque.py")],
                       cwd=raso / "r", capture_output=True, text=True, env=env)
    saidas_raso[n] = r.returncode
wf = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(encoding="utf-8")
profundidades = re.findall(r"fetch-depth: (\d+)", wf)
registrar(
    "R1 O1: ataques 006 e 007 passam em silencio num clone raso (.github/workflows/claude-ataca.yml:55)",
    any(v == 0 for v in saidas_raso.values()),
    f"saidas no clone raso={saidas_raso} (falha alto, nao passa verde); fetch-depth dos checkouts={profundidades}; "
    "o julgar usa 0 em :55 e o claude-ataca em :109")

# R8 / O4: o registro do fluxo isolado nao acorda nada; o do resultado acorda uma vez.
wf_so = git("diff", "--name-only", "55619d6^", "55619d6").stdout.split()
res_so = git("diff", "--name-only", "99bd1fc^", "99bd1fc").stdout.split()
acorda = lambda arqs: any(re.match(r"^prototipo/rodadas/resultado-muse-.*\.json$", a) for a in arqs)  # noqa: E731
registrar(
    "R8 O4: o registro 55619d6 (so o fluxo) acorda o ciclo ou deixa o diario inconsistente (.github/workflows/claude-ataca.yml:42)",
    acorda(wf_so) or any(a.startswith("prototipo/rodadas/diario") for a in wf_so),
    f"55619d6 toca {wf_so} (atacar=false); 99bd1fc toca resultado={acorda(res_so)} (atacar=true); um acordar so. "
    "A entrega em dois registros contraria 'um unico empurrao' do desenho, mas nao produziu estado julgado a meio")

# R9 / O2: pacote da Muse com texto de fora no caminho real do motor.
class Gemini(Real):
    def interpelar(self, semente, desenho):
        return {"perguntas": ["q"]}


class ClaudeSujo(Real):
    def arquitetar(self, semente):
        return base.normalizar_estrutura({"fatias": ["a \ud800 b"], "interfaces": []})


t = pasta()
exc = None
try:
    motor.rodar(SEMENTE, {"claude": ClaudeSujo("claude"), "muse": muse_estado.AgenteMuseEstado(t)},
                diario=diario_mod.DiarioRodada(t))
except muse_estado.AguardandoMuse:
    pass
except BaseException as e:  # noqa: BLE001
    exc = e
registrar(
    "R9 O2: pacote-muse.json com texto de IA no caminho do motor levanta ao gravar (prototipo/adaptadores/muse_estado.py:46)",
    exc is not None,
    f"excecao={type(exc).__name__ if exc else None}; os dados do pacote passam por chamada() e chegam normalizados. "
    "Chamada direta de _pedir com substituto cru levantaria, mas nenhum chamador do motor faz isso (limite)")

# Q7 / K-claims da Muse: os 6 testes novos quebram no codigo anterior.
base_antiga = pasta()
arq = subprocess.run(["git", "-C", str(RAIZ), "archive", "99bd1fc^", "prototipo", "testes"], capture_output=True)
subprocess.run(["tar", "-x", "-C", str(base_antiga)], input=arq.stdout, check=True)
(base_antiga / "testes/test_normalizacao_e9.py").write_text(
    (RAIZ / "testes/test_normalizacao_e9.py").read_text(encoding="utf-8"), encoding="utf-8")
r = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes", "-p", "test_normalizacao_e9.py"],
                   cwd=base_antiga, capture_output=True, text=True, env=env)
ruim = re.search(r"FAILED \((.*?)\)", r.stderr)
registrar(
    "Q7 os testes novos quebram no codigo anterior, como o resultado afirma (resultado-muse-rodada-007.json:25)",
    r.returncode == 0,
    f"saida={r.returncode}, {ruim.group(1) if ruim else 'sem falha'} (Muse declarou 1 falha e 5 erros)")

# Contagem de testes versionados.
r = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes"],
                   cwd=RAIZ, capture_output=True, text=True, env=env)
ran = re.search(r"Ran (\d+) tests", r.stderr)
registrar(
    "Q8 contagem de testes do resultado da Muse (51) confere com a saida do unittest (resultado-muse-rodada-007.json:25)",
    not ran or int(ran.group(1)) < 51 or r.returncode != 0,
    f"Ran {ran.group(1) if ran else '?'}, saida={r.returncode} (reparo 19/12/2026: a suite cresce a cada rodada; Q8 reprova encolhimento ou suite vermelha, nao crescimento)")

# Regressao: ataques 002 a 007.
reg = {}
for n in ("002", "003", "004", "005", "006", "007"):
    r = subprocess.run([sys.executable, "-I", str(RAIZ / f"prototipo/rodadas/rodada-{n}-claude-ataque.py")],
                       cwd=RAIZ, capture_output=True, text=True, env=env)
    reg[n] = r.returncode
registrar(
    "R regressao: ataques 002 a 007 seguem com saida 0",
    any(v != 0 for v in reg.values()),
    f"saidas={reg}")

confirmados = [r for r in resultados if r[1] == "CONFIRMADO"]
print(f"\nResumo: {len(confirmados)} falha(s) confirmada(s)")
sys.exit(1 if confirmados else 0)
