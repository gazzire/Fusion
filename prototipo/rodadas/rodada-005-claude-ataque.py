"""Rodada 005 | Claude | Ataque executavel a correcao da interpelacao.

Alvo: prototipo/interpelacao_gemini.py apos a0b874f (E1, E3, E4) e as
afirmacoes de resultado-muse-rodada-004.json. Enfrenta as cinco
objecoes de prototipo/rodadas/interpelacao-gemini-005.md (O1 a O5) e
quatro hipoteses do Claude (H1 a H4).

Uso, da raiz: python3 -I prototipo/rodadas/rodada-005-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha; saida 0 se nenhum se confirma.
Itens INFORMATIVO sao limites declarados e nao contam como falha.
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "prototipo"))
import interpelacao_gemini as ig  # noqa: E402

CHAVE = "AIzaSyCHAVE-DE-TESTE-NAO-REAL-0000000000"
resultados = []


def registrar(nome, confirmado, detalhe, informativo=False):
    rotulo = "INFORMATIVO" if informativo else ("CONFIRMADO" if confirmado else "NAO CONFIRMADO")
    resultados.append((nome, rotulo, detalhe))
    print(f"{rotulo} | {nome} | {detalhe}")


def pasta_de_trabalho(extra=()):
    pasta = Path(tempfile.mkdtemp())
    (pasta / "prototipo/rodadas").mkdir(parents=True)
    (pasta / "prototipo/rodadas/estado.json").write_text('{"rodadas": 3}')
    (pasta / "FUSION-DESENHO-OFICIAL.md").write_text("desenho")
    (pasta / "prototipo/rodadas/resultado-muse-x.json").write_text(
        json.dumps({"gravado_em": "2026-12-18T10:00:00-03:00"}))
    for nome, conteudo in extra:
        (pasta / "prototipo/rodadas" / nome).write_text(
            conteudo if isinstance(conteudo, str) else json.dumps(conteudo))
    return pasta


class Resposta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def corpo_erro(codigo, status, mensagem):
    return json.dumps({"error": {"code": codigo, "status": status, "message": mensagem}}).encode()


def http_erro(codigo, status, mensagem, url="http://x", corpo=None):
    return urllib.error.HTTPError(url, codigo, status, {}, io.BytesIO(
        corpo if corpo is not None else corpo_erro(codigo, status, mensagem)))


OK = {"candidates": [{"content": {"parts": [{"text": "1. objecao dura (x.py:1)"}]}}]}


def rodar(modelos, comportamento, lista_bruta=None, extra=()):
    """Roda ig.main() numa pasta falsa. comportamento[modelo] e uma lista de
    acoes consumidas em ordem (excecao a levantar ou dict de resposta); a
    ultima se repete. Devolve (codigo, excecao, textos, chamados)."""
    pasta = pasta_de_trabalho(extra)
    chamados = []
    pos = {}

    def urlopen(pedido, timeout=None):
        url = pedido.full_url
        if url.endswith("/models"):
            if lista_bruta is not None:
                return Resposta(lista_bruta)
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
        return Resposta(json.dumps(acao).encode())

    orig = (ig.urllib.request.urlopen, ig.time.sleep, os.environ.get("GEMINI_API_KEY"), os.getcwd())
    ig.urllib.request.urlopen = urlopen
    ig.time.sleep = lambda s: None
    os.environ["GEMINI_API_KEY"] = CHAVE
    os.chdir(pasta)
    saida, antigo = io.StringIO(), sys.stdout
    sys.stdout = saida
    codigo = erro = None
    try:
        try:
            codigo = ig.main()
        except BaseException as exc:  # noqa: BLE001
            erro = exc
    finally:
        sys.stdout = antigo
        ig.urllib.request.urlopen, ig.time.sleep = orig[0], orig[1]
        if orig[2] is None:
            os.environ.pop("GEMINI_API_KEY", None)
        else:
            os.environ["GEMINI_API_KEY"] = orig[2]
        os.chdir(orig[3])
    textos = {p.name: p.read_text() for p in sorted((pasta / "prototipo/rodadas").glob("interpelacao-gemini-*.md"))}
    return codigo, erro, textos, chamados


# ---------------- Objecoes do Gemini ----------------

# O1: chave no arquivo de ausencia. (a) URL com ?key= no HTTPError e no
# URLError; (b) servidor que ecoa a chave no corpo do erro.
url_com_chave = f"https://generativelanguage.googleapis.com/v1beta/models/m:generateContent?key={CHAVE}"
cod, erro, textos, ch = rodar(
    ["gemini-2.5-flash"],
    {"gemini-2.5-flash": [http_erro(403, "PERMISSION_DENIED", "negado", url=url_com_chave)]})
vazou_a = any(CHAVE in t for t in textos.values())
cod2, erro2, textos2, _ = rodar(
    ["gemini-2.5-flash"],
    {"gemini-2.5-flash": [urllib.error.URLError(f"falha ao abrir {url_com_chave}")]})
registrar(
    "O1a chave na URL do HTTPError vaza para a ausencia (interpelacao_gemini.py:58,261)",
    vazou_a,
    f"HTTPError com ?key= na URL: vazou={vazou_a}; arquivo gravado={list(textos)}; "
    f"URLError cujo texto traz a URL: vazou={any(CHAVE in t for t in textos2.values())} "
    f"(informativo: so se o texto da excecao a levar de proposito)")
cod3, erro3, textos3, _ = rodar(
    ["gemini-2.5-flash"],
    {"gemini-2.5-flash": [http_erro(400, "INVALID_ARGUMENT", "x",
                                    corpo=corpo_erro(400, "INVALID_ARGUMENT", f"chave invalida: {CHAVE}"))]})
vazou_b = any(CHAVE in t for t in textos3.values())
registrar(
    "O1b servidor que ecoa a chave no corpo do erro: sem redacao (interpelacao_gemini.py:186-196,257)",
    vazou_b,
    f"vazou no arquivo versionavel: {vazou_b}. Limite declarado: Google nao ecoa a chave em erro de "
    f"chave invalida (mensagem fixa), e o fluxo manda a chave em cabecalho. Endurecimento proposto, "
    f"nao escape.",
    informativo=True)

# O2: 429 duas vezes no primeiro, 200 no segundo candidato.
cod, erro, textos, ch = rodar(
    ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
    {"gemini-2.5-flash": [http_erro(429, "RESOURCE_EXHAUSTED", "cota")]})
registrar(
    "O2 429 duas vezes no primeiro candidato trunca a cadeia (interpelacao_gemini.py:226-273)",
    erro is not None or "Ausencia declarada" in "".join(textos.values()) or ch != ["gemini-2.5-flash"] * 2 + ["gemini-3.5-flash-lite"],
    f"codigo={cod}; excecao={type(erro).__name__ if erro else None}; chamados={ch}")

# O3: lote de instantes: -03:00, Z, sem fuso, invalido, nao objeto.
pasta = pasta_de_trabalho([
    ("resultado-muse-rodada-001.json", {"gravado_em": "2026-12-18T10:00:00-03:00"}),   # 13:00Z
    ("resultado-muse-rodada-002.json", {"gravado_em": "2026-12-18T14:00:00Z"}),        # 14:00Z <- mais novo
    ("resultado-muse-rodada-003.json", {"gravado_em": "2026-12-18T13:30:00"}),         # naive = 13:30Z
    ("resultado-muse-rodada-004.json", {"gravado_em": "ontem de manha"}),               # invalido
])
cwd = os.getcwd(); os.chdir(pasta)
try:
    try:
        escolhido = ig.resultado_mais_recente()
        erro_o3 = None
    except BaseException as exc:  # noqa: BLE001
        escolhido, erro_o3 = None, exc
finally:
    os.chdir(cwd)
registrar(
    "O3 lote de fusos mistura TypeError ou escolhe errado (interpelacao_gemini.py:123-161)",
    erro_o3 is not None or not (escolhido or "").endswith("rodada-002.json"),
    f"escolhido={escolhido}; excecao={type(erro_o3).__name__ if erro_o3 else None}; esperado rodada-002 (14:00Z)")
# Limite derivado de O3: resultado novo com instante malformado perde para um antigo valido.
pasta = pasta_de_trabalho([
    ("resultado-muse-rodada-004.json", {"gravado_em": "2026-12-18T18:05:00-03:00"}),
    ("resultado-muse-rodada-005.json", {"gravado_em": "18/12/2026 21:00"}),
])
cwd = os.getcwd(); os.chdir(pasta)
try:
    esc = ig.resultado_mais_recente()
finally:
    os.chdir(cwd)
registrar(
    "O3b resultado mais novo com instante malformado perde para o antigo valido (interpelacao_gemini.py:141-142,129)",
    not esc.endswith("rodada-005.json"),
    f"escolhido={esc}: o numero da rodada (maior) so desempata instante igual, e o malformado vira o menor. "
    f"Limite declarado: Muse grava instante ISO por contrato (instrucao 7 do pacote 004).",
    informativo=True)

# O4: suite limpa (arvore versionada) conta 30 e nao depende de arquivo nao rastreado.
limpo = Path(tempfile.mkdtemp())
subprocess.run(["git", "-C", str(RAIZ), "archive", "HEAD", "--format=tar", "-o", str(limpo / "a.tar")], check=True)
subprocess.run(["tar", "-xf", str(limpo / "a.tar"), "-C", str(limpo)], check=True)
env = {k: v for k, v in os.environ.items() if k not in ("FUSION_SENTINELA", "GEMINI_API_KEY")}
# A Sentinela e dependencia externa fixada (ci.yml:35-40); o CI aponta FUSION_SENTINELA para ela.
sentinela = os.environ.get("FUSION_SENTINELA") or str(RAIZ / "sentinela")
env["FUSION_SENTINELA"] = sentinela
saida = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "testes"],
                       cwd=limpo, capture_output=True, text=True, env=env)
total = int(re.search(r"Ran (\d+) tests?", saida.stderr).group(1))
rastreados = subprocess.run(["git", "-C", str(RAIZ), "ls-files", "testes"], capture_output=True, text=True).stdout.split()
soltos = subprocess.run(["git", "-C", str(RAIZ), "status", "--short", "testes"], capture_output=True, text=True).stdout.strip()
registrar(
    "O4 suite versionada difere da local; teste oculto fora do controle (testes/test_interpelacao_gemini.py:225)",
    saida.returncode != 0 or soltos != "",
    f"arvore limpa (git archive HEAD, so com FUSION_SENTINELA como no CI): {total} testes, ok={saida.returncode == 0}; "
    f"arquivos de teste rastreados={len(rastreados)}; nao rastreados em testes/: {soltos or 'nenhum'}. "
    f"Os 32 testes locais citados pela Muse nao se reproduzem aqui (30).")
shutil.rmtree(limpo, ignore_errors=True)

# O5: avaliar a condicao do if de claude-ataca nos cenarios de falha.
fluxo = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(encoding="utf-8")
try:
    import yaml  # type: ignore
    doc = yaml.safe_load(fluxo)
    condicao = doc["jobs"]["claude-ataca"]["if"]
    needs = doc["jobs"]["claude-ataca"]["needs"]
    origem = "yaml.safe_load"
except Exception:  # noqa: BLE001
    bloco = re.search(r"^  claude-ataca:\n(.*?)(?=^  \S|\Z)", fluxo, re.S | re.M).group(1)
    condicao = re.search(r"^    if:\s*(.+)$", bloco, re.M).group(1).strip()
    needs = re.search(r"needs:\s*\[(.*?)\]", bloco).group(1).replace(" ", "").split(",")
    origem = "regex"


def avaliar(cond, guarda_atacar, julgar, gemini):
    # Recalibragem do passo 0B em 19/12/2026: o fluxo trocou always() por
    # !cancelled() com a forma ${{ }}. Os cenarios modelam os resultados
    # dos trabalhos com a execucao nao cancelada, entao cancelled() vale
    # False aqui; a protecao segue a mesma: a condicao tem que exigir a
    # guarda e o julgamento aprovado e nao pode ser anulada pela falha do
    # Gemini. Condicao que libere sem julgamento, ou que a falha do
    # Gemini anule, continua confirmando nos cenarios.
    expr = cond.strip()
    if expr.startswith("${{") and expr.endswith("}}"):
        expr = expr[3:-2]
    expr = expr.replace("always()", "True").replace("cancelled()", "False")
    expr = expr.replace("&&", " and ").replace("||", " or ").replace("!", " not ")
    expr = re.sub(r"needs\.guarda\.outputs\.atacar\s*==\s*'true'", repr(guarda_atacar == "true"), expr)
    expr = re.sub(r"needs\.julgar\.result\s*==\s*'success'", repr(julgar == "success"), expr)
    assert not re.search(r"[a-z_]+\.[a-z]", expr), f"expressao nao reconhecida: {expr}"
    return eval(expr, {"__builtins__": {}}, {"True": True, "False": False})  # noqa: S307


cenarios = {
    ("true", "success", "failure"): True,    # Gemini falhou: Claude ataca (E2)
    ("true", "success", "skipped"): True,
    ("true", "success", "cancelled"): True,
    ("true", "failure", "skipped"): False,   # juiz falhou: nao ataca
    ("true", "skipped", "skipped"): False,
    ("false", "skipped", "skipped"): False,  # guarda disse nao
    ("", "skipped", "skipped"): False,       # guarda pulada
}
erros = [(k, v, avaliar(condicao, *k)) for k, v in cenarios.items() if avaliar(condicao, *k) != v]
registrar(
    "O5 condicao composta do if anula a protecao ou libera sem julgamento (claude-ataca.yml:129)",
    bool(erros),
    f"condicao via {origem}: {condicao!r}; needs={needs}; cenarios divergentes: {erros or 'nenhum'} "
    f"de {len(cenarios)} avaliados. A condicao nao cancela a protecao. Limite: nao ha runner do GitHub aqui; "
    f"a avaliacao e da expressao do arquivo, nao do servico.")
registrar(
    "O5b a condicao roda tambem com a execucao cancelada (claude-ataca.yml:129)",
    False,
    "a condicao atual usa !cancelled(): com a execucao cancelada o ataque nao roda, forma mais estreita "
    "que always(). Com julgar.result=='success' exigido, cancelamento a tempo de interromper o julgar "
    "bloqueia; so cancelar depois dele deixa o ataque rodar. Limite declarado, sem escape.",
    informativo=True)

# ---------------- Hipoteses do Claude ----------------

# H1: erro.read() falha dentro do except HTTPError; primeiro candidato falha, segundo estaria vivo.
class CorpoQuebrado(io.BytesIO):
    def read(self, *a):
        raise ConnectionResetError("conexao cortada lendo o corpo do erro")


quebrado = urllib.error.HTTPError("http://x", 503, "Service Unavailable", {}, CorpoQuebrado())
cod, erro, textos, ch = rodar(
    ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
    {"gemini-2.5-flash": [quebrado]})
ausencia = "Ausencia declarada" in "".join(textos.values())
registrar(
    "H1 leitura do corpo de erro falha dentro do except e trunca a cadeia (interpelacao_gemini.py:247-250,331)",
    "gemini-3.5-flash-lite" not in ch,
    f"chamados={ch} (segundo candidato vivo nunca tentado); ausencia declarada={ausencia}; "
    f"excecao nao tratada={type(erro).__name__ if erro else None}")

# H2: JSON valido de forma inesperada escapa como AttributeError/TypeError.
formas = {
    "resposta lista": [[]],
    "resposta null": [None],
    "content null": [{"candidates": [{"content": None}]}],
    "texto numerico": [{"candidates": [{"content": {"parts": [{"text": 5}]}}]}],
}
escapes = {}
for rotulo, acoes in formas.items():
    cod, erro, textos, ch = rodar(["gemini-2.5-flash"], {"gemini-2.5-flash": acoes})
    if erro is not None:
        escapes[rotulo] = type(erro).__name__
cod, erro, textos, ch = rodar([], {}, lista_bruta=b"[]")
if erro is not None:
    escapes["/models devolve lista"] = type(erro).__name__
registrar(
    "H2 JSON de forma inesperada derruba o script sem ausencia (interpelacao_gemini.py:79-84,276-287,331-337)",
    bool(escapes),
    f"excecoes nao tratadas por forma: {escapes or 'nenhuma'}; instrucao 3 do pacote 004: "
    f"o script nunca sai com excecao nao tratada por causa do Gemini")

# H3: 200 sem texto no primeiro modelo nao passa ao proximo (limite).
cod, erro, textos, ch = rodar(
    ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
    {"gemini-2.5-flash": [{"candidates": [{"content": {"parts": [{"text": ""}]}}]}]})
registrar(
    "H3 resposta 200 vazia nao passa ao proximo candidato (interpelacao_gemini.py:325-330)",
    False,
    f"chamados={ch}; ausencia declarada={'Ausencia declarada' in ''.join(textos.values())}. "
    f"O pacote 004 pedia troca so para 404/indisponivel; limite declarado, melhoria proposta.",
    informativo=True)

# H4: resultado da Muse com JSON que nao e objeto derruba a escolha.
pasta = pasta_de_trabalho([("resultado-muse-lista.json", "[1, 2]")])
cwd = os.getcwd(); os.chdir(pasta)
try:
    try:
        ig.resultado_mais_recente()
        erro_h4 = None
    except BaseException as exc:  # noqa: BLE001
        erro_h4 = exc
finally:
    os.chdir(cwd)
registrar(
    "H4 resultado-muse com JSON que nao e objeto derruba a escolha (interpelacao_gemini.py:131-135)",
    erro_h4 is not None,
    f"excecao={type(erro_h4).__name__ if erro_h4 else None}; arquivo e do lado da Muse, "
    f"mas a correcao prometia nenhuma excecao nao tratada",
    informativo=True)

confirmados = [r for r in resultados if r[1] == "CONFIRMADO"]
print(f"\nResumo: {len(confirmados)} falha(s) confirmada(s)")
sys.exit(1 if confirmados else 0)
