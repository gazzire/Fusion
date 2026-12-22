"""Sites e aplicativos que abrem no navegador e no celular, testados numa tela de verdade.

A lógica fica em logica.js e a tela em index.html. Na entrega, tudo vira um index.html só,
mais os arquivos que permitem instalar no celular. O código gerado só roda no navegador.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import struct
import subprocess
import zlib
from pathlib import Path

ESPECIFICAR = """Você transforma uma ideia em especificação curta para um site ou aplicativo que abre no navegador e no celular, sem servidor.
Responda SOMENTE com um objeto JSON, sem texto em volta, com estes campos:
"nome": nome curto; "resumo": uma frase;
"confirmado": lista do que a pessoa disse claramente; "inferido": lista do que você completou; "pendente": lista do que ficou para depois;
"conflito": lista de pontos contraditórios que a pessoa precisa decidir (vazia se não houver);
"perguntas": de 0 a 3 dúvidas que mudam o resultado, cada uma {"pergunta": "...", "adotado": "o que a especificação já adota se a pessoa não responder"};
"funcoes": lista de 2 a 8 funções puras de logica.js, cada uma com "assinatura" (JavaScript, só nome e parâmetros, como somar(a, b)), "faz" e "exemplos" (1 a 3 textos "chamada -> resultado exato em JSON");
"telas": lista de telas ou seções, cada uma {"nome", "campos": [{"rotulo", "tipo", "opcoes"}], "botoes": ["texto exato"], "mostra": ["o que aparece e em que formato exato"]};
"mensagens": lista com as frases exatas que o app mostra e quando;
"criterios": lista de 5 a 12 regras verificáveis, incluindo entrada inválida e o que continua guardado depois de fechar;
"uso": como a pessoa usa, em português simples.
O que dá para fazer: guardar dados e arquivos no aparelho, abrir arquivo que a pessoa escolhe (foto, câmera, música, PDF, planilha CSV), tocar áudio e vídeo escolhidos, baixar arquivo, imprimir, calcular, link para WhatsApp, telefone, e-mail e mapa.
Google Drive, Dropbox e parecidos: sem login, a pessoa toca em escolher arquivos e o próprio celular oferece o Drive; diga isso em "inferido" e não prometa ler a pasta sozinho.
Regras: quem usa é leigo, no celular. A primeira tela da lista é a que abre; em "mostra" diga o botão que leva a cada outra tela. Prefira poucas telas; o que é usado junto fica junto. Funções puras não leem tela, armazenamento nem data de hoje: recebem tudo por parâmetro, não alteram o que recebem, e recusam entrada inválida lançando Error com mensagem dita na especificação. Datas aparecem como DD/MM/AAAA. Diga exatamente o formato dos objetos. Os dados ficam guardados no próprio aparelho. Não prometa login, pagamento, envio automático nem dados compartilhados entre aparelhos: se a ideia pedir, ponha em "pendente" e diga. Num site de apresentação, dado que a pessoa não deu (telefone, endereço, preço, depoimento) nunca é inventado: aparece entre colchetes, como [seu telefone], e entra em "perguntas". Todo exemplo precisa concordar com os critérios. Escreva em português."""

CONSTRUIR = """Você cria sites e aplicativos bonitos e simples para celular com HTML, CSS e JavaScript puros. Siga a especificação à risca: mesmas funções, rótulos, botões, mensagens e formatos.
logica.js: só as funções da especificação e auxiliares, declaradas com function nome(...) no nível de cima, sem import, export, tela ou armazenamento.
index.html: página completa em português, com <meta name="viewport">, o CSS dentro de <style>, <script src="logica.js"></script> e depois o seu <script>.
Regras da página: nenhuma biblioteca, fonte, imagem ou endereço de fora, exceto links <a href> em que a pessoa clica. Todo campo tem <label for>. Botão é <button> com o texto exato. Cada item de lista é um <li> ou <tr>, com os botões do item dentro dele. Mostre texto digitado com textContent, nunca innerHTML. Mensagens aparecem na própria página, sem alert, confirm nem prompt. Texto comprido quebra a linha (overflow-wrap: anywhere) e nada passa da largura de 375 px. A mensagem de erro não apaga o que a pessoa digitou.
Escolha de arquivo é <input type="file"> com <label for>, aceitando vários quando fizer sentido; arquivos escolhidos ficam no IndexedDB. Dados em localStorage, relidos ao abrir. Se o que está guardado não puder ser lido, avise na tela, não quebre e não grave nada por cima, em nenhum botão, até a pessoa tocar num botão chamado "Apagar dados estragados e recomeçar".
Visual: cuidado, com hierarquia clara, bom espaço, botões de pelo menos 44 px de altura, contraste forte e uma cor principal que combine com o assunto.
Responda SOMENTE neste formato:
=== ARQUIVO: logica.js ===
(código)
=== ARQUIVO: index.html ===
(código)
=== FIM ==="""

TESTAR = """Você tenta provar que um app está errado. Use SOMENTE a especificação; você não vê o código. Escreva dois arquivos.
testes.js testa as funções de logica.js, que já estão carregadas. Use só isto: teste("nome", () => { ... }), igual(veio, esperado), verdade(valor), lanca(() => chamada). De 6 a 14 testes pequenos, com valores calculados à mão, casos de borda e entrada inválida. Nada de import, tela ou armazenamento.
cenas.json descreve uma pessoa usando a tela. É uma lista de 4 a 8 cenas {"nome": "...", "passos": [...]}. Cada cena começa com o app vazio, sem nada guardado. Passos possíveis:
{"acao": "preencher", "campo": "rótulo exato", "valor": "texto"}, {"acao": "escolher", "campo": "rótulo", "valor": "opção"}, {"acao": "marcar", "campo": "rótulo"}, {"acao": "anexar", "campo": "rótulo", "arquivos": ["nome.mp3"]}, {"acao": "clicar", "botao": "texto exato"}, {"acao": "ver", "texto": "trecho"}, {"acao": "nao_ver", "texto": "trecho"}, {"acao": "link", "nome": "texto do link", "contem": "trecho do endereço"}, {"acao": "recarregar"}.
Em clicar e ver, "na_linha": "trecho do item" limita ao item da lista que tem esse trecho.
Nas cenas, hoje é 10/03/2026 e datas são digitadas como DD/MM/AAAA. A cena começa na primeira tela da especificação: se um campo ou botão fica em outra, clique antes no botão que leva a ela. Comece pelo que a pessoa pediu: cada item de "confirmado" que se faz na tela precisa de uma cena que o prove até o fim, inclusive o que ele proíbe (faça a tentativa proibida e confira a recusa). Inclua uma cena que recarrega e confere que o dado continua (se o app guarda dados), uma com entrada inválida e uma com cada ação principal. Em "ver", use só o que a pessoa digitou ou frases escritas na especificação, em trechos curtos; em "nao_ver", cuidado com texto que continua em campos, opções ou títulos.
Não invente regra, rótulo, mensagem ou formato que a especificação não diz. Nenhum nome se repete.
Responda SOMENTE neste formato:
=== ARQUIVO: testes.js ===
(código)
=== ARQUIVO: cenas.json ===
(JSON)
=== FIM ==="""

ACOES = {"preencher": ("campo", "valor"), "escolher": ("campo", "valor"), "marcar": ("campo",), "anexar": ("campo", "arquivos"), "clicar": ("botao",),
         "ver": ("texto",), "nao_ver": ("texto",), "link": ("nome", "contem"), "recarregar": ()}


class SemNavegador(Exception):
    pass


def _ambiente():
    ambiente = {k: os.environ[k] for k in ("PATH", "HOME", "TMPDIR", "SYSTEMROOT", "LOCALAPPDATA", "PROGRAMFILES",
                                           "PROGRAMFILES(X86)", "GIFT_FUSION_CHROME", "NODE_PATH") if k in os.environ}
    npm = shutil.which("npm")
    if "NODE_PATH" not in ambiente and npm:
        r = subprocess.run([npm, "root", "-g"], capture_output=True, text=True, timeout=30)
        ambiente["NODE_PATH"] = r.stdout.strip()
    return ambiente


def _navegador(pedido, tempo=240):
    if not shutil.which("node"):
        raise SemNavegador("falta o Node.js")
    try:
        r = subprocess.run(["node", str(Path(__file__).with_name("tela.js"))], input=json.dumps(pedido), capture_output=True,
                           text=True, encoding="utf-8", timeout=tempo, env=_ambiente())
    except subprocess.TimeoutExpired:
        return {"total": 0, "falhas": {"(geral)": "a página travou o navegador"}, "defeito": ""}
    if r.returncode or not r.stdout.strip():
        return {"total": 0, "falhas": {"(geral)": r.stderr[-700:] or "o navegador caiu"}, "defeito": ""}
    dados = json.loads(r.stdout.strip().splitlines()[-1])
    if dados.get("semNavegador"):
        raise SemNavegador(dados["semNavegador"])
    return dados


def disponivel():
    """"" se dá para testar tela aqui; senão, o que falta."""
    try:
        r = _navegador({"logica": "", "html": "<!doctype html><title>x</title><p>ok</p>", "testes": "", "cenas": []}, 60)
        return "" if not r["falhas"] else next(iter(r["falhas"].values()))
    except (SemNavegador, OSError, ValueError, subprocess.SubprocessError) as exc:
        return str(exc)


def _nome(assinatura):
    return assinatura.split("(")[0].strip()


class Web:
    """Mesmo papel de fabrica.Programa, para o que abre no navegador."""
    CONSTRUIR, TESTAR = CONSTRUIR, TESTAR
    ARQUIVOS = "logica.js e o index.html"

    def __init__(self, spec):
        self.funcoes = [_nome(f["assinatura"]) for f in spec["funcoes"]]

    @staticmethod
    def assinatura(texto):
        limpa = re.sub(r"^\s*(?:async\s+)?function\s+", "", str(texto)).strip().rstrip(" ;{")
        if not re.fullmatch(r"[A-Za-z_$][\w$]*\s*\([^()]*(?:\([^()]*\)[^()]*)*\)", limpa):
            raise ValueError("assinatura inválida: %s" % limpa[:60])
        return limpa

    def ler_codigo(self, blocos):
        faltam = {"logica.js", "index.html"} - set(blocos)
        if faltam:
            raise ValueError("a resposta não trouxe %s" % ", ".join(sorted(faltam)))
        logica, html = blocos["logica.js"], blocos["index.html"]
        ausentes = [f for f in self.funcoes if not re.search(r"^\s*(?:async\s+)?function\s+%s\s*\(" % re.escape(f), logica, re.M)]
        if ausentes:
            raise ValueError("logica.js não declara: %s" % ", ".join(ausentes))
        if not re.search(r'<script\s+src=["\'](?:\./)?logica\.js["\']\s*>\s*</script>', html):
            raise ValueError("index.html não carrega logica.js")
        if "</html>" not in html.lower() or 'name="viewport"' not in html:
            raise ValueError("index.html incompleto")
        return {"logica.js": logica, "index.html": re.sub(r'src=(["\'])\./logica\.js', r"src=\1logica.js", html)}

    MIN_CENAS = 3

    @staticmethod
    def _conferir_cena(c):
        if not c.get("nome") or not c.get("passos"):
            raise ValueError("cena sem nome ou sem passos")
        if not any(s.get("acao") in ("ver", "nao_ver", "link") for s in c["passos"]):
            raise ValueError("a cena %s não confere nada" % c["nome"])
        for s in c["passos"]:
            if s.get("acao") not in ACOES or any(k not in s for k in ACOES[s["acao"]]):
                raise ValueError("passo inválido em %s: %s" % (c["nome"], json.dumps(s, ensure_ascii=False)[:90]))

    @classmethod
    def ler_testes(cls, blocos):
        if not {"testes.js", "cenas.json"} <= set(blocos):
            raise ValueError("a resposta não trouxe testes.js e cenas.json")
        cenas = json.loads(blocos["cenas.json"])
        cenas = cenas.get("cenas") if isinstance(cenas, dict) else cenas
        if not isinstance(cenas, list) or len(cenas) < 3:
            raise ValueError("menos de três cenas")
        nomes = re.findall(r"""\bteste\(\s*(["'`])(.+?)\1\s*,""", blocos["testes.js"])
        nomes = [n for _, n in nomes] + [str(c.get("nome")) for c in cenas]
        if len(set(nomes)) != len(nomes):
            raise ValueError("há testes com o mesmo nome")
        for c in cenas:
            cls._conferir_cena(c)
        # arquivo de testes quebrado é erro de quem testa, não de quem construiu
        abre = _navegador({"logica": "", "html": "", "testes": blocos["testes.js"], "cenas": []})
        quebra = [m for n, m in abre["falhas"].items() if n.startswith("(")]
        if quebra or abre["total"] < 4:
            raise ValueError("testes.js não roda: %s" % (quebra[0][:90] if quebra else "menos de quatro testes"))
        return {"testes.js": blocos["testes.js"], "cenas": cenas}

    @staticmethod
    def _pedido(codigo, testes, fora, **extra):
        return dict(logica=codigo["logica.js"], html=codigo["index.html"], testes=testes["testes.js"], cenas=testes["cenas"],
                    pular=sorted(fora), **extra)

    @classmethod
    def consertar(cls, testes, nome, passos):
        """Cena que quem testou reescreveu, por ter errado o caminho. Não pode conferir menos que antes."""
        def confere(lista):
            return sum(1 for s in lista if s.get("acao") in ("ver", "nao_ver", "link"))
        nova = {"nome": nome, "passos": passos}
        for i, c in enumerate(testes["cenas"]):
            if c["nome"] == nome and isinstance(passos, list) and confere(passos) >= confere(c["passos"]):
                try:
                    cls._conferir_cena(nova)
                except (ValueError, AttributeError):
                    return False
                testes["cenas"][i] = nova
                return True
        return False

    def basta(self, testes, fora):
        """Sem cenas de uso da tela, teste de lógica sozinho não aprova app."""
        vivas = [c for c in testes["cenas"] if c["nome"] not in fora]
        return "" if len(vivas) >= self.MIN_CENAS else "só %d cenas de uso da tela valeram; preciso de %d" % (len(vivas), self.MIN_CENAS)

    def rodar(self, codigo, testes, fora):
        r = _navegador(self._pedido(codigo, testes, fora))
        defeito = r.pop("defeito", "")
        if defeito:
            r["falhas"]["(usar a página no celular)"] = defeito
        return r

    def provam(self, codigo, testes, fora):
        r = _navegador(self._pedido(codigo, testes, fora, vazias=self.funcoes))
        return len([n for n in r["falhas"] if not n.startswith("(")]), r["total"]

    @staticmethod
    def fontes(testes, nomes):
        partes = [json.dumps(c, ensure_ascii=False) for c in testes["cenas"] if c["nome"] in nomes]
        blocos = re.split(r"(?=^\s*teste\()", testes["testes.js"], flags=re.M)
        return "\n\n".join(partes + [b.strip() for b in blocos if any(re.match(r"\s*teste\(\s*[\"'`]" + re.escape(n) + "[\"'`]", b) for n in nomes)])

    @staticmethod
    def texto_codigo(codigo):
        return "".join("=== ARQUIVO: %s ===\n%s\n" % kv for kv in codigo.items())

    @staticmethod
    def texto_testes(testes):
        return testes["testes.js"] + "\n\n" + json.dumps(testes["cenas"], ensure_ascii=False)

    def gravar(self, pasta, codigo, testes, spec):
        if codigo:
            for nome, conteudo in montar(codigo, spec).items():
                (pasta / nome).write_bytes(conteudo)
        prova = pasta / "prova"
        prova.mkdir(exist_ok=True)
        if codigo:
            (prova / "logica.js").write_text(codigo["logica.js"], encoding="utf-8")
            (prova / "index.html").write_text(codigo["index.html"], encoding="utf-8")
        if testes:
            (prova / "testes.js").write_text(testes["testes.js"], encoding="utf-8")
            (prova / "cenas.json").write_text(json.dumps(testes["cenas"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    COMO_ABRIR = ("Para abrir no computador: dois cliques em `index.html`. Para usar no celular e instalar como aplicativo, os arquivos "
                  "precisam estar num endereço https: envie `index.html`, `sw.js`, `manifest.webmanifest` e `icone.png` para a sua "
                  "hospedagem e abra o endereço. No Android, o Chrome mostra Instalar aplicativo no menu; no iPhone, use Compartilhar e "
                  "Adicionar à Tela de Início. Os dados ficam guardados só no aparelho de quem usa.")


def _icone(cor, lado=512):
    """Ícone liso com um quadrado claro no centro, sem depender de nada."""
    fundo, claro = bytes(cor) + b"\xff", b"\xff\xff\xff\xff"
    a, b = lado * 5 // 16, lado * 11 // 16
    lisa = b"\0" + fundo * lado
    meio = b"\0" + fundo * a + claro * (b - a) + fundo * (lado - b)
    dados = b"".join(meio if a <= y < b else lisa for y in range(lado))

    def parte(tipo, corpo):
        return struct.pack(">I", len(corpo)) + tipo + corpo + struct.pack(">I", zlib.crc32(tipo + corpo))
    return b"\x89PNG\r\n\x1a\n" + parte(b"IHDR", struct.pack(">IIBBBBB", lado, lado, 8, 6, 0, 0, 0)) + \
        parte(b"IDAT", zlib.compress(dados, 9)) + parte(b"IEND", b"")


def montar(codigo, spec):
    """Junta tudo num index.html que abre sozinho e nos arquivos de instalação no celular."""
    html = codigo["index.html"]
    logica = codigo["logica.js"].replace("</script", "<\\/script")
    html = re.sub(r'<script\s+src=["\']logica\.js["\']\s*>\s*</script>', lambda _: "<script>\n" + logica + "\n</script>", html, count=1)
    achada = re.search(r'<meta\s+name="theme-color"\s+content="#([0-9a-fA-F]{6})"', html) or \
        re.search(r"--(?:cor|primaria|principal|primary)[\w-]*\s*:\s*#([0-9a-fA-F]{6})", html)
    hexa = achada.group(1) if achada else "1f5f8b"
    cabeca = ('<link rel="manifest" href="manifest.webmanifest">\n<link rel="icon" href="icone.png">\n<link rel="apple-touch-icon" href="icone.png">\n'
              '<script>if (location.protocol === "https:" && "serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(function () {});</script>\n')
    html = re.sub(r"</head>", lambda _: cabeca + "</head>", html, count=1, flags=re.I)
    nome = spec["nome"].replace("_", " ").strip() or "App"
    manifesto = {"name": nome, "short_name": nome[:12], "description": spec["resumo"], "lang": "pt-BR", "start_url": "./", "scope": "./",
                 "display": "standalone", "background_color": "#ffffff", "theme_color": "#" + hexa,
                 "icons": [{"src": "icone.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}
    versao = "%08x" % zlib.crc32(html.encode("utf-8"))
    sw = ('const VERSAO = "%s-%s";\nconst ARQUIVOS = ["./", "index.html", "manifest.webmanifest", "icone.png"];\n'
          'self.addEventListener("install", (e) => e.waitUntil(caches.open(VERSAO).then((c) => c.addAll(ARQUIVOS)).then(() => self.skipWaiting())));\n'
          'self.addEventListener("activate", (e) => e.waitUntil(caches.keys().then((k) => Promise.all(k.filter((n) => n !== VERSAO && n.startsWith(VERSAO.slice(0, -8))).map((n) => caches.delete(n)))).then(() => self.clients.claim())));\n'
          'self.addEventListener("fetch", (e) => { if (e.request.method === "GET" && new URL(e.request.url).origin === location.origin) e.respondWith(caches.open(VERSAO).then((c) => c.match(e.request)).then((r) => r || fetch(e.request))); });\n'
          % (re.sub(r"[^a-z0-9]+", "-", nome.lower()), versao))
    return {"index.html": html.encode("utf-8"), "manifest.webmanifest": json.dumps(manifesto, ensure_ascii=False, indent=1).encode("utf-8"),
            "sw.js": sw.encode("utf-8"), "icone.png": _icone(bytes.fromhex(hexa))}
