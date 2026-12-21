"""Rodada 004 | Claude | Ataque executavel a construcao da Muse.

Alvo: correcao da interpelacao do Gemini (resultado-muse-correcao-gemini.json,
commit 32b1abf) e as afirmacoes do resultado da Muse sobre ela.
A correcao do B1 (diario por modo) segue coberta por rodada-003-claude-ataque.py.

Uso, da raiz: python3 -I prototipo/rodadas/rodada-004-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha; saida 0 se nenhum se confirma.
Itens INFORMATIVO nao contam como falha.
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

resultados = []


def registrar(nome, confirmado, detalhe, informativo=False):
    rotulo = "INFORMATIVO" if informativo else ("CONFIRMADO" if confirmado else "NAO CONFIRMADO")
    resultados.append((nome, rotulo, detalhe))
    print(f"{rotulo} | {nome} | {detalhe}")


def pasta_de_trabalho(extra_resultados=()):
    """Pasta temporaria com a estrutura que o script le (caminhos relativos)."""
    pasta = Path(tempfile.mkdtemp())
    (pasta / "prototipo/rodadas").mkdir(parents=True)
    (pasta / "prototipo/rodadas/estado.json").write_text('{"rodadas": 3}')
    (pasta / "FUSION-DESENHO-OFICIAL.md").write_text("desenho")
    for nome, conteudo in extra_resultados:
        (pasta / "prototipo/rodadas" / nome).write_text(json.dumps(conteudo))
    return pasta


class Resposta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_erro(codigo, status, mensagem):
    corpo = json.dumps({"error": {"code": codigo, "status": status, "message": mensagem}}).encode()
    return urllib.error.HTTPError("http://x", codigo, status, {}, io.BytesIO(corpo))


def com_servidor_falso(funcao, lista_de_modelos, falha_por_modelo, depois=None):
    """Troca urlopen: GET /models devolve a lista; POST em modelo que falha
    levanta o erro; POST em outro modelo devolve texto."""
    chamados = []

    def urlopen(pedido, timeout=None):
        url = pedido.full_url
        if url.endswith("/models"):
            modelos = [{"name": f"models/{m}", "supportedGenerationMethods": ["generateContent"]}
                       for m in lista_de_modelos]
            return Resposta(json.dumps({"models": modelos}).encode())
        modelo = re.search(r"/models/([^:]+):generateContent", url).group(1)
        chamados.append(modelo)
        if modelo in falha_por_modelo:
            raise falha_por_modelo[modelo]
        corpo = {"candidates": [{"content": {"parts": [{"text": "1. objecao dura (x.py:1)"}]}}]}
        return Resposta(json.dumps(corpo).encode())

    original_urlopen, original_sleep = ig.urllib.request.urlopen, ig.time.sleep
    ig.urllib.request.urlopen = urlopen
    ig.time.sleep = lambda s: None
    os.environ["GEMINI_API_KEY"] = "chave-de-teste"
    try:
        return funcao(), chamados
    finally:
        ig.urllib.request.urlopen, ig.time.sleep = original_urlopen, original_sleep


def rodar_main(pasta):
    cwd = os.getcwd()
    os.chdir(pasta)
    try:
        saida = io.StringIO()
        antigo, sys.stdout = sys.stdout, saida
        try:
            try:
                codigo = ig.main()
                erro = None
            except BaseException as exc:  # noqa: BLE001
                codigo, erro = None, exc
        finally:
            sys.stdout = antigo
        arquivos = sorted(p.name for p in (Path(pasta) / "prototipo/rodadas").glob("interpelacao-gemini-*.md"))
        textos = {n: (Path(pasta) / "prototipo/rodadas" / n).read_text() for n in arquivos}
        return codigo, erro, textos
    finally:
        os.chdir(cwd)


MENSAGEM_404 = ("This model models/gemini-2.5-flash is no longer available to new users. "
                "Please update your code to use models/gemini-3.5-flash-lite")

# G1: o modelo da lista que a conta lista mas recusa (404) nao e trocado.
pasta = pasta_de_trabalho([("resultado-muse-x.json", {"gravado_em": "2026-12-18T10:00:00-03:00"})])
(_, erro, textos), chamados = com_servidor_falso(
    lambda: rodar_main(pasta),
    ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
    {"gemini-2.5-flash": http_erro(404, "NOT_FOUND", MENSAGEM_404)},
)
ausencia = any("Ausencia declarada" in t for t in textos.values())
registrar(
    "G1 modelo listado mas recusado nao e trocado (interpelacao_gemini.py:58-63,206-220)",
    ausencia and chamados == ["gemini-2.5-flash"],
    f"modelos chamados: {chamados}; ausencia declarada: {ausencia}; "
    f"modelo vivo na mesma conta (gemini-3.5-flash-lite) nunca tentado",
)

# G2: o fluxo nao tem funcao de estado, claude-ataca fica pulado se o Gemini falha.
fluxo = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(encoding="utf-8")
bloco = re.search(r"^  claude-ataca:\n(.*?)(?=^  \S|\Z)", fluxo, re.S | re.M).group(1)
condicao = re.search(r"^    if:\s*(.+)$", bloco, re.M).group(1)
sem_funcao = not re.search(r"always\(\)|!cancelled\(\)|failure\(\)", condicao)
registrar(
    "G2 claude-ataca sem always()/!cancelled() pula se gemini-interpela falha (claude-ataca.yml:98-100)",
    sem_funcao and "gemini-interpela" in bloco.split("steps:")[0],
    f"if do trabalho: {condicao!r}; o resultado da Muse afirma o contrario",
)

# G3: erro de leitura e RuntimeError de escolher_modelo escapam do tratamento.
pasta = pasta_de_trabalho([("resultado-muse-x.json", {"gravado_em": "2026-12-18T10:00:00-03:00"})])
(codigo, erro, textos), _ = com_servidor_falso(
    lambda: rodar_main(pasta), ["gemini-2.5-flash"],
    {"gemini-2.5-flash": ConnectionResetError("conexao cortada")},
)
registrar(
    "G3a conexao cortada na leitura vira excecao nao tratada (interpelacao_gemini.py:221)",
    erro is not None and not textos,
    f"excecao: {type(erro).__name__ if erro else None}; arquivo de ausencia: {list(textos)}",
)
pasta = pasta_de_trabalho([("resultado-muse-x.json", {"gravado_em": "2026-12-18T10:00:00-03:00"})])
(codigo, erro, textos), _ = com_servidor_falso(lambda: rodar_main(pasta), ["text-embedding-004"], {})
registrar(
    "G3b conta sem modelo flash com generateContent derruba o script (interpelacao_gemini.py:64)",
    isinstance(erro, RuntimeError) and not textos,
    f"excecao: {type(erro).__name__ if erro else None}; arquivo de ausencia: {list(textos)}",
)

# G4: instante comparado como texto, fusos misturados escolhem o resultado errado.
pasta = pasta_de_trabalho([
    ("resultado-muse-antigo.json", {"gravado_em": "2026-12-18T19:00:00+00:00"}),   # 16:00 -03
    ("resultado-muse-novo.json", {"gravado_em": "2026-12-18T16:30:00-03:00"}),     # 19:30 +00
])
cwd = os.getcwd(); os.chdir(pasta)
try:
    escolhido = ig.resultado_mais_recente()
finally:
    os.chdir(cwd)
registrar(
    "G4 fusos misturados escolhem o resultado mais antigo (interpelacao_gemini.py:76-100)",
    escolhido.endswith("antigo.json"),
    f"escolhido: {escolhido} (o mais recente de verdade e resultado-muse-novo.json)",
)

# G5 (informativo): contagem de testes declarada vs real; teste da interpelacao.
saida = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "testes"],
                       cwd=RAIZ, capture_output=True, text=True)
total = int(re.search(r"Ran (\d+) tests?", saida.stderr).group(1))
registrar(
    "G5 contagem de testes: Muse declarou 25 (resultado-muse-melhorias-processo.json:12)",
    total != 25,
    f"real: {total}; suite ok: {saida.returncode == 0}",
    informativo=True,
)
tem_teste = any("interpelacao_gemini" in p.read_text(encoding="utf-8") for p in (RAIZ / "testes").glob("*.py"))
registrar(
    "G6 os seis casos da prova da interpelacao nao estao no ramo (testes/)",
    not tem_teste,
    f"teste que cobre interpelacao_gemini no ramo: {tem_teste}",
    informativo=True,
)

confirmados = [r for r in resultados if r[1] == "CONFIRMADO"]
print(f"\nResumo: {len(confirmados)} falha(s) confirmada(s)")
sys.exit(1 if confirmados else 0)
