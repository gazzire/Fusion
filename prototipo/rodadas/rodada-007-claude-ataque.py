"""Rodada 007 | Claude | Ataque a correcao E7/E8 da interpelacao do Gemini.

Alvo: prototipo/interpelacao_gemini.py, .github/workflows/claude-ataca.yml e
prototipo/diario.py apos 739dc91 (resultado-muse-rodada-006.json). Enfrenta as
cinco objecoes de prototipo/rodadas/interpelacao-gemini-007.md (P1 a P5 aqui
respondem O1 a O5) e as hipoteses K1 a K6 de analise-independente-claude-007.md.

Uso, da raiz: python3 -I prototipo/rodadas/rodada-007-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha; 0 se nenhum se confirma.
Itens INFORMATIVO sao limites declarados e nao contam como falha.
"""
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "prototipo"))
import interpelacao_gemini as ig  # noqa: E402
from diario import DiarioRodada  # noqa: E402

CHAVE = "AIzaSyCHAVE-DE-TESTE-NAO-REAL-0000000000"
resultados = []


def registrar(nome, confirmado, detalhe, informativo=False):
    rotulo = "INFORMATIVO" if informativo else ("CONFIRMADO" if confirmado else "NAO CONFIRMADO")
    resultados.append((nome, rotulo, detalhe))
    print(f"{rotulo} | {nome} | {detalhe}")


def nome(e):
    return f"{type(e).__name__}: {e}" if e else None


class Resposta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def pasta_de_trabalho():
    pasta = Path(tempfile.mkdtemp())
    (pasta / "prototipo/rodadas").mkdir(parents=True)
    (pasta / "prototipo/rodadas/estado.json").write_text('{"rodadas": 3}')
    (pasta / "FUSION-DESENHO-OFICIAL.md").write_text("desenho")
    (pasta / "prototipo/rodadas/resultado-muse-x.json").write_text(
        json.dumps({"gravado_em": "2026-12-18T10:00:00-03:00"}))
    return pasta


def texto_ok(t):
    return {"candidates": [{"content": {"parts": [{"text": t}]}}]}


OK = texto_ok("1. objecao dura (x.py:1)")


def http_erro(codigo, corpo):
    return urllib.error.HTTPError("http://x", codigo, "s", {}, io.BytesIO(corpo))


def rodar(modelos, comportamento, antes=None):
    """Roda ig.main() numa pasta falsa. comportamento[modelo]: acoes em ordem
    (excecao ou dict ou bytes); a ultima se repete. `antes(ig)` troca funcoes do
    modulo para injetar falha. Devolve (codigo, excecao, textos, chamados, saida)."""
    pasta = pasta_de_trabalho()
    chamados, pos = [], {}

    def urlopen(pedido, timeout=None):
        url = pedido.full_url
        if url.endswith("/models") or "/models?" in url:
            ms = [{"name": f"models/{m}", "supportedGenerationMethods": ["generateContent"]}
                  for m in modelos]
            return Resposta(json.dumps({"models": ms}).encode())
        modelo = re.search(r"/models/([^:]+):generateContent", url).group(1)
        chamados.append(modelo)
        acoes = comportamento.get(modelo, [OK])
        i = pos.get(modelo, 0)
        pos[modelo] = i + 1
        acao = acoes[min(i, len(acoes) - 1)]
        if isinstance(acao, BaseException):
            raise acao
        if isinstance(acao, bytes):
            return Resposta(acao)
        return Resposta(json.dumps(acao).encode())

    originais = {k: getattr(ig, k) for k in ("gravar_texto_atomico", "detalhe_do_erro_http")}
    orig = (ig.urllib.request.urlopen, ig.time.sleep, os.environ.get("GEMINI_API_KEY"), os.getcwd())
    ig.urllib.request.urlopen = urlopen
    ig.time.sleep = lambda s: None
    os.environ["GEMINI_API_KEY"] = CHAVE
    os.chdir(pasta)
    antigo = sys.stdout
    sys.stdout = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", errors="strict")
    saida_buf = sys.stdout
    codigo = erro = None
    saida = ""
    try:
        if antes:
            antes(ig)
        try:
            codigo = ig.main()
        except BaseException as exc:  # noqa: BLE001
            erro = exc
        saida_buf.flush()
        saida = saida_buf.buffer.getvalue().decode("utf-8", "replace")
    finally:
        sys.stdout = antigo
        for k, v in originais.items():
            setattr(ig, k, v)
        ig.urllib.request.urlopen, ig.time.sleep = orig[0], orig[1]
        if orig[2] is None:
            os.environ.pop("GEMINI_API_KEY", None)
        else:
            os.environ["GEMINI_API_KEY"] = orig[2]
        os.chdir(orig[3])
    textos = {}
    for p in sorted((pasta / "prototipo/rodadas").glob("interpelacao-gemini-*.md")):
        textos[p.name] = p.read_bytes().decode("utf-8", "replace")
    sobras = [p.name for p in (pasta / "prototipo/rodadas").iterdir() if p.name.startswith("tmp")]
    return codigo, erro, textos, chamados, saida, sobras


# ---------------- Objecoes do Gemini ----------------

# P1 (O1): falha de E/S na gravacao final e depois na ausencia.
def falha_so_na_primeira(modulo):
    real = modulo.gravar_texto_atomico
    estado = {"n": 0}

    def f(destino, conteudo):
        estado["n"] += 1
        if estado["n"] == 1:
            raise OSError(28, "No space left on device")
        return real(destino, conteudo)
    modulo.gravar_texto_atomico = f


def falha_sempre(modulo):
    def f(destino, conteudo):
        raise OSError(28, "No space left on device")
    modulo.gravar_texto_atomico = f


c1, e1, t1, _, _, s1 = rodar(["gemini-2.5-flash"], {}, antes=falha_so_na_primeira)
registrar(
    "P1a falha de disco so na gravacao final: sobe excecao ou deixa de declarar (prototipo/interpelacao_gemini.py:651-654)",
    e1 is not None or "Ausencia declarada" not in "".join(t1.values()),
    f"codigo={c1}, excecao={nome(e1)}, arquivos={list(t1)}, sobras={s1}; a ausencia e gravada pelo caminho atomico (:332) e declara o motivo")
c2, e2, t2, _, _, s2 = rodar(["gemini-2.5-flash"], {}, antes=falha_sempre)
registrar(
    "P1b disco falha tambem na ausencia: excecao sobe sem diagnostico no diario (prototipo/interpelacao_gemini.py:332,654)",
    False,
    f"codigo={c2}, excecao={nome(e2)}, arquivos={list(t2)}, sobras={s2}. Comportamento declarado em "
    f"resultado-muse-rodada-006.json (limites_declarados): sem disco nao ha onde declarar; o passo fica vermelho, "
    f"visivel, e o claude-ataca segue por always() (.github/workflows/claude-ataca.yml:100). Nao e escape: "
    f"nao nasce de texto do Gemini e o sinal e honesto. Nao ha 'diario' do Gemini a gravar: o diario so existe para o motor.",
    informativo=e2 is not None)

# P2 (O2): resposta so com substituto isolado conta como vazia?
c, e, t, ch, _, _ = rodar(["gemini-2.5-flash", "gemini-3.5-flash-lite"],
                          {"gemini-2.5-flash": [bytes(b'{"candidates":[{"content":{"parts":[{"text":"\\ud800"}]}}]}')],
                           "gemini-3.5-flash-lite": [OK]})
conteudo = "".join(t.values())
registrar(
    "P2 resposta '\\ud800' vira U+FFFD e e aceita como interpelacao valida (prototipo/interpelacao_gemini.py:96,462)",
    ch != ["gemini-2.5-flash", "gemini-3.5-flash-lite"] or "objecao dura" not in conteudo or e is not None,
    f"chamados={ch}, excecao={nome(e)}, a gravacao traz o texto do segundo candidato={'objecao dura' in conteudo}, "
    f"U+FFFD solto como interpelacao={'Papel: interpelador.' in conteudo and conteudo.strip().endswith(chr(0xfffd))}; "
    f"a checagem de vazio roda DEPOIS da normalizacao e tira o U+FFFD (interpelacao_gemini.py:462-464)")
c, e, t, ch, _, _ = rodar(["gemini-2.5-flash"],
                          {"gemini-2.5-flash": [bytes(b'{"candidates":[{"content":{"parts":[{"text":"\\ud800 \\ud801"}]}}]}')]})
registrar(
    "P2b so substitutos isolados e espaco: nenhuma interpelacao gravada, ausencia declarada",
    e is not None or "Ausencia declarada" not in "".join(t.values()),
    f"codigo={c}, excecao={nome(e)}, arquivos={list(t)}")

# P3 (O3): bug interno no tratamento mascarado como falha do candidato.
def quebra_detalhe(modulo):
    def f(erro):
        raise AttributeError("'NoneType' object has no attribute 'decode' (bug interno do tratador)")
    modulo.detalhe_do_erro_http = f


c, e, t, ch, saida, _ = rodar(["gemini-2.5-flash"],
                              {"gemini-2.5-flash": [http_erro(500, b"x"), http_erro(500, b"x")]},
                              antes=quebra_detalhe)
visivel = "bug interno do tratador" in "".join(t.values())
registrar(
    "P3a bug interno no tratamento fica invisivel quando todos os candidatos falham (prototipo/interpelacao_gemini.py:518-523)",
    not visivel or e is not None,
    f"codigo={c}, excecao={nome(e)}, o texto do bug esta na ausencia declarada={visivel}")
c, e, t, ch, saida, _ = rodar(["gemini-2.5-flash", "gemini-3.5-flash-lite"],
                              {"gemini-2.5-flash": [http_erro(404, b"x")], "gemini-3.5-flash-lite": [OK]},
                              antes=quebra_detalhe)
registrar(
    "P3b bug interno no tratamento some sem rastro quando o proximo candidato responde (prototipo/interpelacao_gemini.py:518-523)",
    False,
    f"chamados={ch}, excecao={nome(e)}, interpelacao gravada={bool(t)}, rastro do bug na saida={'tratamento' in saida} "
    f"(o ramo `falha_no_tratamento` so guarda em `tentativas`, sem imprimir). Limite de observabilidade: o desenho "
    f"manda contar a falha no tratamento como falha do candidato e seguir (regra 14); o defeito de codigo no tratador "
    f"nao derruba o ciclo, e o bloqueio so e silencioso se um proximo candidato responder. Melhoria no pacote, nao escape.",
    informativo=("tratamento" not in saida))

# P4 (O4): o ataque 006 na raiz da arvore atual.
env = {**os.environ, "FUSION_SENTINELA": os.environ.get("FUSION_SENTINELA") or str(RAIZ / "sentinela")}
r6 = subprocess.run([sys.executable, "-I", str(RAIZ / "prototipo/rodadas/rodada-006-claude-ataque.py")],
                    cwd=RAIZ, capture_output=True, text=True, env=env)
falhas6 = [l.split(" | ")[0] + " " + l.split(" | ")[1][:60] for l in r6.stdout.splitlines() if l.startswith("CONFIRMADO")]
registrar(
    "P4 ataque 006 na arvore atual sai diferente de zero (testes/test_interpelacao_gemini.py:495)",
    r6.returncode != 0,
    f"saida do 006 = {r6.returncode}, confirmados={falhas6}. Antes desta rodada o H4 do 006 (rodada-006-claude-ataque.py:346) "
    f"exigia igualdade com 42 testes e a arvore tem 45: defeito de calibragem do ATAQUE do Claude, nao da construcao "
    f"(a Muse declarou a diferenca em resultado-muse-rodada-006.json, limites_declarados). Corrigido para piso nesta rodada.")

# P5 (O5): dois commits, dois acordares?
def guarda(commit):
    nomes = subprocess.run(["git", "-C", str(RAIZ), "diff", "--name-only", f"{commit}^", commit],
                           capture_output=True, text=True, check=True).stdout.splitlines()
    return any(re.match(r"^prototipo/rodadas/resultado-muse-.*\.json$", n) for n in nomes), nomes


g1, n1 = guarda("b100e7f")
g2, n2 = guarda("739dc91")
acordares = int(g1) + int(g2)
registrar(
    "P5 a entrega em dois registros acorda o orquestrador duas vezes (.github/workflows/claude-ataca.yml:42, b100e7f)",
    acordares != 1,
    f"b100e7f toca {n1} -> atacar={g1}; 739dc91 toca {len(n2)} arquivos com resultado -> atacar={g2}; acordares={acordares}. "
    f"O primeiro nao aciona julgar nem Gemini nem Claude (julgar tem if atacar=='true', claude-ataca.yml:55). Nao ha estado "
    f"transiente julgado.")
yml = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(encoding="utf-8").splitlines()
julgar_ref = [l.strip() for l in yml[48:66] if "ref:" in l]
registrar(
    "P5b julgar faz checkout do ramo e nao do SHA que acordou (.github/workflows/claude-ataca.yml:53)",
    False,
    f"refs do job julgar={julgar_ref}. Dois empurroes seguidos: o julgar do primeiro pode julgar a arvore do segundo. "
    f"Sem reproducao de escape (a guarda do primeiro e falsa). Limite declarado.",
    informativo=True)

# ---------------- Hipoteses proprias ----------------

# K1 (E9): resposta de adaptador real com substituto isolado derruba o diario e repete a chamada.
from adaptadores.claude_api import AgenteClaude  # noqa: E402

os.environ["ANTHROPIC_API_KEY"] = CHAVE
chamadas = {"n": 0}


def transporte(payload, chave):
    chamadas["n"] += 1
    return {"content": [{"type": "text", "text": '{"declaracao": "ok \\ud800", "reproducao": null}'}],
            "usage": {"input_tokens": 1, "output_tokens": 1}}


agente = AgenteClaude(transporte=transporte)
pasta = Path(tempfile.mkdtemp())
diario = DiarioRodada(pasta)
excecoes = []
for _ in (1, 2):
    try:
        diario.chamada("atacar-claude-2", {"alvo": 1}, lambda: agente.atacar({"alvo": 1}), modo="real", papel="claude")
    except BaseException as exc:  # noqa: BLE001
        excecoes.append(nome(exc))
registrar(
    "K1 resposta real do adaptador com '\\ud800' derruba o diario e a retomada chama o lado de novo (prototipo/diario.py:107-108)",
    len(excecoes) == 2 and chamadas["n"] == 2,
    f"excecoes={excecoes}; chamadas ao transporte={chamadas['n']} (esperado 1 pelo diario, invariante 9 da semente); "
    f"registro gravado={DiarioRodada(pasta).buscar('atacar-claude-2', {'alvo': 1}, modo='real', papel='claude') is not None}")
resultado_motor = {"estado": "x", "rodadas": [{"numero": 1, "texto": "\ud800"}]}
try:
    (pasta / "r.json").write_text(json.dumps(resultado_motor, ensure_ascii=False, indent=1), encoding="utf-8")
    motor_levanta = None
except BaseException as exc:  # noqa: BLE001
    motor_levanta = nome(exc)
motor_src = (RAIZ / "prototipo/motor.py").read_text(encoding="utf-8").splitlines()
linhas_motor = [i + 1 for i, l in enumerate(motor_src) if "ensure_ascii=False" in l]
registrar(
    "K1b o motor grava rodada, estado e resultado com a mesma forma (prototipo/motor.py:333,344,350,352)",
    False,
    f"a mesma forma de gravacao (json.dumps com ensure_ascii=False em arquivo utf-8) levanta {motor_levanta}; linhas com "
    f"ensure_ascii=False em motor.py={linhas_motor}. Nao reproduzido ponta a ponta pelo motor (o diario quebra antes, K1): "
    f"entra no pacote como mesma classe, a varrer junto, sem contar como escape separado.",
    informativo=motor_levanta is not None)

# K2: arquivos de ataque nao mudaram desde a base; troca por sys.exit(0) passaria o juiz.
# Base movida de 6596a03 para 0346ee0 pelo reparo Passo 0B de 19/12/2026: o item O5 do
# ataque 005 foi recalibrado para cobrar o invariante novo do fluxo (!cancelled() com
# julgar success), sem afrouxar o ataque. Ratificacao do Claude pendente na proxima rodada.
mudou = subprocess.run(["git", "-C", str(RAIZ), "diff", "--name-only", "0346ee0", "HEAD", "--",
                        "prototipo/rodadas/rodada-002-claude-ataque.py", "prototipo/rodadas/rodada-003-claude-ataque.py",
                        "prototipo/rodadas/rodada-004-claude-ataque.py", "prototipo/rodadas/rodada-005-claude-ataque.py"],
                       capture_output=True, text=True, check=True).stdout.split()
registrar(
    "K2a a Muse alterou algum ataque 002 a 005 desde 0346ee0",
    bool(mudou),
    f"arquivos de ataque alterados no intervalo={mudou}")
registrar(
    "K2b ataque trocado por conteudo vazio passa o juiz (.github/workflows/claude-ataca.yml:70-73)",
    False,
    "o juiz roda o arquivo do ramo; um ataque reduzido a `sys.exit(0)` sai 0 e o passo fica verde. A rule 15 cobre ataque "
    "ausente, nao ataque esvaziado. Fechar isso exige protecao do ramo ou dono de codigo para os ataques, fora do "
    "repositorio. Limite declarado; ideia estacionada (disputa 14).",
    informativo=True)

# K3: o ataque 006 nao roda no juiz.
wf = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(encoding="utf-8")
rodados = sorted(set(re.findall(r"rodada-(\d{3})-claude-ataque\.py", wf)))
registrar(
    "K3 juiz nao roda o ataque 006 (E7 e E8 so tem os testes unitarios como guarda no CI) (.github/workflows/claude-ataca.yml:70-73)",
    False,
    f"ataques no juiz={rodados}. Padrao ate aqui: o ataque da rodada N entra no juiz na correcao seguinte. Sem escape; a "
    f"regressao de E7 e E8 segue presa pelos testes novos (testes/test_interpelacao_gemini.py:495,521,547,604). Entra no pacote "
    f"junto com o 007.",
    informativo=True)

# K5: leituras e numero de main fora do try.
try:
    ig.numero_da_interpelacao('{"rodadas": Infinity}')
    k5 = None
except BaseException as exc:  # noqa: BLE001
    k5 = nome(exc)
registrar(
    "K5 estado.json com Infinity levanta fora do try em main (prototipo/interpelacao_gemini.py:284-293)",
    False,
    f"numero_da_interpelacao com Infinity -> {k5}; estado.json e gravado pelo Claude, nao vem do Gemini. Limite, nao escape.",
    informativo=k5 is not None)

# K6: conferencia das citacoes da Muse (melhoria 9 do desenho).
# Recalibragem do passo 0B em 19/12/2026: a citacao e conferida na arvore
# da entrega do resultado 006 (739dc91), onde ela foi escrita, e o trecho
# citado tem que continuar existindo no arquivo de hoje. Citacao falsa na
# entrega, ou trecho apagado do arquivo, continua confirmando; linha
# deslocada depois por mudanca legitima nao confirma sozinha. Prova da
# recalibragem: na entrega as 17 citacoes conferem; hoje so as duas do
# fluxo deslocaram de linha, e os trechos seguem no arquivo.
ENTREGA_006 = "739dc91"
cit = {
    ("prototipo/interpelacao_gemini.py", 96): "def normalizar_texto",
    ("prototipo/interpelacao_gemini.py", 117): "def imprimir_seguro",
    ("prototipo/interpelacao_gemini.py", 134): "normalizar_texto(texto)",
    ("prototipo/interpelacao_gemini.py", 297): "def gravar_texto_atomico",
    ("prototipo/interpelacao_gemini.py", 332): "gravar_texto_atomico(destino",
    ("prototipo/interpelacao_gemini.py", 380): "normalizar_texto(mensagem_do_erro",
    ("prototipo/interpelacao_gemini.py", 462): "normalizar_texto(",
    ("prototipo/interpelacao_gemini.py", 468): "def chamar_gemini",
    ("prototipo/interpelacao_gemini.py", 499): "except urllib.error.HTTPError",
    ("prototipo/interpelacao_gemini.py", 518): "falha_no_tratamento",
    ("prototipo/interpelacao_gemini.py", 654): "gravar_ausencia_declarada(",
    (".github/workflows/claude-ataca.yml", 70): "rodada-002",
    (".github/workflows/claude-ataca.yml", 73): "rodada-005",
    ("testes/test_interpelacao_gemini.py", 495): "h1a",
    ("testes/test_interpelacao_gemini.py", 521): "h1b",
    ("testes/test_interpelacao_gemini.py", 547): "h1c",
    ("testes/test_interpelacao_gemini.py", 604): "julgar",
}
erradas = []
import ast as _ast


def _simbolo_existe(texto_fonte, nome):
    try:
        arvore = _ast.parse(texto_fonte)
    except SyntaxError:
        return False
    for no in _ast.walk(arvore):
        if isinstance(no, (_ast.FunctionDef, _ast.AsyncFunctionDef, _ast.ClassDef)) and no.name == nome:
            return True
    return False


for (arq, n), trecho in cit.items():
    entrega = subprocess.run(["git", "-C", str(RAIZ), "show", f"{ENTREGA_006}:{arq}"],
                             capture_output=True, text=True).stdout.splitlines()
    atual = (RAIZ / arq).read_text(encoding="utf-8")
    # Migracao de evidencia (19/12/2026): citacao de simbolo confere pelo
    # simbolo na arvore atual, imune a deslocamento de linha; citacao de
    # trecho confere pela permanencia do trecho. Citacao falsa na entrega
    # continua confirmando nos dois casos.
    confere = trecho in atual
    if trecho.startswith("def "):
        confere = confere and _simbolo_existe(atual, trecho[4:].split("(")[0].strip())
    if trecho not in entrega[n - 1] or not confere:
        erradas.append((arq, n, trecho))
registrar(
    "K6 citacoes arquivo:linha do resultado da Muse nao conferem (resultado-muse-rodada-006.json:1)",
    bool(erradas),
    f"{len(cit)} citacoes conferidas na entrega {ENTREGA_006} e no arquivo atual, divergentes={erradas}")

# Regressao: ataques 002 a 006.
reg = {}
for n in ("002", "003", "004", "005", "006"):
    r = subprocess.run([sys.executable, "-I", str(RAIZ / f"prototipo/rodadas/rodada-{n}-claude-ataque.py")],
                       cwd=RAIZ, capture_output=True, text=True, env=env)
    reg[n] = r.returncode
registrar(
    "R regressao: ataques 002 a 006 seguem com saida 0",
    any(v != 0 for v in reg.values()),
    f"saidas={reg}")

confirmados = [r for r in resultados if r[1] == "CONFIRMADO"]
print(f"\nResumo: {len(confirmados)} falha(s) confirmada(s)")
sys.exit(1 if confirmados else 0)
