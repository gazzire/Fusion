"""Rodada 006 | Claude | Ataque a correcao E5/E6 da interpelacao do Gemini.

Alvo: prototipo/interpelacao_gemini.py apos 6738d78, .github/workflows/
claude-ataca.yml apos 4ac5ca4 e resultado-muse-rodada-005.json. Enfrenta as
cinco objecoes de prototipo/rodadas/interpelacao-gemini-006.md (O1 a O5) e
as hipoteses do Claude (H1 a H5) de analise-independente-claude-006.md.

Uso, da raiz: python3 -I prototipo/rodadas/rodada-006-claude-ataque.py
Saida 1 se algum ataque CONFIRMA falha; 0 se nenhum se confirma.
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


def pasta_de_trabalho():
    pasta = Path(tempfile.mkdtemp())
    (pasta / "prototipo/rodadas").mkdir(parents=True)
    (pasta / "prototipo/rodadas/estado.json").write_text('{"rodadas": 3}')
    (pasta / "FUSION-DESENHO-OFICIAL.md").write_text("desenho")
    (pasta / "prototipo/rodadas/resultado-muse-x.json").write_text(
        json.dumps({"gravado_em": "2026-12-18T10:00:00-03:00"}))
    return pasta


class Resposta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def corpo_erro_bruto(mensagem_json_cru):
    """Corpo de erro JSON com a mensagem ja em JSON cru (permite escape \\ud800)."""
    return ('{"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": '
            + mensagem_json_cru + '}}').encode()


def http_erro(codigo, corpo):
    return urllib.error.HTTPError("http://x", codigo, "s", {}, io.BytesIO(corpo))


OK = {"candidates": [{"content": {"parts": [{"text": "1. objecao dura (x.py:1)"}]}}]}


def rodar(modelos, comportamento, lista=None, chave=CHAVE, stdout_estrito=False, bruto=None):
    """Roda ig.main() numa pasta falsa. comportamento[modelo]: acoes em ordem
    (excecao a levantar, dict de resposta ou bytes brutos); a ultima se repete.
    Devolve (codigo, excecao, textos, chamados)."""
    pasta = pasta_de_trabalho()
    chamados, pos, listagens = [], {}, [0]

    def urlopen(pedido, timeout=None):
        url = pedido.full_url
        if url.endswith("/models") or "/models?" in url:
            listagens[0] += 1
            if lista is not None:
                acao = lista[min(listagens[0] - 1, len(lista) - 1)]
                if isinstance(acao, BaseException):
                    raise acao
                return Resposta(json.dumps(acao).encode())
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

    orig = (ig.urllib.request.urlopen, ig.time.sleep, os.environ.get("GEMINI_API_KEY"), os.getcwd())
    ig.urllib.request.urlopen = urlopen
    ig.time.sleep = lambda s: None
    if chave is None:
        os.environ.pop("GEMINI_API_KEY", None)
    else:
        os.environ["GEMINI_API_KEY"] = chave
    os.chdir(pasta)
    antigo = sys.stdout
    if stdout_estrito:
        # como o runner do GitHub: utf-8 com errors=strict
        sys.stdout = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", errors="strict")
    else:
        sys.stdout = io.StringIO()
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
    textos = {}
    for p in sorted((pasta / "prototipo/rodadas").glob("interpelacao-gemini-*.md")):
        textos[p.name] = p.read_bytes().decode("utf-8", "replace")
    return codigo, erro, textos, chamados


def nome(e):
    return f"{type(e).__name__}: {e}" if e else None


# ---------------- Objecoes do Gemini ----------------

# O1: fechamento de disputa pela construtora. Governanca: o registro nao guarda quem fechou.
from disputas import RegistroDisputas  # noqa: E402
import inspect  # noqa: E402
assinatura = list(inspect.signature(RegistroDisputas.fechar).parameters)
disputas = json.loads((RAIZ / "prototipo/rodadas/disputas.json").read_text(encoding="utf-8"))["disputas"]
d78 = {d["numero"]: d for d in disputas if d["numero"] in (7, 8)}
registrar(
    "O1 disputas 7 e 8 fechadas pela Muse sem ataque do Claude (prototipo/rodadas/disputas.json:1)",
    False,
    f"o pacote 005 mandou fechar com reproducao citada (pacote-muse.json, campo disputas); estado agora "
    f"{ {n: d['estado'] for n, d in d78.items()} }; a reproducao citada e o ataque 005, que roda aqui com saida 0 "
    f"(ver H-regressao abaixo). Ratificado por este ataque. Nao e escape: a regra do desenho exige reproducao "
    f"citada, nao assinatura.")
registrar(
    "O1b o registro nao guarda quem fechou (prototipo/disputas.py:76)",
    "ator" not in assinatura and not any("fechou_por" in d for d in disputas),
    f"parametros de fechar={assinatura}; nenhum campo fechou_por nas disputas. Limite declarado: o desenho "
    f"(FUSION-DESENHO-OFICIAL.md, melhoria 1) pede reproducao citada, nao ator. Melhoria estacionada.",
    informativo=True)

# O2: redigir_chave com chave vazia, ausente, ou codificada em URL.
texto = "erro 400: parametro key=ABC invalido na linha unica"
sem_corrupcao = []
for rotulo, env, arg in (("env vazio", "", None), ("env ausente", None, None), ("arg vazio", CHAVE, ""),
                         ("env so espacos", "   ", None)):
    antigo_env = os.environ.get("GEMINI_API_KEY")
    if env is None:
        os.environ.pop("GEMINI_API_KEY", None)
    else:
        os.environ["GEMINI_API_KEY"] = env
    try:
        saida = ig.redigir_chave(texto, arg)
        sem_corrupcao.append((rotulo, saida == texto or saida == texto.replace("key=ABC", "key=[chave-omitida]")))
    except BaseException as exc:  # noqa: BLE001
        sem_corrupcao.append((rotulo, f"excecao {nome(exc)}"))
    finally:
        if antigo_env is None:
            os.environ.pop("GEMINI_API_KEY", None)
        else:
            os.environ["GEMINI_API_KEY"] = antigo_env
cod, erro, textos, ch = rodar(["gemini-2.5-flash"], {"gemini-2.5-flash": [http_erro(403, corpo_erro_bruto('"negado"'))]},
                              chave=None)
registrar(
    "O2a chave vazia ou nula corrompe o texto ou levanta (prototipo/interpelacao_gemini.py:82)",
    any(v is not True for _, v in sem_corrupcao),
    f"casos={sem_corrupcao} (a guarda `if valor:` em interpelacao_gemini.py:82 evita replace('')); "
    f"main sem chave: codigo={cod}, excecao={nome(erro)}, chamados={ch}")
# percent-encoding: so e possivel para chave com caractere reservado; chave real do Google e [A-Za-z0-9_-].
from urllib.parse import quote  # noqa: E402
chave_reservada = "AIza+ab/cd=ef"
eco = f"endereco recusado: https://x/v1?key={quote(chave_reservada, safe='')}&a=1; corpo: {quote(chave_reservada, safe='')}"
saida_eco = ig.redigir_chave(eco, chave_reservada)
chave_real_codificada = quote(CHAVE, safe="") == CHAVE
registrar(
    "O2b chave percent-encoded vaza (prototipo/interpelacao_gemini.py:84-86)",
    False,
    f"em endereco `?key=` a regex redige qualquer forma (saida sem a chave codificada na URL: "
    f"{quote(chave_reservada, safe='') not in saida_eco.split('corpo:')[0]}); no corpo, chave com caractere reservado "
    f"codificada passa: {quote(chave_reservada, safe='') in saida_eco.split('corpo:')[1]}. Chave real do Google "
    f"([A-Za-z0-9_-]) nao muda ao codificar: {chave_real_codificada}. Nao e escape; limite declarado.",
    informativo=quote(chave_reservada, safe="") in saida_eco.split("corpo:")[1])

# O3: bloqueio do pedido encerra a cadeia; segundo candidato responderia 200.
bloqueio = {"promptFeedback": {"blockReason": "SAFETY"}}
cod, erro, textos, ch = rodar(["gemini-2.5-flash", "gemini-3.5-flash-lite"],
                              {"gemini-2.5-flash": [bloqueio]})
parou = ch == ["gemini-2.5-flash"]
registrar(
    "O3 bloqueio do pedido encerra a cadeia sem tentar o segundo candidato (prototipo/interpelacao_gemini.py:439-444)",
    erro is not None or (parou and "Ausencia declarada" not in "".join(textos.values())),
    f"chamados={ch}; excecao={nome(erro)}; ausencia declarada={'Ausencia declarada' in ''.join(textos.values())}; "
    f"o comportamento e o declarado na docstring de chamar_gemini (interpelacao_gemini.py:397). O pedido e o mesmo "
    f"para todo modelo; o Gemini nao traz reproducao de modelo que aceitaria um pedido bloqueado em outro. "
    f"Sem escape: ausencia declarada com o motivo.",
    informativo=parou)

# O4: ataque legado ausente: o juiz fica verde?
fluxo = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(encoding="utf-8")
bloco = re.search(r"python -m unittest discover -s testes\n(.*?)\n\n  gemini-interpela:", fluxo, re.S).group(1)
linhas = [re.sub(r"^ {10}", "", l) for l in bloco.splitlines()]
script = "\n".join(l.replace("python -I", "echo RODARIA") for l in linhas)
tmp = Path(tempfile.mkdtemp())
(tmp / "prototipo/rodadas").mkdir(parents=True)
for n in ("002", "003", "005"):  # 004 removido de proposito
    (tmp / f"prototipo/rodadas/rodada-{n}-claude-ataque.py").write_text("")
exec_ = subprocess.run(["bash", "-e", "-c", script], cwd=tmp, capture_output=True, text=True)
rodaram = re.findall(r"rodada-(\d+)", exec_.stdout)
registrar(
    "O4 juiz so roda ataque se o arquivo existir: ataque apagado passa verde (.github/workflows/claude-ataca.yml:76-78)",
    exec_.returncode == 0 and "004" not in rodaram,
    f"script do passo 'Testes e reproducoes' (linhas 70-81) com rodada-004-claude-ataque.py removido: "
    f"saida={exec_.returncode}, ataques executados={rodaram}; nenhuma falha, nenhum aviso. "
    f"Apagar um ataque desarma o juiz sem rastro no resultado do CI.")
shutil.rmtree(tmp, ignore_errors=True)

# O5: empurrao so com o fluxo; ordem dos empurroes. Reproduz a guarda (claude-ataca.yml:42) em repositorio real.
def guarda_em(commit):
    saida = subprocess.run(["git", "-C", str(RAIZ), "diff", "--name-only", f"{commit}^", commit],
                           capture_output=True, text=True).stdout.split()
    return any(re.match(r"^prototipo/rodadas/resultado-muse-.*\.json$", a) for a in saida), saida


g4ac, f4ac = guarda_em("4ac5ca4")
g673, f673 = guarda_em("6738d78")
registrar(
    "O5 empurrao que altera .github/workflows sem resultado acorda o orquestrador (.github/workflows/claude-ataca.yml:42)",
    g4ac,
    f"guarda em 4ac5ca4 (so o fluxo, arquivos={f4ac}): atacar={g4ac}; em 6738d78 (resultado + correcao): atacar={g673}. "
    f"A trava segura o empurrao parcial; o orquestrador acorda uma vez, no resultado.")
# limite: ordem inversa (resultado primeiro, outro commit depois) perde o acordar.
tmp = Path(tempfile.mkdtemp())
for c in (["git", "init", "-q", "-b", "m"], ["git", "config", "user.email", "a@b"], ["git", "config", "user.name", "a"]):
    subprocess.run(c, cwd=tmp, check=True, capture_output=True)
(tmp / "prototipo/rodadas").mkdir(parents=True)
(tmp / "prototipo/rodadas/resultado-muse-z.json").write_text("{}")
subprocess.run(["git", "add", "."], cwd=tmp, check=True)
subprocess.run(["git", "commit", "-qm", "resultado"], cwd=tmp, check=True)
(tmp / "x.txt").write_text("fluxo depois")
subprocess.run(["git", "add", "."], cwd=tmp, check=True)
subprocess.run(["git", "commit", "-qm", "depois"], cwd=tmp, check=True)
ultimo = subprocess.run(["git", "diff", "--name-only", "HEAD^", "HEAD"], cwd=tmp, capture_output=True, text=True).stdout.split()
perdeu = not any(re.match(r"^prototipo/rodadas/resultado-muse-.*\.json$", a) for a in ultimo)
registrar(
    "O5b dois commits no mesmo empurrao com o resultado primeiro: a guarda olha so HEAD^..HEAD (claude-ataca.yml:42)",
    perdeu,
    f"ultimo commit traz {ultimo}; atacar=false e o resultado nao acorda ninguem. Limite declarado: vale para "
    f"empurrao de mais de um commit com o resultado fora do ultimo; a Muse entregou o resultado no ultimo "
    f"commit em 6738d78. Melhoria: guarda comparar o intervalo do empurrao.",
    informativo=perdeu)
shutil.rmtree(tmp, ignore_errors=True)

# ---------------- Hipoteses do Claude ----------------

# H1: excecao nascida no `print` ou na gravacao dentro do tratamento de erro; surrogate isolado em JSON valido.
sur = corpo_erro_bruto('"cota excedida \\ud800 hoje"')
cod1, erro1, txt1, ch1 = rodar(["gemini-2.5-flash", "gemini-3.5-flash-lite"],
                               {"gemini-2.5-flash": [http_erro(404, sur)]}, stdout_estrito=True)
registrar(
    "H1a corpo de erro com \\ud800 solto no print dentro do except HTTPError trunca a cadeia (interpelacao_gemini.py:419-424)",
    erro1 is not None or ch1 != ["gemini-2.5-flash", "gemini-3.5-flash-lite"],
    f"excecao={nome(erro1)}; chamados={ch1} (segundo candidato vivo {'nunca ' if len(ch1) < 2 else ''}tentado); "
    f"codigo={cod1}; arquivos={list(txt1)}")
# ausencia com surrogate gravada (todos os modelos falham com a mesma mensagem), stdout estrito.
cod2, erro2, txt2, ch2 = rodar(["gemini-2.5-flash"], {"gemini-2.5-flash": [http_erro(404, sur)]}, stdout_estrito=True)
registrar(
    "H1b ausencia declarada com \\ud800 no motivo derruba a gravacao (interpelacao_gemini.py:246-249)",
    erro2 is not None,
    f"excecao={nome(erro2)}; arquivos={ {k: len(v) for k, v in txt2.items()} }; codigo={cod2}")
# resposta com sucesso e texto com surrogate: a escrita final fica fora do try.
ok_sur = {"candidates": [{"content": {"parts": [{"text": "objecao \ud800 dura"}]}}]}
cod3, erro3, txt3, ch3 = rodar(["gemini-2.5-flash"], {"gemini-2.5-flash": [ok_sur]})
parcial = {k: v for k, v in txt3.items()}
registrar(
    "H1c texto da resposta com \\ud800 derruba a gravacao final e deixa arquivo pela metade (interpelacao_gemini.py:521-524)",
    erro3 is not None,
    f"excecao={nome(erro3)}; arquivo parcial={ {k: len(v) for k, v in parcial.items()} }; "
    f"texto_da_resposta nao valida o conteudo do texto, so o tipo (interpelacao_gemini.py:377-382)")

# H2: o mesmo que O4, de ponta a ponta: nenhum teste do repositorio prende a obrigatoriedade.
trecho_teste = (RAIZ / "testes/test_interpelacao_gemini.py").read_text(encoding="utf-8")
prende = re.search(r"-f prototipo/rodadas", trecho_teste) is not None
registrar(
    "H2 nenhum teste do repositorio exige a presenca dos ataques no juiz (testes/test_interpelacao_gemini.py:478)",
    not prende,
    f"o teste do fluxo confere que as quatro chamadas existem no texto, mas aceita o `if [ -f ]`; ver O4.",
    informativo=True)

# H3: /models sem repeticao e sem paginacao.
cod, erro, textos, ch = rodar(["gemini-2.5-flash"], {}, lista=[urllib.error.HTTPError("http://x", 503, "s", {}, io.BytesIO(b"{}")), None])
sem_repeticao = ch == [] and "Ausencia declarada" in "".join(textos.values())
registrar(
    "H3a listagem de modelos com 503 passageiro nao e repetida e nenhum modelo e tentado (interpelacao_gemini.py:111-118,407)",
    False,
    f"chamados={ch}; ausencia declarada={'Ausencia declarada' in ''.join(textos.values())}; sem repeticao={sem_repeticao}. "
    f"Ausencia declarada, nao silencio: limite.",
    informativo=sem_repeticao)
pagina1 = {"models": [{"name": "models/gemini-pro-latest", "supportedGenerationMethods": ["generateContent"]}],
           "nextPageToken": "p2"}
codp, errop, txtp, chp = rodar([], {}, lista=[pagina1])
registrar(
    "H3b nextPageToken ignorado: modelo preferido na segunda pagina nunca entra na lista (interpelacao_gemini.py:119)",
    False,
    f"ausencia/erro com so a pagina 1: codigo={codp}, excecao={nome(errop)}, chamados={chp}. A paginacao real do "
    f"Google nao e verificavel aqui (sem rede): limite declarado, nao escape.",
    informativo=True)

# H4: contagens da Muse. Piso de 42 testes e de 11 quebrando no codigo anterior (rodada 007: piso, nao igualdade;
# a suite cresce com cada correcao e a igualdade envelheceu, defeito do ataque e nao da construcao).
limpo = Path(tempfile.mkdtemp())
subprocess.run(["git", "-C", str(RAIZ), "archive", "HEAD", "--format=tar", "-o", str(limpo / "a.tar")], check=True)
subprocess.run(["tar", "-xf", str(limpo / "a.tar"), "-C", str(limpo)], check=True)
env = {k: v for k, v in os.environ.items() if k not in ("FUSION_SENTINELA", "GEMINI_API_KEY")}
env["FUSION_SENTINELA"] = os.environ.get("FUSION_SENTINELA") or str(RAIZ / "sentinela")
atual = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "testes"],
                       cwd=limpo, capture_output=True, text=True, env=env)
total = int(re.search(r"Ran (\d+) tests?", atual.stderr).group(1))
antigo_codigo = subprocess.run(["git", "-C", str(RAIZ), "show", "6738d78^:prototipo/interpelacao_gemini.py"],
                               capture_output=True, text=True, check=True).stdout
(limpo / "prototipo/interpelacao_gemini.py").write_text(antigo_codigo, encoding="utf-8")
# o teste do fluxo do juiz so quebra com o fluxo anterior (4ac5ca4^), como a Muse mediu
antigo_fluxo = subprocess.run(["git", "-C", str(RAIZ), "show", "4ac5ca4^:.github/workflows/claude-ataca.yml"],
                              capture_output=True, text=True, check=True).stdout
(limpo / ".github/workflows/claude-ataca.yml").write_text(antigo_fluxo, encoding="utf-8")
velho = subprocess.run([sys.executable, "-m", "unittest", "testes.test_interpelacao_gemini"],
                       cwd=limpo, capture_output=True, text=True, env=env)
m = re.search(r"FAILED \((?:failures=(\d+))?(?:, )?(?:errors=(\d+))?\)", velho.stderr)
falhas = (int(m.group(1) or 0) + int(m.group(2) or 0)) if m else 0
registrar(
    "H4 contagens da Muse: 42 testes versionados, 11 dos 12 novos quebram no codigo anterior (resultado-muse-rodada-005.json:1)",
    total < 42 or atual.returncode != 0 or falhas < 11,
    f"arvore limpa de HEAD: {total} testes, ok={atual.returncode == 0}; suite do arquivo de interpelacao contra o "
    f"codigo de 6738d78^: {falhas} testes quebram (failures+errors)",
    )
shutil.rmtree(limpo, ignore_errors=True)

# H5: regressao dos ataques legados e do 005.
reg = {}
for n in ("002", "003", "004", "005"):
    r = subprocess.run([sys.executable, "-I", str(RAIZ / f"prototipo/rodadas/rodada-{n}-claude-ataque.py")],
                       cwd=RAIZ, capture_output=True, text=True,
                       env={**os.environ, "FUSION_SENTINELA": os.environ.get("FUSION_SENTINELA") or str(RAIZ / "sentinela")})
    reg[n] = r.returncode
registrar(
    "H5 regressao: ataques 002 a 005 seguem com saida 0 (disputas 7 e 8 ratificadas)",
    any(v != 0 for v in reg.values()),
    f"saidas={reg}")

confirmados = [r for r in resultados if r[1] == "CONFIRMADO"]
print(f"\nResumo: {len(confirmados)} falha(s) confirmada(s)")
sys.exit(1 if confirmados else 0)
