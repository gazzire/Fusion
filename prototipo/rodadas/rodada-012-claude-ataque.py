"""Rodada 012 | Claude | Ataque a correcao E14 a E22 (resultado-muse-rodada-011.json)
e as 5 objecoes da interpelacao 012 do Gemini.

Uso, da raiz, com FUSION_SENTINELA e historico completo do git:
  python3 -I prototipo/rodadas/rodada-012-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha; 0 se nenhum se confirma.
INFORMATIVO nao conta como falha.
"""
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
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


# ---------------------------------------------------------------- L1 (O1 do Gemini)
# Janela entre a releitura do disco e a gravacao: sem trava (flock) e sem conferencia de
# versao, a segunda instancia a gravar apaga a primeira. O gancho entra na primeira leitura
# do disco que A faz dentro de emprestar (prototipo/biblioteca.py:175 chama _ler_disco);
# se o gancho nao disparar, o ataque diz que nao mediu, nunca passa em silencio (regra 18).
tmp = tempfile.mkdtemp()
caminho, a = nova(tmp)
b = B.Biblioteca(caminho)
original = B.Biblioteca._ler_disco
resposta = {}


def ler_com_intruso(self):
    dados = original(self)  # A leu o disco: ficha livre
    if self is a and resposta.get("armado") and "feito" not in resposta:
        resposta["feito"] = True
        try:  # B empresta e grava inteiro na janela de A
            b.emprestar("VID-001", "muse2", 12)
            resposta["b"] = "ok"
        except B.ErroBiblioteca as e:
            resposta["b"] = f"recusa: {e}"
        except BaseException as e:  # noqa: BLE001
            resposta["b"] = f"crua {type(e).__name__}"
    return dados


B.Biblioteca._ler_disco = ler_com_intruso
try:
    resposta["armado"] = True
    try:
        a.emprestar("VID-001", "muse1", 12)
        resposta["a"] = "ok"
    except B.ErroBiblioteca as e:
        resposta["a"] = f"recusa: {e}"
finally:
    B.Biblioteca._ler_disco = original
disco = json.load(open(caminho, encoding="utf-8"))["emprestimos"]
donos = [e["executora"] for e in disco]
if "feito" not in resposta:
    registrar("L1 dupla concessao na janela leitura-gravacao (E23)", True,
              "gancho ausente: emprestar nao leu o disco por _ler_disco; o ataque nao mediu (regra 18, nao passa em silencio)")
else:
    registrar("L1 dupla concessao: duas instancias emprestam a mesma ficha na janela leitura-gravacao (E23)",
              resposta.get("a") == "ok" and resposta.get("b") == "ok" and len(donos) < 2,
              f"A={resposta.get('a')}; B={resposta.get('b')}; emprestimos no disco={donos} "
              "(muse2 e muse1 foram aceitas e uma escrita foi apagada: prototipo/biblioteca.py:175 le, prototipo/biblioteca.py:163 grava, sem trava nem versao)")

# L1b: o mesmo, com 4 processos reais disputando a mesma ficha no mesmo instante.
trabalhador = tempfile.mkdtemp()
(Path(trabalhador) / "w.py").write_text(
    "import sys, time\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import biblioteca as B\n"
    "caminho, nome, go = sys.argv[2], sys.argv[3], float(sys.argv[4])\n"
    "b = B.Biblioteca(caminho)\n"
    "while time.time() < go: pass\n"
    "try:\n"
    "    b.emprestar('VID-001', nome, 12); print('ok')\n"
    "except B.ErroBiblioteca: print('recusa')\n"
    "except BaseException as e: print('CRUA ' + type(e).__name__)\n",
    encoding="utf-8")
total, dupla, cruas, tipos = 8, 0, 0, set()
for _ in range(total):
    pasta = tempfile.mkdtemp()
    cam = os.path.join(pasta, "b.json")
    B.Biblioteca(cam).registrar_ficha("VID-001", "Video", "g", "MIT")
    go = time.time() + 0.4
    ps = [subprocess.Popen([sys.executable, "-I", str(Path(trabalhador) / "w.py"), str(RAIZ / "prototipo"),
                            cam, f"muse{i}", str(go)], stdout=subprocess.PIPE, text=True) for i in range(4)]
    saidas = [p.communicate()[0].strip() for p in ps]
    if saidas.count("ok") > 1:
        dupla += 1
    cru = [s for s in saidas if s.startswith("CRUA")]
    if cru:
        cruas += 1
        tipos.update(cru)
registrar("L1b 4 processos reais disputam a mesma ficha (dupla concessao e saida crua)",
          dupla > 0 or cruas > 0,
          f"{total} rodadas de 4 processos: dupla concessao em {dupla}; excecao crua em {cruas}; tipos={sorted(tipos)}")

# ---------------------------------------------------------------- L2 (E24)
# Arquivo temporario de nome fixo (prototipo/biblioteca.py:169): a gravacao de outra
# instancia consome o .tmp da primeira, e o os.replace dela levanta excecao crua.
tmp = tempfile.mkdtemp()
caminho, a = nova(tmp)
b = B.Biblioteca(caminho)
replace_real = B.os.replace
estado = {"feito": False}


def replace_com_intruso(origem, destino):
    if not estado["feito"]:
        estado["feito"] = True
        try:
            b.emprestar("VID-002", "muse2", 12)  # grava e consome o mesmo .tmp
        except B.ErroBiblioteca:
            pass  # com trava, B espera e recusa: nao e o defeito em prova
    return replace_real(origem, destino)


B.os.replace = replace_com_intruso
saida = "sem excecao"
try:
    a.emprestar("VID-001", "muse1", 12)
except B.ErroBiblioteca as e:
    saida = "ErroBiblioteca"
except BaseException as e:  # noqa: BLE001
    saida = type(e).__name__
finally:
    B.os.replace = replace_real
registrar("L2 nome fixo do .tmp: gravacao concorrente levanta excecao crua (E24)",
          saida not in ("sem excecao", "ErroBiblioteca"),
          f"saida={saida} (esperado ErroBiblioteca ou sucesso; prototipo/biblioteca.py:169 usa self.caminho + '.tmp' para todo mundo; "
          "resultado-muse-rodada-011.json diz 'Nenhuma excecao crua sai do modulo')")

# L2b: diretorio sem permissao de escrita (Gemini O4): excecao crua do sistema.
tmp = tempfile.mkdtemp()
caminho, a = nova(tmp)
os.chmod(tmp, stat.S_IRUSR | stat.S_IXUSR)
try:
    if os.geteuid() == 0:
        registrar("L2b diretorio sem permissao de escrita", False, "executado como root; chmod nao restringe", informativo=True)
    else:
        try:
            a.emprestar("VID-001", "muse1", 12)
            tipo = "sem excecao"
        except B.ErroBiblioteca:
            tipo = "ErroBiblioteca"
        except BaseException as e:  # noqa: BLE001
            tipo = type(e).__name__
        mem = [e["codigo"] for e in a.dados["emprestimos"]]
        registrar("L2b diretorio sem escrita: falha de gravacao sai crua do modulo (E24)",
                  tipo not in ("sem excecao", "ErroBiblioteca"),
                  f"saida={tipo}; memoria sem emprestimo apos a falha={mem == []} (E19 de pe); "
                  "a excecao crua e exigida por testes/test_biblioteca.py:86 (assertRaises(OSError))")
finally:
    os.chmod(tmp, stat.S_IRWXU)

# ---------------------------------------------------------------- L3 (E25)
# Leitura nao recarrega: atrasos e escolher consultam a memoria da instancia.
tmp = tempfile.mkdtemp()
caminho, a = nova(tmp)
leitora = B.Biblioteca(caminho)
a.emprestar("VID-001", "muse1", 5)  # outra instancia empresta depois de a leitora existir
ver_atraso = [e["codigo"] for e in leitora.atrasos(12)]
a.emprestar("VID-002", "muse1", 5)
a.devolver("VID-002", "funcionou", "uso", "prototipo/motor.py:10")
ordem_leitora = [f["codigo"] for f in leitora.escolher("Video")]
ordem_nova = [f["codigo"] for f in B.Biblioteca(caminho).escolher("Video")]
registrar("L3 leitura de outra instancia nao ve emprestimo atrasado nem acerto gravado (E25)",
          ver_atraso == [] or ordem_leitora != ordem_nova,
          f"atrasos(12) pela leitora={ver_atraso} (no disco ha VID-001 aberto desde a rodada 5); "
          f"escolher pela leitora={ordem_leitora} contra instancia nova={ordem_nova} "
          "(prototipo/biblioteca.py:325 e prototipo/biblioteca.py:334 leem self.dados, sem recarregar)")

# ---------------------------------------------------------------- L5 (O2 do Gemini)
tmp = tempfile.mkdtemp()
caminho, a = nova(tmp)
a.emprestar("VID-001", "muse1", 12)
literal = "comando_falso_123 | Ran 98 tests OK"
try:
    a.devolver("VID-001", "funcionou", "uso", literal)
    aceita_literal = True
except B.ErroBiblioteca:
    aceita_literal = False
forjada = "comando: comando_falso_123 | saida: Ran 98 tests OK"
try:
    a.devolver("VID-001", "funcionou", "uso", forjada)
    aceita_forjada = True
except B.ErroBiblioteca:
    aceita_forjada = False
registrar("L5a O2 do Gemini, texto literal da objecao aceito como evidencia de comando",
          aceita_literal, f"aceito={aceita_literal} (formato exige 'comando:' e '| saida:', prototipo/biblioteca.py:44)")
registrar("L5b comando forjado no formato aceito (limite: a maquina nao executa nem confere registro de execucao)",
          False, f"aceito={aceita_forjada}; regra 19 do desenho pede saida registrada, o que o codigo cobra em prototipo/biblioteca.py:252; "
          "nao e escape pela letra da regra, e limite declarado", informativo=True)

# ---------------------------------------------------------------- L6 (O3 do Gemini)
mexeu = git("diff", "--name-only", "e57d742", "HEAD", "--", "prototipo/rodadas/rodada-009-claude-ataque.py",
            "prototipo/rodadas/rodada-010-claude-ataque.py", "prototipo/rodadas/rodada-011-claude-ataque.py").stdout.split()
autores = git("log", "--format=%h %an", "e57d742..HEAD", "--", *mexeu).stdout.strip().splitlines()
pacote = git("show", "e57d742:prototipo/rodadas/pacote-muse.json").stdout  # pacote que a Muse tomou (rodada 011)
proibe = "Nao altere os arquivos rodada-00N-claude-ataque.py" in pacote
linha_proibe = next((i + 1 for i, l in enumerate(pacote.splitlines()) if "Nao altere os arquivos rodada-00N-claude-ataque.py" in l), 0)
# Fato de historico: nao pode virar falha permanente do juiz; fica informativo e vai para o registro de disputas.
registrar("L6a Muse editou ataques do Claude contra a instrucao 7 do pacote (O3 do Gemini, fato de processo, ratificado por hunk)",
          False,
          f"arquivos={mexeu}; commits={autores}; pacote tomado proibe em e57d742:prototipo/rodadas/pacote-muse.json:{linha_proibe}={proibe}",
          informativo=True)


def rodar_original(numero):
    caminho_arq = f"prototipo/rodadas/rodada-{numero}-claude-ataque.py"
    fonte = git("show", f"e57d742:{caminho_arq}").stdout
    prog = ("import sys\n"
            f"__file__ = {str(RAIZ / caminho_arq)!r}\n"
            f"exec(compile({fonte!r}, __file__, 'exec'), {{'__file__': __file__, '__name__': '__main__'}})\n")
    r = subprocess.run([sys.executable, "-I", "-c", prog], capture_output=True, text=True, cwd=RAIZ)
    quebra = r.stderr.strip().splitlines()[-1][:90] if r.returncode and "Traceback" in r.stderr else ""
    return [l for l in r.stdout.splitlines() if l.startswith("CONFIRMADO")] + ([f"| QUEBRA: {quebra}"] if quebra else [])


itens_orig = {n: rodar_original(n) for n in ("009", "010", "011")}
resumo = {n: [(l.split(" | ")[1][:60] if " | " in l else l) for l in ls] for n, ls in itens_orig.items()}
# Um item original so revela escape mascarado se o defeito de fundo existir. Os itens
# editados medem: G5 e S4 (linha e contagem do registro antigo), H6 (tarefa fixa), K4 e K5
# (quebram na primeira linha que a validacao nova ja recusa, antes do caso em prova).
esc_fundo = []
# G1/S1/S2 (E14 a E16) seguem NAO CONFIRMADO: conferido no ataque 009 corrente.
r9 = subprocess.run([sys.executable, "-I", str(RAIZ / "prototipo/rodadas/rodada-009-claude-ataque.py")],
                    capture_output=True, text=True, cwd=RAIZ)
for l in r9.stdout.splitlines():
    if l.startswith("CONFIRMADO"):
        esc_fundo.append(l.split(" | ")[1][:50])
registrar("L6b originais 009, 010 e 011 na arvore atual: itens confirmados e defeito de fundo",
          bool(esc_fundo),
          f"originais confirmam={resumo}; ataques 009 editado confirma={esc_fundo}; "
          "os itens do original que confirmam sao deriva de linha, tarefa avancada e premissa superada, nao defeito do codigo")

# ---------------------------------------------------------------- L7 (citacoes do resultado 011)
res = json.loads((RAIZ / "prototipo/rodadas/resultado-muse-rodada-011.json").read_text("utf-8"))
add = {}
cur = None
for l in git("diff", "-U0", "236d41f^", "236d41f").stdout.splitlines():
    if l.startswith("+++ b/"):
        cur = l[6:]
        add.setdefault(cur, set())
    m = re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", l)
    if m and cur:
        ini, n = int(m.group(1)), int(m.group(2) or 1)
        add[cur].update(range(ini, ini + n))
for l in git("diff", "-U0", "6ee5a29^", "6ee5a29").stdout.splitlines():
    if l.startswith("+++ b/"):
        cur = l[6:]
        add.setdefault(cur, set())
    m = re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", l)
    if m and cur:
        ini, n = int(m.group(1)), int(m.group(2) or 1)
        add[cur].update(range(ini, ini + n))
fora = []
for item in res["construido"]:
    cobertura = item.lower().startswith("cobertura")
    for arq, lin in re.findall(r"([A-Za-z0-9_./-]+\.(?:py|md|yml|json)):(\d+)", item):
        existe = (RAIZ / arq).is_file() and int(lin) <= len((RAIZ / arq).read_text("utf-8").splitlines())
        if not existe or (not cobertura and int(lin) not in add.get(arq, set())):
            fora.append(f"{arq}:{lin}")
registrar("L7 citacao de item construido fora do diff (236d41f e 6ee5a29) ou inexistente", bool(fora), f"fora={fora}")

# ---------------------------------------------------------------- L8 (O5 do Gemini)
fluxo = (RAIZ / ".github/workflows/claude-ataca.yml").read_text("utf-8").splitlines()
tem = [i + 1 for i, l in enumerate(fluxo) if "rodada-010-claude-ataque.py" in l or "rodada-011-claude-ataque.py" in l]
ancestral = git("merge-base", "--is-ancestor", "6ee5a29", "HEAD").returncode == 0
teste = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "testes", "-p", "test_interpelacao_gemini.py",
                        "-k", "test_ci_julgar_exige_ataques_sem_pular_ausente"], capture_output=True, text=True, cwd=RAIZ)
registrar("L8 fluxo do juiz sem os ataques 010 e 011 (O5 do Gemini)", not tem or not ancestral or teste.returncode != 0,
          f"linhas do fluxo={tem}; 6ee5a29 ancestral de HEAD={ancestral}; teste de obrigatoriedade "
          f"(testes/test_interpelacao_gemini.py:613) codigo={teste.returncode}")

print()
confirmados = [n for n, r in resultados if r == "CONFIRMADO"]
print(f"Resumo: {len(confirmados)} confirmados: {confirmados}")
sys.exit(1 if confirmados else 0)
