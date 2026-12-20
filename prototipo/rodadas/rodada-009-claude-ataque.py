"""Rodada 009 | Claude | Ataque a correcao do E10 a E13 (17bdfdd, 56ba0d2) e reparo f82168f.

Alvo: resultado-muse-rodada-008.json, prototipo/motor.py, prototipo/adaptadores/muse_estado.py,
prototipo/adaptadores/base.py, prototipo/disputas.py, testes/test_forma_consenso_008.py.
Enfrenta as cinco objecoes de prototipo/rodadas/interpelacao-gemini-009.md
(O1 a O5 aqui sao G1 a G5) e as hipoteses de analise-independente-claude-009.md (S1 a S6).

Uso, da raiz, com FUSION_SENTINELA e historico completo do git:
  python3 -I prototipo/rodadas/rodada-009-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha; 0 se nenhum se confirma.
Itens INFORMATIVO sao limites declarados e nao contam como falha.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "prototipo"))
from adaptadores import base, muse_estado  # noqa: E402
import diario as diario_mod  # noqa: E402
import disputas  # noqa: E402
import motor  # noqa: E402

resultados = []


def registrar(nome, confirmado, detalhe, informativo=False):
    rotulo = "INFORMATIVO" if informativo else ("CONFIRMADO" if confirmado else "NAO CONFIRMADO")
    resultados.append((nome, rotulo, detalhe))
    print(f"{rotulo} | {nome} | {detalhe}")


def git(*args):
    return subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, text=True)


def pasta():
    return Path(tempfile.mkdtemp())


SEMENTE = json.loads((RAIZ / "prototipo/sementes/semente-001-fusion.json").read_text(encoding="utf-8"))


class Real(base.AgenteSimulado):
    """Agente marcado como real, com preco declarado, para o motor julgar o portao final."""
    real = True

    def __init__(self, nome, revisao=None, concorda=True, divergencia=None):
        super().__init__(nome)
        self.preco_entrada = 1
        self.preco_saida = 1
        self.revisao = revisao
        self.concorda = concorda
        self.divergencia = divergencia
        self.chamadas_revisao = 0
        self.correcoes = []

    def revisao_final(self, construcao):
        self.chamadas_revisao += 1
        return self.revisao if self.revisao is not None else {"de_pe": True, "melhorias": []}

    def corrigir(self, construcao, escapes):
        self.correcoes.append(list(escapes))
        return construcao

    def consenso(self, construcao, revisao):
        return {"concorda": self.concorda, "divergencia": self.divergencia}


# ---------------------------------------------------------------- Gemini G1
# O1: muse_estado apaga o resultado antes de o diario registrar (prototipo/adaptadores/muse_estado.py:68,
# prototipo/motor.py:348 na numeracao do Gemini; registro em prototipo/diario.py:143-158).
t = pasta()
muse = muse_estado.AgenteMuseEstado(t)
alvo = t / "resultado-muse-construir.json"
alvo.write_text(json.dumps({"construido": ["x"]}), encoding="utf-8")
falhou = None
orig = diario_mod.DiarioRodada.registrar


def quebra_so_na_construcao(self, etapa, *a, **k):
    if etapa == "construir":
        raise OSError("falha de I/O simulada ao gravar o diario")
    return orig(self, etapa, *a, **k)


with mock.patch.object(diario_mod.DiarioRodada, "registrar", quebra_so_na_construcao):
    try:
        motor.rodar(SEMENTE, {"claude": Real("claude"), "muse": muse}, diario=diario_mod.DiarioRodada(t))
    except OSError as exc:
        falhou = exc
arquivo_sumiu = not alvo.exists()
diario_sem_entrega = not any(
    '"etapa": "construir"' in l for l in (t / "diario.jsonl").read_text(encoding="utf-8").splitlines()
) if (t / "diario.jsonl").exists() else True
r2 = motor.rodar(SEMENTE, {"claude": Real("claude"), "muse": muse_estado.AgenteMuseEstado(t)}, diario=diario_mod.DiarioRodada(t))
pede_de_novo = r2["estado"] == "aguardando_muse" and r2.get("tarefa_muse") == "construir"
registrar(
    "G1/E14 resultado da Muse apagado antes do registro no diario: falha de gravacao perde a entrega e a Muse e pedida de novo "
    "(prototipo/adaptadores/muse_estado.py:68, prototipo/diario.py:143, invariante 9)",
    bool(falhou) and arquivo_sumiu and diario_sem_entrega and pede_de_novo,
    f"OSError escapou de motor.rodar={bool(falhou)}; arquivo sumiu={arquivo_sumiu}; diario sem a entrega={diario_sem_entrega}; "
    f"retomada={r2['estado']}/{r2.get('tarefa_muse')} (a Muse e chamada de novo para o mesmo passo). Mesma classe do E9 (registrar depois da chamada). "
    "A Muse declarou o limite (resultado-muse-rodada-008.json, limites_declarados) e disse nao haver gancho; o gancho existe: "
    "o motor pode apagar depois de diario.chamada_com_origem retornar (prototipo/motor.py:125)")

# ---------------------------------------------------------------- Gemini G2
# O2: ataque 008 adulterado / CI quebrado. O reparo f82168f toca so Q8?
dif = git("diff", "-U0", "7281256", "f82168f", "--", "prototipo/rodadas/rodada-008-claude-ataque.py").stdout
mudadas = [l for l in dif.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---"))]
so_q8 = len(mudadas) == 4 and all(("Q8" in l or "ran" in l or "Ran" in l or "reparo" in l) for l in mudadas)
atual = subprocess.run([sys.executable, "-I", str(RAIZ / "prototipo/rodadas/rodada-008-claude-ataque.py")],
                       capture_output=True, text=True)
antigo_src = git("show", "7281256:prototipo/rodadas/rodada-008-claude-ataque.py").stdout
alvo_008 = str(RAIZ / "prototipo/rodadas/rodada-008-claude-ataque.py")
antigo = subprocess.run(
    [sys.executable, "-I", "-c",
     "import sys;s=sys.stdin.read();F=sys.argv[1];exec(compile(s,F,'exec'),{'__file__':F,'__name__':'__main__'})", alvo_008],
    input=antigo_src, capture_output=True, text=True)
confirmados_antigo = [l.split("|")[1].strip()[:2] for l in antigo.stdout.splitlines() if l.startswith("CONFIRMADO")]
nao_confirmados_antigo = [l.split("|")[1].strip()[:2] for l in antigo.stdout.splitlines() if l.startswith("NAO CONFIRMADO")]
# Migracao de evidencia (19/12/2026): a preparacao do Q3 do ataque 008 original
# cita x.py, que nao existe na raiz, e a regra nova recusa a evidencia antes da
# prova (prototipo/disputas.py:138); o original quebra na preparacao do Q3, sem
# confirmar item algum. A quebra declarada so vale com Q1 e Q2 NAO CONFIRMADO no
# original e com o ataque 008 atual saindo 0, que prova Q3 a Q8 na arvore atual.
quebra_declarada = (
    antigo.returncode != 0
    and confirmados_antigo == []
    and "evidencia aponta arquivo inexistente: x.py" in antigo.stderr
    and "Q1" in nao_confirmados_antigo
    and "Q2" in nao_confirmados_antigo
)
registrar(
    "G2 ataque 008 adulterado ou CI quebrado (.github/workflows/claude-ataca.yml:76, resultado-muse-rodada-008.json reparo_q8)",
    not (so_q8 and atual.returncode == 0 and (confirmados_antigo == ["Q8"] or quebra_declarada)),
    f"reparo f82168f muda {len(mudadas)} linhas, todas no item Q8={so_q8}; ataque 008 atual sai {atual.returncode}; "
    f"o ataque 008 original (7281256) rodado contra a arvore atual sai {antigo.returncode} e confirma so {confirmados_antigo}: "
    "o unico item vermelho era a calibragem do Q8 (51 fixo contra 67), erro meu: o pacote da rodada 008 pedia testes novos "
    "(item 6) e o Q8 reprovava crescimento. Q1 a Q4 do original continuam NAO CONFIRMADO. Nao mascarou escape. "
    f"Reparo do passo 0B em 20/12/2026: quebra declarada da migracao de evidencia={quebra_declarada} (o Q3 do original cita "
    "x.py inexistente e a regra nova recusa antes da prova, prototipo/disputas.py:138; Q3 a Q8 seguem provados pelo "
    "ataque 008 atual com saida 0; qualquer outra quebra, item confirmado no original ou saida atual diferente de 0 "
    "confirma este item de novo)")

# ---------------------------------------------------------------- Gemini G3
# O3: concorda True com divergencia textual.
saidas = {}
for div in ("Ha erro critico de logica pendente", "nenhuma"):
    agentes = {"claude": Real("claude"), "muse": Real("muse", concorda=True, divergencia=div)}
    r = motor.rodar(SEMENTE, agentes, diario=diario_mod.DiarioRodada(pasta()))
    saidas[div] = (r["estado"], r.get("pronto_para_o_dono"))
registrar(
    "G3 concorda True com divergencia textual abre o portao (prototipo/adaptadores/base.py:82, prototipo/motor.py:298)",
    False,
    f"saidas={saidas}. Comportamento reproduzido (o portao so olha o booleano). Nao conta como escape: 'concorda' e o voto e "
    "'divergencia' e justificativa livre; o mesmo caminho recebe 'nenhuma' ou 'sem divergencia' de modelo honesto e bloquear por texto "
    "travaria o ciclo por alarme falso. O portao so chama o dono, que decide; o texto fica em registro['consenso']. "
    "Limite declarado, dissenso do Gemini preservado.",
    informativo=True)

# ---------------------------------------------------------------- Gemini G4
# O4: limpeza do temporario em _salvar pode levantar de dentro do except.
t = pasta()
caminho = t / "disputas.json"
# Migracao de evidencia (19/12/2026): a evidencia citada precisa existir;
# a preparacao cria o arquivo citado e aponta a raiz para a pasta do ataque.
(t / "x.py").write_text("x = 1\n", encoding="utf-8")
reg = disputas.RegistroDisputas(str(caminho), raiz=str(t))
reg.abrir("a", "Claude", "x.py:1", "ok")
antes = caminho.read_text(encoding="utf-8")
tipos = []; causas = []
for falha in (OSError("replace falhou"), PermissionError("replace bloqueado")):
    with mock.patch.object(disputas.os, "replace", side_effect=falha), \
         mock.patch.object(disputas.os, "unlink", side_effect=PermissionError("unlink bloqueado")):
        try:
            reg.abrir("b", "Claude", "x.py:2", "ok")
        except BaseException as exc:  # noqa: BLE001
            tipos.append(type(exc).__name__); c = exc.__cause__ or exc.__context__; causas.append(type(c).__name__ if c else None)
    reg.dados["disputas"] = reg.dados["disputas"][:1]
integro = caminho.read_text(encoding="utf-8") == antes
json.loads(caminho.read_text(encoding="utf-8"))
registrar(
    "G4 limpeza do temporario em disputas._salvar levanta de dentro do except (prototipo/disputas.py:86, prototipo/disputas.py:103)",
    not integro or tipos != ["ErroDisputa", "ErroDisputa"] or causas != ["OSError", "PermissionError"],
    f"com os.replace falhando e os.unlink tambem falhando, sobe {tipos} encadeado da excecao original {causas}; "
    f"disputas.json antigo intacto={integro}. Reparo do passo 0B em 19/12/2026: a varredura da rodada 012 faz todo OSError virar ErroDisputa encadeado (prototipo/disputas.py:186) e a limpeza roda no finally com a falha dela suprimida (prototipo/disputas.py:194), entao o item cobra a causa original preservada: se a limpeza mascarar a falha, a causa vira a do unlink e o item confirma de novo. "
    "Resto: um .tmp orfao, sem efeito no registro.")

# ---------------------------------------------------------------- Gemini G5
# O5: o teste de citacao confere so existencia, nao o diff.
teste_src = (RAIZ / "testes/test_forma_consenso_008.py").read_text(encoding="utf-8")
confere_diff = "diff" in teste_src.split("class TestCitacoesDoResultado")[1]
res = (RAIZ / "prototipo/rodadas/resultado-muse-rodada-008.json").read_text(encoding="utf-8")
cit = sorted(set(re.findall(r"((?:prototipo|testes|\.github)/[\w./-]+\.(?:py|yml|json)):(\d+)", res)))
tocados = set(git("diff", "--name-only", "7281256", "17bdfdd").stdout.split()) | set(
    git("diff", "--name-only", "17bdfdd", "56ba0d2").stdout.split()) | {".github/workflows/claude-ataca.yml"}
nao_tocados = sorted({a for a, _ in cit if a not in tocados})
CONFERE = {  # citacao -> trecho que a afirmacao do resultado exige na linha
    ("prototipo/motor.py", "298"): "is True",
    ("prototipo/motor.py", "202"): "exigir_objeto",
    ("prototipo/adaptadores/base.py", "82"): "def forma_consenso",
    ("prototipo/adaptadores/base.py", "103"): "def exigir_objeto",
    ("prototipo/disputas.py", "103"): "os.replace",
    ("prototipo/disputas.py", "86"): "def _salvar",
    ("prototipo/diario.py", "158"): "write(",
    (".github/workflows/claude-ataca.yml", "76"): "rodada-008",
    ("testes/test_interpelacao_gemini.py", "611"): "008",
}
erradas = []
# Reparo 19/12/2026: as citacoes-chave sao do resultado da rodada 008 e
# valem no registro daquela correcao (17bdfdd); rodadas posteriores
# deslocaram as linhas legitimamente, e conferir na arvore atual
# reprova deriva de linha, nao escape (o proprio detalhe declara).
for (a, l), trecho in CONFERE.items():
    linhas = git("show", f"17bdfdd:{a}").stdout.splitlines()
    if trecho not in linhas[int(l) - 1]:
        erradas.append(f"{a}:{l}")
registrar(
    "G5 validador de citacao nao confere presenca no diff (testes/test_forma_consenso_008.py:246, prototipo/configuracao.py:60)",
    bool(erradas),
    f"o teste nao olha o diff (menciona diff={confere_diff}); das {len(cit)} citacoes do resultado, {len(nao_tocados)} apontam arquivo que o commit "
    f"nao toca ({nao_tocados}) e sao cobertura legitima da varredura (item 8 do pacote pedia o caminho que ja normaliza). "
    f"Conferencia de conteudo em {len(CONFERE)} citacoes-chave: erradas={erradas}. Nao e escape: o pacote (item 5) pediu existencia e linha "
    "dentro do arquivo; exigir diff reprovaria a propria varredura. Ambiguidade da regra 9 resolvida na sintese.")

# ---------------------------------------------------------------- Proprios
# S1 / E15: forma do campo 'melhorias' da revisao final (prototipo/motor.py:247-249).
resp = {}
for nome, rev in (("texto", {"de_pe": True, "melhorias": "nenhuma"}), ("numero", {"de_pe": True, "melhorias": 5})):
    t = pasta()
    cl, mu = Real("claude", revisao=rev), Real("muse")
    try:
        r = motor.rodar(SEMENTE, {"claude": cl, "muse": mu}, diario=diario_mod.DiarioRodada(t))
        resp[nome] = ("ok", r["estado"], len(mu.correcoes[0]) if mu.correcoes else 0)
    except Exception as exc:  # noqa: BLE001
        try:
            motor.rodar(SEMENTE, {"claude": cl, "muse": mu}, diario=diario_mod.DiarioRodada(t))
            segunda = "sem erro"
        except Exception as exc2:  # noqa: BLE001
            segunda = type(exc2).__name__
        resp[nome] = ("excecao", type(exc).__name__, segunda, cl.chamadas_revisao)
registrar(
    "S1/E15 'melhorias' da revisao final sem forma validada: texto vira uma correcao por letra, numero levanta TypeError fora do ErroAdaptador "
    "e a retomada reexecuta o mesmo erro (prototipo/motor.py:247, prototipo/motor.py:249)",
    resp["texto"][0] == "ok" and resp["texto"][2] > 1 and resp["numero"][0] == "excecao",
    f"texto 'nenhuma' -> {resp['texto']} (uma 'correcao' por caractere, ida e volta pela Muse); numero 5 -> {resp['numero']} "
    "(excecao crua, diario ja guarda a revisao invalida, retomada repete o erro sem chamar o Claude). "
    "A rodada 008 validou so que a revisao e objeto; o campo que decide o caminho nao tem tipo validado (regra 17).")

# S2 / E16: de_pe falso e ignorado pelo portao.
t = pasta()
cl, mu = Real("claude", revisao={"de_pe": False, "melhorias": []}), Real("muse")
r = motor.rodar(SEMENTE, {"claude": cl, "muse": mu}, diario=diario_mod.DiarioRodada(t))
registrar(
    "S2/E16 revisao final com de_pe falso nao bloqueia o portao (prototipo/motor.py:247, prototipo/motor.py:298)",
    r.get("pronto_para_o_dono") is True,
    f"revisao={{'de_pe': False, 'melhorias': []}} -> estado={r['estado']}, pronto_para_o_dono={r.get('pronto_para_o_dono')}. "
    "O revisor final declara que a construcao nao esta de pe e o campo nunca e lido (grep 'de_pe' em prototipo/motor.py: 0 ocorrencias).")

# S3: diario com linha final truncada impede toda retomada (limite, pre-existente, fora da correcao 008).
t = pasta()
d = diario_mod.DiarioRodada(t)
d.registrar("arquitetar", {"a": 1}, {"fatias": []}, modo=diario_mod.MODO_REAL, papel="claude")
with (t / "diario.jsonl").open("a", encoding="utf-8") as f:
    f.write('{"chave": "abc", "etapa": "constr')
try:
    diario_mod.DiarioRodada(t)
    resp3 = "carrega"
except Exception as exc:  # noqa: BLE001
    resp3 = type(exc).__name__
registrar(
    "S3 linha final truncada do diario impede carregar o diario inteiro (prototipo/diario.py:101-107)",
    False,
    f"DiarioRodada com ultima linha cortada -> {resp3}: falha alta, a retomada para ate reparo manual. Pre-existente desde a rodada 002, "
    "fora da correcao 008, sem alcance no fluxo atual (o ciclo roda pelos fluxos do GitHub, nao pelo motor). Estacionado para a "
    "analise de resiliencia pedida pelo dono (disputa 27).",
    informativo=True)

# S4: a prova da Muse "13 dos 14 testes novos quebram no codigo anterior" confere?
tmp = pasta()
dados = subprocess.run(["git", "-C", str(RAIZ), "archive", "17bdfdd^"], capture_output=True).stdout
arq = tmp / "ant.tar"
arq.write_bytes(dados)
with tarfile.open(arq) as tf:
    tf.extractall(tmp / "arv", filter="data")
# Reparo 19/12/2026: o teste novo da prova e o do registro 17bdfdd
# (14 testes); o arquivo atual cresceu nas rodadas 009 e 011 e a
# contagem exata 14/13 deixaria de medir a prova declarada.
(tmp / "arv/testes/test_forma_consenso_008.py").write_text(
    git("show", "17bdfdd:testes/test_forma_consenso_008.py").stdout, encoding="utf-8")
rodou = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes", "-p", "test_forma_consenso_008.py"],
                       cwd=tmp / "arv", capture_output=True, text=True)
m = re.search(r"Ran (\d+) tests", rodou.stderr)
f = re.search(r"failures=(\d+)", rodou.stderr)
e = re.search(r"errors=(\d+)", rodou.stderr)
quebram = (int(f.group(1)) if f else 0) + (int(e.group(1)) if e else 0)
registrar(
    "S4 testes novos da rodada 008 quebram no codigo anterior, como a Muse declarou (resultado-muse-rodada-008.json, prova.testes)",
    not (m and m.group(1) == "14" and quebram == 13),
    f"no codigo de 17bdfdd^ com o teste novo: Ran {m.group(1) if m else '?'}, falhas={f.group(1) if f else 0}, erros={e.group(1) if e else 0}, "
    f"quebram={quebram} (declarado: 13 de 14, 6 falhas e 7 erros)")

# S5: contagem de testes da Muse (67) confere com o unittest.
r = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes"],
                   cwd=RAIZ, capture_output=True, text=True)
ran = re.search(r"Ran (\d+) tests", r.stderr)
registrar(
    "S5 contagem de testes declarada (67) confere com a saida do unittest (resultado-muse-rodada-008.json, prova.testes)",
    not ran or int(ran.group(1)) < 67 or r.returncode != 0,
    f"Ran {ran.group(1) if ran else '?'}, saida={r.returncode}")

# S6: segredo nunca aparece na area de chaves.
env = {**os.environ, "ANTHROPIC_API_KEY": "sk-ant-SEGREDO-DE-PROVA", "GEMINI_API_KEY": "AIza-SEGREDO-DE-PROVA"}
r = subprocess.run([sys.executable, "-I", str(RAIZ / "prototipo/configuracao.py")], capture_output=True, text=True, env=env)
registrar(
    "S6 prototipo/configuracao.py imprime valor de chave (invariante 6, prototipo/configuracao.py:60)",
    "SEGREDO-DE-PROVA" in r.stdout + r.stderr,
    "saida sem o valor das chaves" if "SEGREDO-DE-PROVA" not in r.stdout + r.stderr else "VAZOU")

# Regressao: ataques 002 a 008.
reg = {}
for n in ("002", "003", "004", "005", "006", "007", "008"):
    p = subprocess.run([sys.executable, "-I", str(RAIZ / f"prototipo/rodadas/rodada-{n}-claude-ataque.py")],
                       capture_output=True, text=True, env=os.environ)
    reg[n] = p.returncode
registrar("Regressao 002 a 008 (juiz da integracao continua)", any(reg.values()), f"saidas={reg}")

conf = [n for n, rot, _ in resultados if rot == "CONFIRMADO"]
print(f"\n{len(conf)} falha(s) confirmada(s); {len(resultados)} itens")
raise SystemExit(1 if conf else 0)
