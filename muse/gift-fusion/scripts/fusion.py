#!/usr/bin/env python3
"""Guarda as etapas da Gift FUSION dentro da Muse. So biblioteca padrao, sem instalar nada.

  fusion.py metodos "<ideia>"            metodos prontos que combinam com a ideia
  fusion.py trancar <pasta>              tranca especificacao e testes, antes de existir app
  fusion.py montar <pasta>               confere o app e gera app.html e prova.html
  fusion.py fechar <pasta> <codigo>      le o codigo da pagina de prova e da o veredito
  fusion.py retrancar <pasta> "<motivo>" uma unica correcao de teste, que fica no relatorio
"""
import base64
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ACOES = {"preencher": ("campo", "valor"), "escolher": ("campo", "valor"), "marcar": ("campo",), "anexar": ("campo", "arquivos"),
         "clicar": ("botao",), "ver": ("texto",), "nao_ver": ("texto",), "link": ("nome", "contem"), "recarregar": ()}
CONFEREM = ("ver", "nao_ver", "link")
TESTES = ("especificacao.json", "testes.js", "cenas.json")
APP = ("logica.js", "index.html")
MAX_CORRECOES, MIN_CENAS, MIN_TESTES = 3, 3, 4


class Parou(Exception):
    pass


def ler(pasta, nome):
    try:
        return (pasta / nome).read_text(encoding="utf-8")
    except OSError:
        raise Parou("falta o arquivo %s em %s" % (nome, pasta)) from None


def ler_json(pasta, nome):
    try:
        return json.loads(ler(pasta, nome))
    except ValueError as exc:
        raise Parou("%s nao e um JSON valido: %s" % (nome, exc)) from None


def marca(pasta, nomes):
    h = hashlib.sha256()
    for n in nomes:
        h.update(n.encode() + b"\0" + ler(pasta, n).encode("utf-8") + b"\0")
    return h.hexdigest()[:16]


def gravar(pasta, nome, dados):
    (pasta / nome).write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def nome_funcao(f):
    achado = re.match(r"\s*(?:function\s+)?([A-Za-z_$][\w$]*)\s*\(", str(f.get("assinatura", "")) if isinstance(f, dict) else "")
    if not achado:
        raise Parou("cada item de \"funcoes\" precisa de \"assinatura\", como somar(a, b)")
    return achado.group(1)


def conferir_testes(pasta):
    spec = ler_json(pasta, "especificacao.json")
    faltam = [c for c in ("nome", "resumo", "aprovado_por", "funcoes", "telas", "criterios", "uso") if not spec.get(c)]
    if faltam:
        raise Parou("especificacao.json sem: %s" % ", ".join(faltam))
    for f in spec["funcoes"]:
        nome_funcao(f)
    if len(spec["criterios"]) < 3:
        raise Parou("a especificacao precisa de pelo menos tres criterios")
    cenas = ler_json(pasta, "cenas.json")
    if not isinstance(cenas, list) or len(cenas) < MIN_CENAS:
        raise Parou("cenas.json precisa ser uma lista com pelo menos %d cenas" % MIN_CENAS)
    nomes = [n for _, n in re.findall(r"""^\s*teste\(\s*(["'`])(.+?)\1\s*,""", ler(pasta, "testes.js"), re.M)]
    if len(nomes) < MIN_TESTES:
        raise Parou('testes.js precisa de pelo menos %d testes, um por linha: teste("nome", () => ...)' % MIN_TESTES)
    for c in cenas:
        passos = c.get("passos") if isinstance(c, dict) else None
        if not passos or not c.get("nome"):
            raise Parou("cena sem nome ou sem passos")
        for s in passos:
            if not isinstance(s, dict) or s.get("acao") not in ACOES or any(k not in s for k in ACOES[s["acao"]]):
                raise Parou("passo invalido na cena %s: %s" % (c["nome"], json.dumps(s, ensure_ascii=False)))
        if passos[-1]["acao"] not in CONFEREM:
            raise Parou("a cena %s precisa terminar conferindo algo (ver, nao_ver ou link)" % c["nome"])
        nomes.append(c["nome"])
    if len(set(nomes)) != len(nomes):
        raise Parou("ha dois testes ou cenas com o mesmo nome")
    if spec.get("guarda_dados") and not any(s["acao"] == "recarregar" for c in cenas for s in c["passos"]):
        raise Parou("o app guarda dados: falta uma cena com recarregar")
    return spec


def trancar(pasta):
    if (pasta / "trava.json").exists():
        raise Parou("ja esta trancado. Para corrigir um teste, uma vez so: retrancar")
    if any((pasta / n).exists() for n in APP):
        raise Parou("ja existe app nesta pasta. Os testes vem antes: comece numa pasta nova")
    conferir_testes(pasta)
    gravar(pasta, "trava.json", {"trava": marca(pasta, TESTES), "app": "", "montagens": 0, "motivo": "", "veredito": ""})
    print("TRANCADO. Agora construa logica.js e index.html e rode: montar")


def retrancar(pasta, motivo):
    t = ler_json(pasta, "trava.json")
    if t["motivo"]:
        raise Parou("a unica correcao de teste ja foi usada. Agora corrija o app")
    if len(motivo.strip()) < 15:
        raise Parou("diga qual teste estava errado e que frase da especificacao mostra isso")
    conferir_testes(pasta)
    t.update(trava=marca(pasta, TESTES), motivo=motivo.strip(), veredito="", app="")
    gravar(pasta, "trava.json", t)
    print("TRANCADO de novo. O motivo vai aparecer no relatorio. Rode: montar")


def conferir_trava(pasta):
    t = ler_json(pasta, "trava.json")
    if t["trava"] != marca(pasta, TESTES):
        raise Parou("a especificacao ou os testes mudaram depois de trancados. Desfaca a mudanca, ou use retrancar com o motivo")
    return t


def conferir_app(spec, logica, html):
    ausentes = [n for n in map(nome_funcao, spec["funcoes"]) if not re.search(r"^\s*(?:async\s+)?function\s+%s\s*\(" % re.escape(n), logica, re.M)]
    if ausentes:
        raise Parou("logica.js precisa declarar com function: %s" % ", ".join(ausentes))
    if len(re.findall(r'<script\s+src=["\'](?:\./)?logica\.js["\']\s*>\s*</script>', html)) != 1:
        raise Parou('index.html precisa de um <script src="logica.js"></script>')
    if not re.search(r"<head[^>]*>", html, re.I) or "</html>" not in html.lower() or 'name="viewport"' not in html:
        raise Parou("index.html incompleto: precisa de head, meta viewport e do final </html>")


def seguro(codigo):
    """O navegador se perde com <script, </script e <!-- dentro de codigo; \\x3c e o mesmo sinal."""
    return re.sub(r"<(?=/?script|!--)", r"\\x3c", codigo, flags=re.I)


def montar(pasta):
    t = conferir_trava(pasta)
    spec, logica, html = ler_json(pasta, "especificacao.json"), ler(pasta, "logica.js"), ler(pasta, "index.html")
    conferir_app(spec, logica, html)
    app = marca(pasta, APP)
    if app != t["app"]:
        if t["app"] and t["montagens"] > MAX_CORRECOES:
            raise Parou("as %d correcoes acabaram. Rode fechar com o ultimo codigo e entregue como REPROVADO" % MAX_CORRECOES)
        t.update(app=app, montagens=t["montagens"] + 1, veredito="")
        gravar(pasta, "trava.json", t)
    junto = re.sub(r'<script\s+src=["\'](?:\./)?logica\.js["\']\s*>\s*</script>',
                   lambda _: "<script>\n" + seguro(logica) + "\n</script>", html)
    (pasta / "app.html").write_text(junto, encoding="utf-8")
    dados = {"app": app, "trava": t["trava"], "logica": logica, "html": html, "testes": ler(pasta, "testes.js"),
             "cenas": ler_json(pasta, "cenas.json"), "funcoes": [nome_funcao(f) for f in spec["funcoes"]]}
    embutido = json.dumps(dados, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    molde = (AQUI / "prova.html").read_text(encoding="utf-8")
    partes = {"@@DADOS@@": embutido, "@@PROVA@@": seguro((AQUI / "prova.js").read_text(encoding="utf-8"))}
    (pasta / "prova.html").write_text(re.sub("@@(?:DADOS|PROVA)@@", lambda m: partes[m.group(0)], molde), encoding="utf-8")
    print("MONTADO (versao %d). Abra prova.html num navegador, espere terminar, copie o codigo FUSION1 e rode: fechar" % t["montagens"])


def soma(texto):
    h = 2166136261
    unidades = texto.encode("utf-16-le")
    for i in range(0, len(unidades), 2):
        h = ((h ^ (unidades[i] | unidades[i + 1] << 8)) * 16777619) & 0xFFFFFFFF
    return "%x" % h


def ler_codigo(codigo):
    partes = re.sub(r"\s+", "", codigo).split(".")
    try:
        corpo = base64.b64decode(partes[1], validate=True).decode("utf-8")
        if partes[0] != "FUSION1" or len(partes) != 3 or soma(corpo) != partes[2]:
            raise ValueError
        return json.loads(corpo)
    except (IndexError, ValueError):
        raise Parou("codigo incompleto ou alterado. Copie de novo, inteiro, da pagina de prova") from None


def fechar(pasta, codigo):
    t, r = conferir_trava(pasta), ler_codigo(codigo)
    spec = ler_json(pasta, "especificacao.json")
    if r["trava"] != t["trava"] or r["app"] != t["app"] or t["app"] != marca(pasta, APP):
        raise Parou("este codigo e de outra versao do app ou dos testes. Rode montar e abra a prova.html nova")
    correcoes = max(0, t["montagens"] - 1)
    minimo = len(ler_json(pasta, "cenas.json")) + MIN_TESTES
    if r["falhas"]:
        acabou = correcoes >= MAX_CORRECOES
        veredito = "REPROVADO" if acabou else "CORRIGIR"
        motivo = "%d de %d testes falharam" % (len(r["falhas"]), r["total"])
    elif r["total"] < minimo or r["provam"] < r["total"] * 0.6:
        veredito, motivo = "SEM PROVA", "os testes sao fracos: so %d de %d percebem um app vazio" % (r["provam"], r["total"])
    else:
        veredito, motivo = "PRONTO", "%d testes passaram; %d deles pegam um app vazio" % (r["total"], r["provam"])
    t["veredito"] = veredito
    gravar(pasta, "trava.json", t)
    linhas = ["# %s" % spec["nome"], "", spec["resumo"], "", "## Resultado: %s" % veredito, "", motivo + ".", "",
              "- Correções feitas no app: %d" % correcoes,
              "- Quem construiu também escreveu os testes, antes do app existir. Use antes de confiar dados importantes."]
    if t["motivo"]:
        linhas.append("- Um teste foi corrigido depois de trancado. Motivo: %s" % t["motivo"])
    if spec.get("guarda_dados"):
        linhas.append("- Os dados ficam só no aparelho e no navegador de quem usa.")
        if not r["guarda"]:
            linhas.append("- **ATENÇÃO: no endereço onde a prova foi aberta, o navegador não guarda dados.** Publicado ali, o app esquece tudo ao fechar.")
    linhas += ["- Falhou: %s. %s" % (n, " ".join(m.split())[:300]) for n, m in r["falhas"].items()]
    linhas += ["", "## Como usar", "", str(spec["uso"]), ""]
    if spec.get("pendente"):
        linhas += ["## Ficou para depois", ""] + ["- %s" % p for p in spec["pendente"]] + [""]
    (pasta / "relatorio.md").write_text("\n".join(linhas), encoding="utf-8")
    print("%s. %s." % (veredito, motivo))
    for n, m in r["falhas"].items():
        print("\n%s\n%s" % (n, m))
    if veredito == "CORRIGIR":
        print("\nCorrija o app, sem mexer nos testes, e rode montar. Restam %d correcoes." % (MAX_CORRECOES - correcoes))
    elif veredito == "PRONTO" and spec.get("guarda_dados") and not r["guarda"]:
        print("\nATENCAO: neste endereco o navegador nao guarda dados. Avise a pessoa e entregue tambem o arquivo app.html.")


def metodos(ideia):
    def palavras(t):
        t = unicodedata.normalize("NFKD", t.lower()).encode("ascii", "ignore").decode()
        return set(re.findall(r"[a-z0-9]{3,}", t))
    da_ideia = palavras(ideia)
    fichas = json.loads((AQUI / "metodos.json").read_text(encoding="utf-8"))
    fichas = fichas["skills"] if isinstance(fichas, dict) else fichas
    pontos = [(sum(1 for termo in f["termos"] if palavras(termo) and palavras(termo) <= da_ideia), f) for f in fichas]
    achadas = [f for p, f in sorted(pontos, key=lambda x: -x[0]) if p][:3]
    if not achadas:
        print("Nenhum metodo desse assunto. Siga sem ele.")
    for f in achadas:
        print("%s\n%s\n  Cuidado: %s\n" % (f["titulo"], "\n".join("  %d. %s" % x for x in enumerate(f["passos"], 1)), f.get("cuidado", "")))


def main(args):
    try:
        if len(args) == 2 and args[0] == "metodos":
            metodos(args[1])
        elif len(args) == 2 and args[0] in ("trancar", "montar"):
            {"trancar": trancar, "montar": montar}[args[0]](Path(args[1]))
        elif len(args) == 3 and args[0] in ("fechar", "retrancar"):
            {"fechar": fechar, "retrancar": retrancar}[args[0]](Path(args[1]), args[2])
        else:
            print(__doc__)
            return 2
    except Parou as exc:
        print("PAROU: %s" % exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
