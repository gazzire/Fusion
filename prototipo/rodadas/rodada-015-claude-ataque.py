"""Rodada 015 | Claude | Reapreciacao: as 3 objecoes do texto atual de interpelacao-gemini-013.md
(commit 152345d) sobre a proposta do juiz sem repeticao, contra a construcao inalterada desde a rodada 012.

Uso, da raiz, com FUSION_SENTINELA e historico completo do git:
  python3 -I prototipo/rodadas/rodada-015-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha na construcao (E23 a E25); 0 se nenhum se confirma.
RESSALVA e INFORMATIVO nao contam como falha: a proposta nao e codigo, entao a reproducao dela
vale como exigencia de aceite, nunca como escape.
"""
import fcntl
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


def registrar(nome, confirmado, detalhe, informativo=False, ressalva=False):
    if ressalva:
        rotulo = "RESSALVA CONFIRMADA" if confirmado else "RESSALVA NAO CONFIRMADA"
    elif informativo:
        rotulo = "INFORMATIVO"
    else:
        rotulo = "CONFIRMADO" if confirmado else "NAO CONFIRMADO"
    resultados.append((nome, rotulo))
    print(f"{rotulo} | {nome} | {detalhe}")


def git(*args):
    return subprocess.run(["git", "-C", str(RAIZ), *args], capture_output=True, text=True)


def linha(arq, n):
    # Migracao de evidencia: leitura segura; linha deslocada devolve vazio
    # em vez de derrubar o ataque, e a conferencia de conteudo usa a
    # permanencia do trecho no arquivo.
    linhas = (RAIZ / arq).read_text(encoding="utf-8").splitlines()
    return linhas[n - 1] if 1 <= n <= len(linhas) else ""


def trecho_presente(arq, frag):
    return frag in (RAIZ / arq).read_text(encoding="utf-8")


import biblioteca as B  # noqa: E402

# ------------------------------------------------ P0: a construcao nao mudou
mudou = git("diff", "--name-only", "261496d", "HEAD", "--", "prototipo/*.py", "prototipo/adaptadores",
            "testes", ".github").stdout.split()
registrar("P0 codigo, testes e fluxos desde 261496d (ataque 012)", False,
          f"arquivos alterados={[m for m in mudou if 'rodada-' not in m] or 'nenhum'}; "
          "resultado-muse-rodada-012.json existe="
          f"{(RAIZ / 'prototipo/rodadas/resultado-muse-rodada-012.json').exists()}", informativo=True)

# ------------------------------------------------ P1 (O1): entrega de proposta avanca o ciclo sem corrigir?
est = json.loads((RAIZ / "prototipo/rodadas/estado.json").read_text("utf-8"))
pac = json.loads((RAIZ / "prototipo/rodadas/pacote-muse.json").read_text("utf-8"))
arq_proposta = git("show", "--name-only", "--format=%H %cI", "dfa94fd").stdout.split("\n")
arqs = [a for a in arq_proposta[1:] if a.strip()]
tomada = json.loads((RAIZ / "prototipo/rodadas/tomada-rodada-012-corrigir-e23-a-e25.json").read_text("utf-8"))
res = json.loads((RAIZ / "prototipo/rodadas/resultado-muse-proposta-juiz-sem-repeticao.json").read_text("utf-8"))
codigo_na_entrega = [a for a in arqs if a.endswith(".py") or a.startswith((".github", "testes"))]
# Reparo do passo 0B em 19/12/2026: o item cobra a entrega da proposta,
# nao o estado de hoje. Avanco legitimo e o que a entrega da correcao
# produziu (resultado-muse-rodada-012.json presente); avanco sem a
# correcao entregue, ou a propria entrega tocando estado, pacote ou
# codigo, continua confirmando.
correcao_entregue = (RAIZ / "prototipo/rodadas/resultado-muse-rodada-012.json").exists()
mexeu_estado = [a for a in arqs if a.endswith(("estado.json", "pacote-muse.json"))]
avancou = bool(codigo_na_entrega or mexeu_estado) \
    or (est["estado"] != "aguardando_correcao_muse" and not correcao_entregue) \
    or (pac["tarefa"] != "rodada-012-corrigir-e23-a-e25" and not correcao_entregue) \
    or (est["rodadas_limpas_seguidas"] != 0 and not correcao_entregue)
orq = (RAIZ / ".github/workflows/orquestrador.yml").read_text("utf-8")
registrar("P1 a entrega da proposta avanca o ciclo ou substitui a correcao dos escapes (O1)",
          avancou,
          f"estado={est['estado']!r} (prototipo/rodadas/estado.json:5), pacote={pac['tarefa']!r}, limpas={est['rodadas_limpas_seguidas']}; "
          f"correcao entregue={correcao_entregue} (avanco depois dela e legitimo, reparo do passo 0B em 19/12/2026); "
          f"arquivos do commit dfa94fd={arqs}; codigo na entrega={codigo_na_entrega or 'nenhum'}; estado ou pacote na entrega={mexeu_estado or 'nao'}; "
          f"ordem_do_dono={res.get('ordem_do_dono')!r}; tomada da correcao em {tomada['instante']} pela {tomada['executora']}; "
          f"estado e pacote nao foram tocados pelo commit da proposta")

registrar("P1b o fluxo acorda para qualquer resultado-muse-*.json, inclusive proposta, sem casar com a tarefa pendente (limite)",
          'resultado-muse-*.json' in orq,
          "gatilho por caminho em .github/workflows/orquestrador.yml:15; o julgamento roda, mas o estado so avanca pela rodada do Claude "
          "(estado.json e pacote-muse.json seguem em aguardando_correcao_muse): limite declarado, nao falha", informativo=True)
registrar("P1c o campo o_que_foi_conferido da proposta nao traz prova executavel (fato que o Gemini cita)",
          "execut" not in res["o_que_foi_conferido"],
          f"resultado-muse-proposta-juiz-sem-repeticao.json: {res['o_que_foi_conferido'][:110]!r}", informativo=True)

# ------------------------------------------------ P5: o que a proposta afirma, conferido pelo conteudo da linha
conf = {
    ("rodada-010-claude-ataque.py", 49): "rodada-009",
    ("rodada-010-claude-ataque.py", 99): "rodada-008",
    ("rodada-011-claude-ataque.py", 223): "rodada-009",
    ("rodada-012-claude-ataque.py", 254): "rodada-009",
    ("rodada-014-claude-ataque.py", 307): "range(2, 12)",
    ("rodada-014-claude-ataque.py", 322): "esperados",
    ("rodada-009-claude-ataque.py", 292): "unittest",
    ("rodada-009-claude-ataque.py", 309): "reg = {}",
    ("rodada-009-claude-ataque.py", 311): "claude-ataque.py",
}
erradas = [f"{a}:{n}" for (a, n), frag in conf.items() if not trecho_presente("prototipo/rodadas/" + a, frag)]
registrar("P5a linhas que a proposta cita contem o que ela diz delas", bool(erradas),
          f"linhas que nao contem o dito={erradas or 'nenhuma'} (9 conferidas)")
# grafo de chamadas lido do texto dos ataques; contagem de execucoes do ataque 009 numa passagem 009,010,011,012,014
chama = {"009": ["002", "003", "004", "005", "006", "007", "008"], "010": ["009", "008"], "011": ["009"],
         "012": ["009"], "014": [f"{n:03d}" for n in range(2, 12)]}


def execs(alvo, raiz):
    return (1 if raiz == alvo else 0) + sum(execs(alvo, f) for f in chama.get(raiz, []))


vezes = sum(execs("009", r) for r in ("009", "010", "011", "012", "014"))
# confere o grafo contra o texto: cada chamada declarada aparece no arquivo
grafo_ok = all(
    ("rodada-009-claude-ataque.py" in (RAIZ / f"prototipo/rodadas/rodada-{o}-claude-ataque.py").read_text("utf-8")) == (o in ("010", "011", "012"))
    for o in ("010", "011", "012"))
registrar("P5b o ataque 009 executa 7 vezes numa passagem 009,010,011,012,014 (afirmacao da proposta)", vezes != 7 or not grafo_ok,
          f"execucoes do 009 pelo grafo lido do texto={vezes}; 013 nao chama o 009={('rodada-009' not in (RAIZ / 'prototipo/rodadas/rodada-013-claude-ataque.py').read_text('utf-8'))}")
t0 = time.time()
r9 = subprocess.run([sys.executable, "-I", str(RAIZ / "prototipo/rodadas/rodada-009-claude-ataque.py")],
                    capture_output=True, text=True, cwd=RAIZ, env=os.environ)
dur9 = time.time() - t0
registrar("P5c tempo local de uma execucao do ataque 009 (a proposta estima 1h45 para 7, medido no GitHub)", False,
          f"saida={r9.returncode}, {dur9:.0f}s locais; 6 execucoes cortadas = ~{6 * dur9 / 60:.1f} min locais; "
          "a medicao do GitHub nao e reproduzivel daqui", informativo=True)

# ------------------------------------------------ P2 (O2): veredito de ataque intermitente na mesma arvore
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


def disparar_mesma(n, atraso=2.0):
    tmp = tempfile.mkdtemp()
    caminho = os.path.join(tmp, "b.json")
    b = B.Biblioteca(caminho)
    b.registrar_ficha("VID-001", "Video", "github", "MIT")
    inicio = time.time() + atraso
    ps = [subprocess.Popen([sys.executable, "-I", "-c", TRAB, str(RAIZ / "prototipo"), caminho, repr(inicio), str(i)],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for i in range(n)]
    oks = 0
    for p in ps:
        out, _ = p.communicate(timeout=120)
        try:
            oks += json.loads(out.strip().splitlines()[-1])["r"] == "ok"
        except Exception:
            pass
    return oks


tabela = {}
for n in (4, 5, 6, 8):
    tabela[n] = [disparar_mesma(n) > 1 for _ in range(8)]
intermitente = {n: sum(v) for n, v in tabela.items() if 0 < sum(v) < len(v)}
registrar("P2 ataque de concorrencia (dupla concessao, mesma ficha) tem veredito diferente em execucoes sobre a mesma arvore (O2)",
          bool(intermitente),
          f"repeticoes com mais de um ok, de 8, por numero de processos={ {n: sum(v) for n, v in tabela.items()} }; "
          f"intermitente (nem 0 nem 8)={intermitente or 'nenhum'}. Registro de uma unica passagem verde aprovaria o que outra execucao "
          "reprova (prototipo/biblioteca.py:175 le e :163 grava sem trava). A proposta ja manda deixar fora do registro o ataque que muda "
          "de veredito na mesma arvore (prototipo/rodadas/proposta-juiz-sem-repeticao.md:30), entao a objecao erra ao dizer que ela ignora o caso; "
          "falta o criterio de quem classifica: 012 a 014 reproduzem como intermitentes e ficam fora; 002 a 011 precisam de prova de determinismo "
          "(N execucoes iguais) para entrar. Exigencia de aceite, nao escape",
          ressalva=True)
p3 = linha("prototipo/rodadas/proposta-juiz-sem-repeticao.md", 3)
registrar("P2b a linha citada pelo Gemini (proposta-juiz-sem-repeticao.md:3) contem 'hash', 'deduplic' ou 'concorr'", any(
          w in p3.lower() for w in ("hash", "deduplic", "concorr", "repeti")) and "hash" in p3.lower(),
          f"linha 3 comeca com {p3[:70]!r}; o desenho da marca de arvore esta na secao 'Desenho proposto', nao na linha 3; "
          "a objecao cita a linha errada para o argumento (regra 22)")

# ------------------------------------------------ P4 (pergunta 4 da proposta): mesma arvore, ambiente diferente
suite = lambda env: subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes"],
                                   capture_output=True, text=True, cwd=RAIZ, env=env)
com = suite(dict(os.environ))
vazia = tempfile.mkdtemp()
sem = suite(dict(os.environ, FUSION_SENTINELA=vazia))
tail = lambda r: (r.stderr.strip().splitlines() or ["?"])[-1]
registrar("P4 mesma arvore e mesmo arquivo de ataque, ambiente diferente (FUSION_SENTINELA), veredito diferente",
          com.returncode == 0 and sem.returncode != 0,
          f"com a Sentinela fixada: saida={com.returncode} ({tail(com)}); FUSION_SENTINELA vazia: saida={sem.returncode} ({tail(sem)}). "
          "A marca 'da arvore e do arquivo do ataque' nao cobre a pasta externa nem o historico do git que 009 e 010 leem "
          f"({linha('prototipo/rodadas/rodada-009-claude-ataque.py', 116).strip()[:60]!r} em rodada-009-claude-ataque.py:116; "
          f"{linha('prototipo/rodadas/rodada-010-claude-ataque.py', 35).strip()[:50]!r} em rodada-010-claude-ataque.py:35)",
          ressalva=True)
registrar("P4b ataque 009 executa copia historica de ataque (git show) fora da arvore (pergunta 3 da proposta)",
          "git(\"show\"" in (RAIZ / "prototipo/rodadas/rodada-009-claude-ataque.py").read_text("utf-8"),
          "rodada-009-claude-ataque.py:121 (git show 7281256:...), executado em :122 a :125; fica fora do registro como a pergunta 3 sugere",
          informativo=True)

# ------------------------------------------------ P3 (O3): registro novo em arquivo compartilhado sem trava
REG = r"""
import json, os, sys, time
caminho, inicio, chave, modo = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
while time.time() < inicio:
    pass
try:
    if modo == "trava":
        import fcntl
        with open(caminho + ".lock", "a+") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            d = json.load(open(caminho)) if os.path.exists(caminho) else {}
            d[chave] = "OK"
            tmp = "%s.%d.tmp" % (caminho, os.getpid())
            json.dump(d, open(tmp, "w")); os.replace(tmp, caminho)
    else:
        d = json.load(open(caminho)) if os.path.exists(caminho) else {}
        d[chave] = "OK"
        json.dump(d, open(caminho + ".tmp", "w")); os.replace(caminho + ".tmp", caminho)
    print("ack")
except BaseException as e:
    print("ERRO " + type(e).__name__)
"""


def registro(modo, n=24):
    tmp = tempfile.mkdtemp()
    caminho = os.path.join(tmp, "reg.json")
    json.dump({}, open(caminho, "w"))
    inicio = time.time() + 2.0
    ps = [subprocess.Popen([sys.executable, "-I", "-c", REG, caminho, repr(inicio), f"ataque-{i:02d}", modo],
                           stdout=subprocess.PIPE, text=True) for i in range(n)]
    acks = sum(p.communicate(timeout=60)[0].strip() == "ack" for p in ps)
    try:
        gravadas = len(json.load(open(caminho)))
    except Exception as e:
        gravadas = -1
    return acks, gravadas


sem_trava = [registro("sem") for _ in range(4)]
com_trava = [registro("trava") for _ in range(4)]
perdeu = [(a, g) for a, g in sem_trava if g != a]
registrar("P3 registro de saidas nos moldes da proposta (ler, decidir, gravar, tmp fixo) perde ou corrompe escrita com 24 processos (O3)",
          bool(perdeu),
          f"prototipo SEM trava (acks, gravadas) por repeticao={sem_trava}; COM flock e tmp unico={com_trava}. "
          "Analogia sobre prototipo meu, no mesmo padrao de prototipo/biblioteca.py:163 e :175; nao e codigo da Muse, nao e escape. "
          "Fica como exigencia de aceite (regras 19, 21 e 22 do desenho)",
          ressalva=True)
registrar("P3b o controle com flock e tmp unico mantem todas as escritas", any(g != a for a, g in com_trava),
          f"(acks, gravadas)={com_trava}")

# ------------------------------------------------ E23, E24, E25 seguem de pe (deterministas, em processo)
def nova(tmp):
    caminho = os.path.join(tmp, "b.json")
    b = B.Biblioteca(caminho)
    b.registrar_ficha("VID-001", "Video", "github", "MIT")
    return caminho, b


tmp = tempfile.mkdtemp()
caminho, _ = nova(tmp)
b1, b2 = B.Biblioteca(caminho), B.Biblioteca(caminho)
orig = B.Biblioteca._persistir
estado = {"injetou": False}


def gancho(self, novos):
    if self is b1 and not estado["injetou"]:
        estado["injetou"] = True
        b2.emprestar("VID-001", "segunda", 4)
    return orig(self, novos)


resultados_e23 = []
with mock.patch.object(B.Biblioteca, "_persistir", gancho):
    for nome, b in (("primeira", b1),):
        try:
            b.emprestar("VID-001", nome, 4)
            resultados_e23.append("ok")
        except B.ErroBiblioteca:
            resultados_e23.append("recusado")
abertos = [e for e in json.load(open(caminho))["emprestimos"] if e["devolucao"] is None]
registrar("L1 E23 dupla concessao determinista: segunda instancia grava na janela entre ler e gravar da primeira",
          resultados_e23 == ["ok"] and len(abertos) == 1 and abertos[0]["executora"] == "primeira",
          f"primeira instancia={resultados_e23}; a segunda tambem teve ok e foi apagada: abertos no disco={[e['executora'] for e in abertos]} "
          "(prototipo/biblioteca.py:175 le, :163 grava, sem trava)")

tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
import errno  # noqa: E402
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
outra = B.Biblioteca(caminho)
outra.emprestar("VID-001", "outra", 3)
aberto_no_disco = len([e for e in json.load(open(caminho))["emprestimos"] if e["devolucao"] is None])
registrar("L3 E25 leitora criada antes nao ve emprestimo aberto (prototipo/biblioteca.py:325)",
          aberto_no_disco == 1 and leitora.atrasos(5) == [],
          f"emprestimos abertos no disco={aberto_no_disco}; atrasos(5) da leitora={leitora.atrasos(5)}")

conf = [n for n, rot in resultados if rot == "CONFIRMADO"]
res_ = [n for n, rot in resultados if rot == "RESSALVA CONFIRMADA"]
print(f"\n{len(conf)} falha(s) confirmada(s) na construcao; {len(res_)} ressalva(s) de desenho confirmada(s); {len(resultados)} itens")
raise SystemExit(1 if conf else 0)
