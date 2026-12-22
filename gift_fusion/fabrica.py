"""A fábrica em cinco passos: especificar, construir, testar, corrigir e entregar.

Uma família constrói e outra escreve os testes só pela especificação. Quem decide
é o computador, rodando os testes. No máximo três correções; depois entrega ou diz
o que faltou, e para. O código gerado roda isolado, sem as chaves do usuário.
"""
from __future__ import annotations

import ast
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

from . import skills, web
from .modelos import ORDEM_WEB, Equipe, SemInteligencia

MAX_CORRECOES = 3
MIN_TESTES = 5
PRONTO, REPROVADO, SEM_PROVA = "pronto", "reprovado", "sem_prova"
# o programa gerado não abre rede nem outros programas
PROIBIDOS = {"subprocess", "ctypes", "socket", "socketserver", "multiprocessing", "ssl", "ftplib", "smtplib",
             "imaplib", "poplib", "telnetlib", "asyncio", "urllib.request", "http.client", "http.server"}
ATALHOS = {"system", "popen", "fork", "forkpty", "execv", "execve", "execvp", "execl", "execlp", "spawnv", "spawnl", "posix_spawn", "startfile"}
_BLOCO = re.compile(r"^=== ARQUIVO: ([\w.\-/]+) ===[ \t]*\n(.*?)(?=^=== (?:ARQUIVO: |FIM)|\Z)", re.M | re.S)

_ESPECIFICAR = """Você transforma uma ideia em especificação curta para um programa em Python que usa só a biblioteca padrão.
Responda SOMENTE com um objeto JSON, sem texto em volta, com estes campos:
"nome": nome curto do programa;
"resumo": uma frase;
"confirmado": lista do que a pessoa disse claramente;
"inferido": lista do que você completou;
"pendente": lista do que ficou para depois;
"conflito": lista de pontos contraditórios que a pessoa precisa decidir (vazia se não houver);
"perguntas": de 0 a 3 dúvidas que mudam o resultado, cada uma {"pergunta": "...", "adotado": "o que a especificação já adota se a pessoa não responder"};
"funcoes": lista de 4 a 8 funções públicas do arquivo app.py, cada uma com "assinatura" (Python válido, com nomes de parâmetros), "faz" (uma frase) e "exemplos" (lista de 1 a 3 textos "chamada -> resultado exato");
"criterios": lista de 5 a 10 regras verificáveis, incluindo o que acontece com entrada inválida (qual exceção);
"uso": como a pessoa usa: abre com python app.py e segue um menu numerado em português, sem decorar comando.
Regras: quem usa é leigo; no menu, datas são digitadas como DD/MM/AAAA e os dados ficam num arquivo .json padrão, sem perguntar o caminho a cada passo; a data de hoje vem do computador, sem perguntar; sempre há uma opção para ver tudo o que está guardado, com o número que as outras opções pedem; arquivo de dados estragado gera ValueError e nunca é apagado nem sobrescrito; funções que gravam recebem o caminho do arquivo como parâmetro; nada depende de internet, data de hoje ou sorteio sem receber isso por parâmetro; todo exemplo precisa concordar com os critérios. Escreva em português."""

_CONSTRUIR = """Você programa em Python usando só a biblioteca padrão. Escreva o arquivo app.py completo seguindo a especificação à risca:
as mesmas assinaturas, os mesmos resultados dos exemplos e as mesmas exceções. Inclua main() com o menu numerado descrito em "uso", aberto sem nenhum argumento, com mensagens em português e uma opção para sair, e termine com if __name__ == "__main__": main().
Não abra rede nem outros programas. Importar app não pode executar nada. O programa não pode terminar com erro cru na tela.
Responda SOMENTE neste formato:
=== ARQUIVO: app.py ===
(código)
=== FIM ==="""

_TESTAR = """Você tenta provar que um programa está errado. Escreva testes unittest para app.py usando SOMENTE a especificação; você não vê o código.
Teste cada função e cada critério, com valores que você calcula à mão, casos de borda e entrada inválida. Use só o que a especificação garante: não invente regra, mensagem ou formato que ela não diz. Use tempfile para arquivos. Não teste o menu.
Escreva de 8 a 20 testes pequenos, um assunto por teste, com "import app".
Responda SOMENTE neste formato:
=== ARQUIVO: test_app.py ===
(código)
=== FIM ==="""

_REVER = """Você escreveu testes a partir de uma especificação e alguns falharam. Para cada teste que falhou, decida relendo SÓ a especificação: ele exige algo que ela realmente diz?
Responda SOMENTE com JSON: {"invalidos": [{"teste": "nome_do_metodo", "motivo": "o que ele exige que a especificação não diz ou contradiz"}]}.
Na dúvida, o teste é válido e não entra na lista.
Se for uma cena de tela (lista de passos) que só errou o caminho (faltou abrir a tela certa, rótulo trocado), não a descarte: acrescente ao item "passos": a cena inteira corrigida pela especificação, conferindo no mínimo o mesmo. Nunca mude o que ela espera só porque o app mostrou outra coisa."""


_CRITICAR = """Você revisa uma especificação antes de alguém construir. Leia a IDEIA e procure só o que faria a pessoa dizer "não era isso": informação que ela vai precisar registrar e não tem campo, caso comum do dia a dia do ramo dela que a especificação recusa ou erra, pedido dela esquecido, exemplo que contradiz critério, formato que ficou sem dizer.
Exemplos: escala de restaurante precisa aceitar turno que passa da meia-noite; histórico de oficina precisa dizer qual serviço foi feito.
Não peça luxo, tela extra nem recurso que ela não citou. Responda SOMENTE com JSON: {"faltas": ["o que corrigir, em uma frase objetiva"]}, com no máximo 6 itens, ou lista vazia se está boa."""


class FabricaErro(Exception):
    pass


def ler_json(texto):
    inicio = texto.find("{")
    if inicio < 0:
        raise ValueError("sem JSON na resposta")
    dados, _ = json.JSONDecoder().raw_decode(texto[inicio:])
    if not isinstance(dados, dict):
        raise ValueError("JSON não é um objeto")
    return dados


def _validar_spec(texto, tipo="programa"):
    s = ler_json(texto)
    s["tipo"] = tipo
    funcoes = s.get("funcoes")
    if not isinstance(funcoes, list) or not funcoes:
        raise ValueError("especificação sem funções")
    for f in funcoes:
        assinatura = str(f.get("assinatura", ""))
        f["assinatura"] = assinatura = OFICINAS[tipo].assinatura(assinatura)
        if not f.get("exemplos"):
            raise ValueError("função sem exemplo: %s" % assinatura[:60])
    if not isinstance(s.get("criterios"), list) or len(s["criterios"]) < 3:
        raise ValueError("menos de três critérios")
    for campo in ("confirmado", "inferido", "pendente", "conflito"):
        s[campo] = [str(x) for x in s.get(campo) or []]
    s["perguntas"] = [{"pergunta": str(p.get("pergunta")), "adotado": str(p.get("adotado") or "")}
                      for p in s.get("perguntas") or [] if isinstance(p, dict) and p.get("pergunta")][:3]
    if tipo == "web" and not isinstance(s.get("telas"), list):
        raise ValueError("especificação sem telas")
    s["nome"], s["resumo"], s["uso"] = (str(s.get(c) or "") for c in ("nome", "resumo", "uso"))
    return s


def _arquivo(nome):
    """Lê um arquivo da resposta e recusa código que não abre ou pede pacote de fora."""
    def validar(texto):
        achados = dict(_BLOCO.findall(texto if texto.endswith("\n") else texto + "\n"))
        codigo = achados.get(nome)
        if codigo is None:
            cerca = re.findall(r"```(?:python)?\s*\n(.*?)```", texto, re.S)
            if len(cerca) != 1:
                raise ValueError("a resposta não trouxe %s" % nome)
            codigo = cerca[0]
        codigo = re.sub(r"\A\s*```(?:python)?\s*\n|\n```\s*\Z", "", codigo).strip("\n") + "\n"
        try:
            arvore = ast.parse(codigo)
        except SyntaxError as exc:
            raise ValueError("%s não abre: linha %s" % (nome, exc.lineno)) from exc
        for no in ast.walk(arvore):
            if (isinstance(no, ast.Attribute) and no.attr in ATALHOS) or (isinstance(no, ast.Name) and no.id in ("eval", "exec", "__import__")):
                raise ValueError("%s usa um atalho para rodar código ou programa de fora" % nome)
            nomes = [a.name for a in no.names] if isinstance(no, ast.Import) else (
                [no.module or ""] if isinstance(no, ast.ImportFrom) else [])
            for m in nomes:
                raiz = m.split(".")[0]
                if raiz and raiz != "app" and raiz not in sys.stdlib_module_names:
                    raise ValueError("%s pede o pacote externo %s" % (nome, raiz))
                if m in PROIBIDOS or raiz in PROIBIDOS:
                    raise ValueError("%s usa %s, que abre rede ou outro programa" % (nome, m))
        return codigo
    return validar


def _blocos(texto):
    achados = dict(_BLOCO.findall(texto if texto.endswith("\n") else texto + "\n"))
    return {n: re.sub(r"\A\s*```\w*[ \t]*\n|\n```\s*\Z", "", c).strip("\n") + "\n" for n, c in achados.items()}


def _texto_spec(spec):
    campos = ["nome", "resumo", "funcoes", "criterios", "uso"] + (["confirmado", "telas", "mensagens"] if spec.get("tipo") == "web" else [])
    return "ESPECIFICAÇÃO:\n" + json.dumps({c: spec.get(c) for c in campos}, ensure_ascii=False, indent=1)


def _texto_skills(ideia):
    fichas = skills.escolher(ideia, skills.carregar()[0])
    if not fichas:
        return "", []
    linhas = ["- %s: %s Cuidado: %s" % (f["titulo"], " ".join(f["passos"]), f.get("cuidado", "")) for f in fichas]
    return "\n\nMÉTODOS QUE JÁ FUNCIONARAM (use o que servir):\n" + "\n".join(linhas), [f["id"] for f in fichas]


# --------------------------------------------------------------- prova
_RODAR = """
import json, sys, unittest
sys.path.insert(0, sys.argv[1])
suite = unittest.defaultTestLoader.loadTestsFromName("test_app")
r = unittest.TestResult()
suite.run(r)
nome = lambda t: getattr(t, "_testMethodName", str(t))
falhas = {}
for t, motivo in r.failures + r.errors:
    alvo = getattr(t, "test_case", t)
    falhas.setdefault(nome(alvo), motivo[-900:])
sys.stderr.write("\\n@@RESULTADO@@" + json.dumps({"total": r.testsRun, "falhas": falhas, "pulados": len(r.skipped)}))
"""


def _limites():  # pragma: no cover - roda no processo filho
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
    resource.setrlimit(resource.RLIMIT_FSIZE, (20_000_000, 20_000_000))
    resource.setrlimit(resource.RLIMIT_AS, (1_500_000_000, 1_500_000_000))


def _esconder_chaves():
    """No Linux, o processo filho poderia ler o ambiente do pai em /proc. Fecha essa porta."""
    if sys.platform.startswith("linux"):
        import ctypes
        ctypes.CDLL(None).prctl(4, 0, 0, 0, 0)  # PR_SET_DUMPABLE = 0


def _isolado(argumentos, pasta, tempo, entrada=""):
    """Roda sem as chaves do usuário e com limite de tempo, memória e disco."""
    ambiente = {"PATH": os.defpath, "HOME": str(pasta), "LANG": "C.UTF-8", "PYTHONIOENCODING": "utf-8",
                "PYTHONDONTWRITEBYTECODE": "1"}
    _esconder_chaves()
    if os.name == "nt":
        ambiente["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", "")
    extra = {"preexec_fn": _limites} if os.name == "posix" and sys.platform != "darwin" else {}
    if os.name == "posix" and os.geteuid() == 0:
        # administrador lê tudo: o programa gerado roda como usuário sem poderes
        extra.update(user=65534, group=65534, extra_groups=[])
        os.chmod(pasta, 0o777)
    return subprocess.run([sys.executable, "-I", *argumentos], cwd=pasta, env=ambiente, input=entrada,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=tempo, **extra)


def rodar_testes(app, testes):
    """{"total", "falhas": {teste: motivo}}. Trava ou queda do processo conta como falha geral."""
    with tempfile.TemporaryDirectory() as d:
        pasta = Path(d)
        (pasta / "app.py").write_text(app, encoding="utf-8")
        (pasta / "test_app.py").write_text(testes, encoding="utf-8")
        try:
            r = _isolado(["-c", _RODAR, str(pasta)], pasta, 90)
        except subprocess.TimeoutExpired:
            return {"total": 0, "falhas": {"(geral)": "os testes não terminaram em 90 segundos"}, "pulados": 0}
        partes = r.stderr.rsplit("@@RESULTADO@@", 1)
        if len(partes) != 2:
            return {"total": 0, "falhas": {"(geral)": r.stderr[-900:] or "o processo caiu"}, "pulados": 0}
        return json.loads(partes[1])


def menu_aguenta(app):
    """Passa por todas as opções do menu, com respostas comuns e tortas e com o arquivo de dados
    estragado. Erro cru na tela ou dado perdido é defeito. Devolve "" ou o defeito."""
    comuns = ["Ana", "Corte", "01/12/2026", "10:00", "3", "1"]
    ESTRAGADO = "{estragado"

    def usar(pasta, linhas):
        try:
            r = _isolado(["app.py"], pasta, 8, entrada="\n".join(linhas) + "\n")
        except subprocess.TimeoutExpired:
            return ""
        partes = r.stderr.split("Traceback (most recent call last)")
        ultimo = r.stderr.strip().splitlines()[-1] if r.stderr.strip() else ""
        return "" if len(partes) == 1 or ultimo.startswith("EOFError") else r.stderr[-900:]

    with tempfile.TemporaryDirectory() as d:
        pasta = Path(d)
        (pasta / "app.py").write_text(app, encoding="utf-8")
        for opcao in map(str, range(1, 10)):
            for respostas in (comuns, ["3"] * 6, ["texto"] * 6, [""] * 6):
                erro = usar(pasta, [opcao, *respostas])
                if erro:
                    return "No menu, a opção %s com as respostas %s quebrou na tela:\n%s" % (opcao, respostas, erro)
        dados = [f for f in pasta.iterdir() if f.is_file() and f.suffix == ".json"]
        for f in dados:
            f.write_text(ESTRAGADO, encoding="utf-8")
        for opcao in map(str, range(1, 10)) if dados else ():
            erro = usar(pasta, [opcao, *comuns])
            if erro:
                return "Com o arquivo de dados estragado, a opção %s quebrou na tela em vez de avisar:\n%s" % (opcao, erro)
            if any(not f.exists() or f.read_text(encoding="utf-8", errors="replace") != ESTRAGADO for f in dados):
                return "Com o arquivo de dados estragado, a opção %s apagou ou sobrescreveu o arquivo; precisa avisar e não mexer nele." % opcao
    return ""


def abre(app):
    """O programa abre no terminal sem erro cru, mesmo se a pessoa sair logo."""
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "app.py").write_text(app, encoding="utf-8")
        try:
            r = _isolado(["app.py"], Path(d), 10, entrada="\n0\nsair\n")
        except subprocess.TimeoutExpired:
            return ""
    if "Traceback" in r.stderr and "EOFError" not in r.stderr:
        return r.stderr[-900:]
    if not r.stdout.strip():
        return "python app.py, sem argumentos, precisa mostrar o menu. Mostrou: " + (r.stderr[-300:] or "nada")
    return ""


def programa_vazio(app):
    """O mesmo programa com todas as funções sem corpo: teste que passa aqui não prova nada."""
    class Esvaziar(ast.NodeTransformer):
        def visit_FunctionDef(self, no):
            no.body = [ast.Return(value=ast.Constant(value=None))]
            return no
    return ast.unparse(ast.fix_missing_locations(Esvaziar().visit(ast.parse(app))))


def _sem_testes(testes, nomes):
    """Retira do arquivo os métodos de teste recusados na revisão."""
    class Tirar(ast.NodeTransformer):
        def visit_FunctionDef(self, no):
            return None if no.name in nomes else no
    arvore = Tirar().visit(ast.parse(testes))
    for no in ast.walk(arvore):
        if isinstance(no, ast.ClassDef) and not no.body:
            no.body = [ast.Pass()]
    return ast.unparse(ast.fix_missing_locations(arvore)) + "\n"


def _codigo_dos_testes(testes, nomes):
    """O texto dos testes que falharam: sem ele, quem corrige não sabe que entrada quebrou."""
    achados = [ast.get_source_segment(testes, no) for no in ast.walk(ast.parse(testes))
               if isinstance(no, ast.FunctionDef) and no.name in nomes]
    return "\n\n".join(a for a in achados if a)


def testes_que_provam(app, testes):
    """Quantos testes caem no programa vazio, e o total."""
    r = rodar_testes(programa_vazio(app), testes)
    return len(r["falhas"]) if r["total"] else 0, r["total"]


class Programa:
    """O que muda quando o pedido é um programa de terminal. Para site e aplicativo, web.Web."""
    CONSTRUIR, TESTAR = _CONSTRUIR, _TESTAR
    ARQUIVOS = "app.py"
    COMO_ABRIR = "Para abrir: `python app.py`. Para repetir a prova: `python -m unittest test_app`."

    def __init__(self, spec):
        pass

    @staticmethod
    def assinatura(texto):
        limpa = re.sub(r"^\s*def\s+", "", texto).rstrip(" :")
        try:
            ast.parse("def %s: pass" % limpa)
        except SyntaxError as exc:
            raise ValueError("assinatura inválida: %s" % limpa[:60]) from exc
        return limpa

    def rodar(self, app, testes, fora):
        r = rodar_testes(app, _sem_testes(testes, fora) if fora else testes)
        defeito = abre(app) or menu_aguenta(app)
        if defeito:
            r["falhas"]["(usar o programa pelo menu)"] = defeito
        return r

    @staticmethod
    def provam(app, testes, fora):
        return testes_que_provam(app, _sem_testes(testes, fora) if fora else testes)

    @staticmethod
    def basta(testes, fora):
        return ""

    @staticmethod
    def consertar(testes, nome, passos):
        return False

    fontes = staticmethod(_codigo_dos_testes)
    texto_codigo = texto_testes = staticmethod(lambda texto: texto)

    @staticmethod
    def gravar(pasta, app, testes, spec):
        if app:
            (pasta / "app.py").write_text(app, encoding="utf-8")
        if testes:
            (pasta / "test_app.py").write_text(testes, encoding="utf-8")


OFICINAS = {"programa": Programa, "web": web.Web}
_TERMINAL = re.compile(r"\b(terminal|python|script|linha de comando|prompt)\b", re.I)


def escolher_tipo(ideia, avisar=print):
    """Quem pede quer usar no celular ou no navegador, a não ser que fale em terminal."""
    if _TERMINAL.search(ideia):
        return "programa"
    falta = web.disponivel()
    if falta:
        avisar("Vou criar um programa de terminal, porque aqui não dá para testar tela (%s).\n"
               "Para sites e aplicativos: instale o Node.js e o Google Chrome e rode npm install -g playwright-core" % falta.splitlines()[0][:120])
        return "programa"
    return "web"


# --------------------------------------------------------------- passos
def especificar(ideia, equipe, ajustes=(), tipo="programa", anterior=None):
    """Escreve a especificação; outra inteligência aponta o que falta e ela é refeita uma vez."""
    instrucao = web.ESPECIFICAR if tipo == "web" else _ESPECIFICAR
    validar = lambda texto: _validar_spec(texto, tipo)  # noqa: E731
    pedido = "IDEIA DA PESSOA:\n" + ideia.strip()
    if ajustes:
        pedido += "\n\nO QUE ELA RESPONDEU DEPOIS (vale mais que a ideia; passa a ser confirmado):\n" + "\n".join("- " + a for a in ajustes)
    if anterior:
        pedido += "\n\nESPECIFICAÇÃO ANTERIOR (mude só o que ela pediu):\n" + json.dumps(anterior, ensure_ascii=False)
    spec = equipe.pedir("especifica", instrucao, pedido, validar)
    try:
        faltas = equipe.pedir("revisa", _CRITICAR, pedido + "\n\nESPECIFICAÇÃO:\n" + json.dumps(spec, ensure_ascii=False), ler_json).get("faltas")
        faltas = [str(f) for f in faltas or [] if f][:6]
        if faltas:
            spec = equipe.pedir("especifica", instrucao, pedido + "\n\nSUA PRIMEIRA VERSÃO:\n" + json.dumps(spec, ensure_ascii=False) +
                                "\n\nREVISÃO, corrija tudo isto e devolva a especificação inteira:\n" + "\n".join("- " + f for f in faltas), validar)
    except SemInteligencia as exc:
        equipe.avisar("   segui sem a revisão da especificação (%s)" % str(exc)[:80])
    return spec


def fabricar(ideia, spec, pasta, equipe, avisar=print):
    """Constrói, testa, corrige até três vezes e entrega. Devolve o relatório."""
    inicio = time.monotonic()
    pasta = Path(pasta)
    tipo = spec.get("tipo", "programa")
    oficina = OFICINAS[tipo](spec)
    if tipo == "web":
        equipe.ordem = ORDEM_WEB
        ler_codigo, ler_testes = (lambda t: oficina.ler_codigo(_blocos(t))), (lambda t: oficina.ler_testes(_blocos(t)))
    else:
        ler_codigo, ler_testes = _arquivo("app.py"), _arquivo("test_app.py")
    texto = _texto_spec(spec)
    dicas, usadas = _texto_skills(ideia)
    rel = {"ideia": ideia, "nome": spec["nome"], "tipo": tipo, "veredito": SEM_PROVA, "motivo": "", "correcoes": 0, "testes": 0,
           "falhas": {}, "testes_retirados": [], "skills": usadas, "historico": []}
    codigo = testes = None
    fora = set()
    try:
        avisar("Construindo...")
        codigo = equipe.pedir("constroi", oficina.CONSTRUIR, texto + dicas, ler_codigo)
        avisar("Outra inteligência escreve os testes, sem ver o código...")
        testes = equipe.pedir("testa", oficina.TESTAR, texto, ler_testes)
        revisado = False
        while True:
            r = oficina.rodar(codigo, testes, fora)
            avisar("Testes: %d, falhas: %d" % (r["total"], len(r["falhas"])))
            rel["historico"].append({"total": r["total"], "falhas": sorted(r["falhas"])})
            rel.update(testes=r["total"], falhas=r["falhas"])
            if not r["falhas"]:
                provam, total = oficina.provam(codigo, testes, fora)
                if oficina.basta(testes, fora):
                    rel["motivo"] = "os testes são fracos: " + oficina.basta(testes, fora)
                elif total < MIN_TESTES or provam < total * 0.6:
                    rel["motivo"] = "os testes são fracos: só %d de %d percebem um programa vazio" % (provam, total)
                else:
                    rel["veredito"] = PRONTO
                    rel["motivo"] = "%d testes passaram; %d deles caem num programa vazio" % (total, provam)
                break
            nomes = {n for n in r["falhas"] if not n.startswith("(")}
            if not revisado and nomes:
                # Uma vez só: quem escreveu os testes diz quais pedem o que a especificação não diz.
                revisado = True
                falhas = "\n\n".join("%s\n%s" % (n, r["falhas"][n]) for n in sorted(nomes))
                resposta = equipe.pedir("testa", _REVER, texto + "\n\nTESTES:\n" + oficina.texto_testes(testes) + "\n\nFALHAS:\n" + falhas, ler_json)
                itens = [i for i in resposta.get("invalidos") or [] if isinstance(i, dict) and i.get("teste") in nomes]
                consertados = [i["teste"] for i in itens if i.get("passos") and oficina.consertar(testes, i["teste"], i["passos"])]
                ruins = {i["teste"]: str(i.get("motivo", "")) for i in itens if i["teste"] not in consertados}
                rel["testes_consertados"] = consertados
                if itens:
                    avisar("Quem testou reviu os próprios testes: %d consertados, %d retirados" % (len(consertados), len(ruins)))
                    rel["testes_retirados"] = [{"teste": k, "motivo": v} for k, v in sorted(ruins.items())]
                    fora = set(ruins)
                    continue
            if rel["correcoes"] >= MAX_CORRECOES:
                rel["veredito"], rel["motivo"] = REPROVADO, "%d falhas depois de %d correções" % (len(r["falhas"]), MAX_CORRECOES)
                break
            rel["correcoes"] += 1
            avisar("Correção %d de %d..." % (rel["correcoes"], MAX_CORRECOES))
            falhas = "\n\n".join("%s\n%s" % kv for kv in sorted(r["falhas"].items())[:8])
            codigo = equipe.pedir("constroi", oficina.CONSTRUIR, texto + "\n\nSEU CÓDIGO ATUAL:\n" + oficina.texto_codigo(codigo) +
                                  "\n\nO COMPUTADOR RODOU E FALHOU:\n" + falhas +
                                  "\n\nTESTES QUE FALHARAM:\n" + oficina.fontes(testes, set(r["falhas"])) +
                                  "\n\nDevolva o %s inteiro corrigido. Corrija a causa; não trate o teste como caso especial." % oficina.ARQUIVOS,
                                  ler_codigo)
    except (SemInteligencia, web.SemNavegador) as exc:
        rel["veredito"], rel["motivo"] = SEM_PROVA, str(exc)
    rel["equipe"] = dict(equipe.familia)
    rel["chamadas"] = equipe.chamadas
    rel["fichas"] = sum(c["fichas"] for c in equipe.chamadas)
    rel["segundos"] = round(time.monotonic() - inicio)
    _entregar(pasta, spec, oficina, codigo, testes, rel)
    return rel


def _entregar(pasta, spec, oficina, codigo, testes, rel):
    pasta.mkdir(parents=True, exist_ok=True)
    oficina.gravar(pasta, codigo, testes, spec)
    (pasta / "especificacao.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (pasta / "relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    linhas = ["# %s" % (spec["nome"] or "Projeto"), "", spec["resumo"], "", "## Veredito: %s" % rel["veredito"], "", rel["motivo"], "",
              "- Testes: %d, falhas: %d, correções: %d" % (rel["testes"], len(rel["falhas"]), rel["correcoes"]),
              "- Construiu: %s. Testou: %s." % (rel["equipe"].get("constroi", "ninguém"), rel["equipe"].get("testa", "ninguém")),
              "- Chamadas: %d, fichas: %d, tempo: %d s" % (len(rel["chamadas"]), rel["fichas"], rel["segundos"])]
    linhas += ["- Teste retirado: `%s` (%s)" % (t["teste"], t["motivo"]) for t in rel["testes_retirados"]]
    linhas += ["- Falhou: `%s`" % n for n in sorted(rel["falhas"])]
    linhas += ["", "## Como usar", "", spec["uso"], "", oficina.COMO_ABRIR, ""]
    if spec["pendente"]:
        linhas += ["## Ficou para depois", ""] + ["- " + p for p in spec["pendente"]] + [""]
    (pasta / "LEIA-ME.md").write_text("\n".join(linhas), encoding="utf-8")


def mostrar_spec(spec):
    linhas = ["", "%s: %s" % (spec["nome"], spec["resumo"])]
    for campo, titulo in (("confirmado", "Confirmado"), ("inferido", "Inferido"), ("pendente", "Pendente"), ("conflito", "Conflito")):
        linhas += ["", titulo + ":", ""] + (["- " + x for x in spec[campo]] or ["- nada"])
    linhas += ["", "Como vai se comportar:", ""] + ["- " + str(c) for c in spec["criterios"]] + [""]
    if spec.get("perguntas"):
        linhas += ["Perguntas para você:", ""] + ["%d. %s (se você não responder: %s)" % (n, p["pergunta"], p["adotado"])
                                              for n, p in enumerate(spec["perguntas"], 1)] + [""]
    return "\n".join(linhas)


def pasta_livre(base, nome):
    simples = unicodedata.normalize("NFKD", nome.lower()).encode("ascii", "ignore").decode()
    raiz = re.sub(r"[^a-z0-9]+", "-", simples).strip("-")[:40].strip("-") or "projeto"
    alvo, n = Path(base) / raiz, 2
    while alvo.exists():
        alvo, n = Path(base) / ("%s-%d" % (raiz, n)), n + 1
    return alvo


def _construir(ideia, spec, pasta, equipe, avisar):
    destino = pasta_livre(pasta, spec["nome"])
    rel = fabricar(ideia, spec, destino, equipe, avisar)
    if rel["veredito"] == PRONTO:
        try:
            skills.registrar_acerto(rel["skills"])
        except skills.SkillsErro:
            pass
    avisar("\nVeredito: %s. %s" % (rel["veredito"], rel["motivo"]))
    avisar("Entrega em: %s" % destino)
    return dict(rel, pasta=str(destino))


def conversar(ideia="", pasta=".", aprovado=False, tipo="", equipe=None, ler=input, avisar=print):
    """Do pedido à entrega. Sem aprovação, nada é construído."""
    equipe = equipe or Equipe(avisar=avisar)
    equipe.conferir()
    ideia = ideia.strip() or ler("O que você quer criar? ").strip()
    if not ideia:
        raise FabricaErro("sem ideia, não há o que construir")
    tipo = tipo or escolher_tipo(ideia, avisar)
    ajustes, spec = [], None
    while True:
        avisar("Montando a especificação...")
        spec = especificar(ideia, equipe, ajustes, tipo, spec)
        avisar(mostrar_spec(spec))
        if aprovado:
            break
        resposta = ler("Aprova? Responda sim, não, ou escreva o que mudar: ").strip()
        passo = entender(resposta)
        if passo == "construir":
            break
        if passo == "cancelar" or not resposta:
            avisar("Nada foi construído.")
            return None
        ajustes.append(resposta)
    return _construir(ideia, spec, pasta, equipe, avisar)


# --------------------------------------------------------------- conversa guardada num arquivo (a conversa do GitHub)
_ESTADO = re.compile(r"<!-- gift-fusion:([A-Za-z0-9+/=]+) -->")


def so_a_resposta(texto):
    """Tira assinatura e texto citado, que o e-mail e outros aplicativos grudam no comentário."""
    linhas = []
    for linha in texto.replace("\r", "").split("\n"):
        if re.fullmatch(r"\s*(-{2,}|_{3,})\s*", linha):
            break
        if not linha.lstrip().startswith(">"):
            linhas.append(linha)
    return "\n".join(linhas).strip()


def entender(resposta):
    """construir, cancelar ou ajustar. Só um sim limpo aprova: "sim, mas..." é ajuste."""
    limpa = re.sub(r"[\s.!]+$", "", so_a_resposta(resposta).strip("`\"'* ").lower()).strip("`\"'* ")
    if limpa in ("sim", "s", "aprovo", "aprovado", "ok", "pode construir", "pode fazer", "sim, aprovo"):
        return "construir"
    return "cancelar" if limpa in ("não", "nao", "n", "cancelar", "cancela") else "ajustar"


def ler_conversa(arquivo):
    achado = _ESTADO.search(Path(arquivo).read_text(encoding="utf-8")) if Path(arquivo).exists() else None
    return json.loads(base64.b64decode(achado.group(1))) if achado else None


def pedir_por_escrito(arquivo, texto, tipo="", equipe=None, avisar=print):
    """Primeira vez: a ideia. Depois: o ajuste. Regrava o arquivo com a especificação para aprovar."""
    equipe = equipe or Equipe(avisar=avisar)
    equipe.conferir()
    texto = so_a_resposta(texto)
    if not texto:
        raise FabricaErro("sem texto, não há o que entender")
    estado = ler_conversa(arquivo)
    if estado:
        estado["ajustes"].append(texto)
    else:
        estado = {"ideia": texto, "ajustes": [], "tipo": tipo or escolher_tipo(texto, avisar), "spec": None}
    estado["spec"] = especificar(estado["ideia"], equipe, estado["ajustes"], estado["tipo"], estado["spec"])
    guardado = base64.b64encode(json.dumps(estado, ensure_ascii=False).encode("utf-8")).decode("ascii")
    Path(arquivo).write_text("\n".join([
        "**Sua ideia:** " + estado["ideia"], *["**Você completou:** " + a for a in estado["ajustes"]], mostrar_spec(estado["spec"]),
        "---", "**Agora é com você.** Escreva um comentário aqui embaixo:", "", "- `aprovo`, e eu construo e testo;",
        "- o que quer mudar ou a resposta das perguntas, e eu refaço;", "- `cancelar`, e nada é construído.", "",
        "<!-- gift-fusion:%s -->" % guardado, ""]), encoding="utf-8")
    return estado["spec"]


def construir_aprovado(arquivo, pasta, equipe=None, avisar=print):
    estado = ler_conversa(arquivo)
    if not estado:
        raise FabricaErro("não achei uma especificação para construir")
    equipe = equipe or Equipe(avisar=avisar)
    equipe.conferir()
    ideia = "\n".join([estado["ideia"], *estado["ajustes"]])
    return _construir(ideia, estado["spec"], pasta, equipe, avisar)
