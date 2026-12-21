"""Rodada 014 | Claude | Reapreciacao: as 5 objecoes do texto atual de interpelacao-gemini-013.md
(commit 85a15e4) contra a construcao inalterada desde a rodada 012.

Uso, da raiz, com FUSION_SENTINELA e historico completo do git:
  python3 -I prototipo/rodadas/rodada-014-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha; 0 se nenhum se confirma.
INFORMATIVO nao conta como falha. Ataque que nao consegue medir diz NAO MEDIDO e conta como
falha do ataque (regra 18).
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
import diario as diario_mod  # noqa: E402
import motor  # noqa: E402
from adaptadores import base  # noqa: E402

TRABALHADOR = r"""
import json, sys, time
sys.path.insert(0, sys.argv[1])
import biblioteca as B
caminho, inicio, modo, nome, indice = sys.argv[2], float(sys.argv[3]), sys.argv[4], sys.argv[5], int(sys.argv[6])
b = B.Biblioteca(caminho)
while time.time() < inicio:
    pass
try:
    ficha = "VID-001" if modo == "mesma" else "F-%03d" % indice
    b.emprestar(ficha, nome, 7)
    print(json.dumps({"r": "ok", "ficha": ficha}))
except B.ErroBiblioteca as e:
    print(json.dumps({"r": "ErroBiblioteca", "m": str(e)[:80]}))
except BaseException as e:
    print(json.dumps({"r": "CRUA", "t": type(e).__name__, "m": str(e)[:80]}))
"""


def disparar(caminho, modo, n, atraso=5.0):
    inicio = time.time() + atraso
    procs = [
        subprocess.Popen(
            [sys.executable, "-I", "-c", TRABALHADOR, str(RAIZ / "prototipo"),
             caminho, repr(inicio), modo, f"p{i}", str(i)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for i in range(n)
    ]
    saidas = []
    for p in procs:
        out, err = p.communicate(timeout=180)
        try:
            saidas.append(json.loads(out.strip().splitlines()[-1]))
        except Exception:
            saidas.append({"r": "SEM_SAIDA", "m": (err or out)[-80:]})
    return saidas


def nova(tmp, n_fichas=0):
    caminho = os.path.join(tmp, "b.json")
    b = B.Biblioteca(caminho)
    b.registrar_ficha("VID-001", "Video", "github", "MIT")
    for i in range(n_fichas):
        b.registrar_ficha("F-%03d" % i, "Video", "o", "MIT")
    return caminho, b


def disco(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------ N1 (O1 = E23): prototipo/biblioteca.py:175 e :163
# (a) 50 processos, fichas DISTINTAS, mesmo instante: o gemini pede "perda de registros".
perdas, cruas_d, medidas, ilegiveis = 0, 0, 0, 0
for rep in range(5):
    tmp = tempfile.mkdtemp()
    caminho, _ = nova(tmp, n_fichas=50)
    saidas = disparar(caminho, "distintas", 50)
    medidas += 1
    oks = sum(1 for s in saidas if s["r"] == "ok")
    cruas_d += sum(1 for s in saidas if s["r"] in ("CRUA", "SEM_SAIDA"))
    try:
        gravados = len([e for e in disco(caminho)["emprestimos"] if e["devolucao"] is None])
    except Exception as erro:
        gravados = -1
        ilegiveis += 1
        print(f"  arquivo definitivo ilegivel: {type(erro).__name__}")
    if gravados != oks:
        perdas += 1
    print(f"  distintas rep {rep}: ok={oks} gravados_no_disco={gravados} "
          f"erros={sum(1 for s in saidas if s['r']=='ErroBiblioteca')} "
          f"cruas={sum(1 for s in saidas if s['r'] in ('CRUA', 'SEM_SAIDA'))}")
registrar("N1a perda silenciosa de registro com 50 processos e fichas distintas (O1, E23)",
          perdas > 0,
          f"{perdas} de {medidas} repeticoes em que o numero de 'ok' difere do numero de emprestimos no disco "
          "(cada 'ok' devolvido a quem chamou e depois apagado pela escrita de outro); "
          "prototipo/biblioteca.py:175 le e prototipo/biblioteca.py:163 grava sem trava")
registrar("N1c JSON definitivo truncado de forma permanente com 50 processos (E24, consequencia nova do .tmp compartilhado)",
          ilegiveis > 0,
          f"{ilegiveis} de {medidas} repeticoes terminam com o arquivo definitivo ilegivel (JSONDecodeError): "
          "o os.replace de um processo (prototipo/biblioteca.py:172) promove o .tmp de nome fixo "
          "(prototipo/biblioteca.py:169) que outro ainda escreve; depois disso toda Biblioteca(caminho) levanta ErroBiblioteca. "
          "Probabilistico: ausencia numa execucao nao refuta (regra 21 do desenho: numero de processos que faca a propriedade quebrar)")
# (b) mesma ficha.
dupla = 0
for rep in range(3):
    tmp = tempfile.mkdtemp()
    caminho, _ = nova(tmp)
    saidas = disparar(caminho, "mesma", 50)
    oks = sum(1 for s in saidas if s["r"] == "ok")
    ab = len([e for e in disco(caminho)["emprestimos"] if e["devolucao"] is None])
    if oks > 1:
        dupla += 1
    print(f"  mesma rep {rep}: ok={oks} abertos_no_disco={ab}")
registrar("N1b dupla concessao da mesma ficha com 50 processos (O1, E23)", dupla > 0,
          f"{dupla} de 3 repeticoes com mais de um ok para a mesma ficha (prototipo/biblioteca.py:175)")

# ------------------------------------------------ N2 (O2 = E24): prototipo/biblioteca.py:163 e :169
# A objecao afirma que o destino e aberto direto (open(...,'w')) e fica truncado. O codigo grava
# em .tmp (prototipo/biblioteca.py:169-170) e promove com os.replace (prototipo/biblioteca.py:172).
# (a) destino aberto para escrita em algum momento? Rastreio de todo open().
tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
abertos_para_escrita = []
abrir_real = open


def rastrear(arquivo, modo="r", *a, **k):
    if any(c in modo for c in "wa+x"):
        abertos_para_escrita.append(str(arquivo))
    return abrir_real(arquivo, modo, *a, **k)


with mock.patch("builtins.open", rastrear):
    b.emprestar("VID-001", "muse1", 1)
destino_aberto = [a for a in abertos_para_escrita if a == caminho]
registrar("N2a o arquivo de destino e aberto para escrita direta (O2)", bool(destino_aberto),
          f"aberturas para escrita durante emprestar: {[os.path.basename(a) for a in abertos_para_escrita]}; "
          "destino direto: " + ("SIM" if destino_aberto else "NAO, so o .tmp (prototipo/biblioteca.py:170)"))

# (b) falha no meio do json.dump (escrita parcial real no .tmp): destino e memoria intactos?
tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
antes_disco = open(caminho, encoding="utf-8").read()
antes_mem = json.dumps(b.dados, sort_keys=True)


class MeioDeEscrita:
    def __init__(self, real):
        self.real, self.n = real, 0

    def write(self, texto):
        self.n += len(texto)
        if self.n > 60:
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
    return MeioDeEscrita(real) if str(arquivo).endswith(".tmp") and "w" in modo else real


tipo = None
with mock.patch("builtins.open", abrir_meio):
    try:
        b.emprestar("VID-001", "muse1", 1)
    except BaseException as erro:
        tipo = type(erro).__name__
depois_disco = open(caminho, encoding="utf-8").read()
valido = True
try:
    json.loads(depois_disco)
except Exception:
    valido = False
restos = [f for f in os.listdir(tmp) if f.endswith(".tmp")]
registrar("N2b disco cheio no meio da escrita corrompe o JSON definitivo ou suja a memoria (O2)",
          (not valido) or depois_disco != antes_disco or json.dumps(b.dados, sort_keys=True) != antes_mem,
          f"excecao={tipo}; definitivo valido={valido} e identico={depois_disco == antes_disco}; "
          f"memoria identica={json.dumps(b.dados, sort_keys=True) == antes_mem} (prototipo/biblioteca.py:173 troca a memoria so apos o replace)")
registrar("N2c a falha no meio da escrita sai crua e deixa .tmp parcial (E24, parte real da O2)",
          tipo == "OSError" and bool(restos),
          f"excecao={tipo} (esperada ErroBiblioteca, regra 19/21); .tmp que sobrou={restos}; "
          "prototipo/biblioteca.py:170 sem try/finally nem traducao para ErroBiblioteca")

# (c) morte do processo no meio da escrita (os._exit durante json.dump), sem except/finally rodar.
tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
antes_disco = open(caminho, encoding="utf-8").read()
MORRE = r"""
import sys, os, json
sys.path.insert(0, sys.argv[1])
import biblioteca as B
b = B.Biblioteca(sys.argv[2])
real = json.dump
def morre(obj, f, **k):
    f.write('{"fichas": {"VID-001": ')
    f.flush()
    os._exit(9)
B.json.dump = morre
b.emprestar("VID-001", "muse1", 1)
"""
p = subprocess.run([sys.executable, "-I", "-c", MORRE, str(RAIZ / "prototipo"), caminho],
                   capture_output=True, text=True)
depois_disco = open(caminho, encoding="utf-8").read()
try:
    json.loads(depois_disco)
    valido = True
except Exception:
    valido = False
b2 = None
try:
    b2 = B.Biblioteca(caminho)
    leitura = "ok"
except BaseException as erro:
    leitura = type(erro).__name__
registrar("N2d processo morto no meio da escrita deixa o JSON definitivo truncado (O2)",
          (not valido) or depois_disco != antes_disco,
          f"saida do processo={p.returncode}; definitivo valido={valido} e identico={depois_disco == antes_disco}; "
          f"nova instancia le: {leitura}; .tmp parcial sobra={[f for f in os.listdir(tmp) if f.endswith('.tmp')]} "
          "(prototipo/biblioteca.py:172, substituicao atomica)")

# ------------------------------------------------ N3 (O3): prototipo/biblioteca.py:252, :325 e :334
tmp = tempfile.mkdtemp()
caminho, b = nova(tmp)
b.registrar_ficha("VID-003", "Video", "o", "MIT")
casos = [
    ("comando forjado no formato", "comando: echo nada | saida: 99 passed", "aceita"),
    ("saida so com espacos", "comando: pytest |  saida:    ", "recusa"),
    ("comando so com espacos", "comando:    | saida: ok", "recusa"),
    ("varias barras", "comando: a | b | c | saida: x | y", "aceita"),
    ("quebra de linha na saida", "comando: a | saida: ok\nsegunda", "recusa"),
    ("quebra de linha final", "comando: a | saida: ok\n", "recusa"),
    ("caminho com quebra de linha", "prototipo/motor.py\n:10", "recusa"),
    ("caminho com espaco", "prototipo/mo tor.py:10", "recusa"),
]
linhas = []
vazou = []
for nome, texto, esperado in casos:
    try:
        b._conferir_evidencia(texto)
        obtido = "aceita"
    except B.ErroBiblioteca:
        obtido = "recusa"
    except BaseException as erro:
        obtido = "CRUA " + type(erro).__name__
    linhas.append(f"{nome}={obtido}")
    if obtido != esperado:
        vazou.append((nome, obtido))
registrar("N3a formatacao inconsistente de evidencia aceita ou excecao crua (O3)",
          bool(vazou), "; ".join(linhas) + f"; fora do esperado={vazou}")
forjado = True
try:
    b._conferir_evidencia("comando: echo nada | saida: 99 passed")
except B.ErroBiblioteca:
    forjado = False
registrar("N3b comando forjado no formato conta como acerto sem execucao real (limite declarado, disputa 41)",
          forjado, "a maquina confere o formato e a saida nao vazia, nao reexecuta o comando "
          "(prototipo/biblioteca.py:263-269); limite ja registrado, estacionado, nao falha nova", informativo=True)
# As linhas citadas :325 e :334 sao atrasos e escolher, nao o validador: E25 por leitor desatualizado.
tmp = tempfile.mkdtemp()
caminho, _ = nova(tmp)
leitora = B.Biblioteca(caminho)
escritora = B.Biblioteca(caminho)
escritora.emprestar("VID-001", "muse1", 3)
atrasos = leitora.atrasos(5)
registrar("N3c as linhas :325 e :334 citadas pela objecao: leitora nao ve emprestimo da outra instancia (E25)",
          len(atrasos) == 0,
          f"disco tem {len([e for e in disco(caminho)['emprestimos'] if e['devolucao'] is None])} emprestimo aberto da rodada 3; "
          f"atrasos(5) da leitora criada antes devolve {len(atrasos)} (prototipo/biblioteca.py:325 le self.dados sem reler o disco)")

# ------------------------------------------------ N4 (O4): fluxo do juiz e prova estatica
yml = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(encoding="utf-8")
bloco = re.search(r"^  julgar:\n(.*?)(?=^  \S|\Z)", yml, re.S | re.M).group(1)
presentes = re.findall(r"python -I prototipo/rodadas/rodada-(\d+)-claude-ataque\.py", bloco)
esperados = [f"{n:03d}" for n in range(2, 12)]
faltam = [n for n in esperados if n not in presentes]
guardados = re.search(r"if\s+\[\s*-f[^\n]*\]\s*;\s*then\s*\n\s*python -I prototipo/rodadas/rodada-\d+-claude-ataque\.py", bloco)
linhas_yml = yml.splitlines()
registrar("N4a fluxo do juiz pula os ataques 010 e 011 (O4, .github/workflows/claude-ataca.yml:78-79)",
          bool(faltam) or guardados is not None,
          f"ataques no bloco julgar={presentes}; faltam={faltam}; guarda de existencia={bool(guardados)}; "
          f"linha 78={linhas_yml[77].strip()!r}; linha 79={linhas_yml[78].strip()!r}")
env = dict(os.environ)
suite = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "testes", "-p", "test_interpelacao_gemini.py"],
                       capture_output=True, text=True, cwd=RAIZ, env=env)
registrar("N4b o teste que prende a obrigatoriedade esta vermelho (O4, testes/test_interpelacao_gemini.py:613)",
          suite.returncode != 0,
          f"saida={suite.returncode}; {suite.stderr.strip().splitlines()[-1] if suite.stderr.strip() else ''}")
falhas_ataque = []
for n in esperados:
    r = subprocess.run([sys.executable, "-I", str(RAIZ / f"prototipo/rodadas/rodada-{n}-claude-ataque.py")],
                       capture_output=True, text=True, cwd=RAIZ, env=env)
    if r.returncode != 0:
        falhas_ataque.append((n, r.returncode))
registrar("N4c a execucao real dos ataques 002 a 011 tem saida diferente de zero (prova estatica superada?)",
          bool(falhas_ataque), f"ataques com saida != 0: {falhas_ataque or 'nenhum'} "
          "(a frase 'prova pos-reparo estatica' de resultado-muse-rodada-011.json:63 e registro historico, "
          "superado pela execucao)")

# ------------------------------------------------ N5 (O5): prototipo/motor.py:338 e :366
SEMENTE = json.loads((RAIZ / "prototipo/sementes/semente-001-fusion.json").read_text(encoding="utf-8"))


class Real(base.AgenteSimulado):
    real = True

    def __init__(self, nome, revisao=None):
        super().__init__(nome)
        self.preco_entrada = 1
        self.preco_saida = 1
        self.revisao = revisao

    def revisao_final(self, construcao):
        return self.revisao if self.revisao is not None else {"de_pe": True, "melhorias": []}

    def corrigir(self, construcao, escapes):
        return construcao

    def consenso(self, construcao, revisao):
        return {"concorda": True, "divergencia": None}


controle = None
escapes_tipo, cruas_tipo, detalhes = [], [], []
cargas = [("controle True", True), ("'true'", "true"), ("'True'", "True"), ("1", 1), ("[]", []),
          ("None", None), ("{}", {}), ("1.0", 1.0), ("ausente", "__ausente__")]
for nome, valor in cargas:
    t = Path(tempfile.mkdtemp())
    rev = {"melhorias": []} if valor == "__ausente__" else {"de_pe": valor, "melhorias": []}
    try:
        r = motor.rodar(SEMENTE, {"claude": Real("claude", revisao=rev), "muse": Real("muse")},
                        diario=diario_mod.DiarioRodada(t))
        estado = r.get("estado")
        pronto = r.get("pronto_para_o_dono")
        gravou = (t / "diario.jsonl").exists() and "revisao-final" in (t / "diario.jsonl").read_text(encoding="utf-8")
        detalhes.append(f"{nome}->{estado}/pronto={pronto}/diario={gravou}")
        if nome == "controle True":
            controle = pronto is True
        elif pronto is True:
            escapes_tipo.append(nome)
        elif not gravou:
            cruas_tipo.append(nome + " sem registro no diario")
    except BaseException as erro:
        cruas_tipo.append(f"{nome}: {type(erro).__name__}")
        detalhes.append(f"{nome}->EXCECAO {type(erro).__name__}")
registrar("N5 de_pe com tipo anomalo abre o portao ou escapa com excecao (O5)",
          bool(escapes_tipo) or bool(cruas_tipo),
          f"controle abre o portao={controle}; escapes de tipo={escapes_tipo}; excecoes ou diario sem registro={cruas_tipo}; "
          + "; ".join(detalhes) + " (prototipo/motor.py:338 le is True; :366 e o motivo)")

# ------------------------------------------------ resumo
print()
conf = [n for n, r in resultados if r == "CONFIRMADO"]
sem_medida = [n for n, r in resultados if r == "NAO MEDIDO"]
print(f"RESUMO: confirmados={len(conf)} nao_medidos={len(sem_medida)}")
for n in conf:
    print("  CONFIRMADO:", n)
sys.exit(1 if conf or sem_medida else 0)
