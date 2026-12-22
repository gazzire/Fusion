"""Sites e aplicativos: a prova roda num navegador de verdade."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gift_fusion import fabrica, web  # noqa: E402
from test_fabrica import EquipeFalsa, arquivo  # noqa: E402

FALTA = web.disponivel()
if FALTA and os.environ.get("EXIGE_NAVEGADOR"):
    raise SystemExit("esta prova exige navegador: " + FALTA)

SPEC = {"tipo": "web", "nome": "Agenda da Ana", "resumo": "Marca clientes", "confirmado": [], "inferido": [], "pendente": [], "conflito": [],
        "perguntas": [], "funcoes": [{"assinatura": "marcar(lista, nome)", "faz": "acrescenta", "exemplos": ['marcar([], "Ana") -> ["Ana"]']}],
        "telas": [{"nome": "Principal", "campos": [{"rotulo": "Cliente"}], "botoes": ["Marcar"]}], "mensagens": ["Diga o nome"],
        "criterios": ["guarda", "recusa vazio", "remove"], "uso": "toque em Marcar"}
LOGICA = """function marcar(lista, nome) {
  if (!nome.trim()) throw new Error("Diga o nome");
  return lista.concat([nome.trim()]);
}
function remover(lista, nome) { return lista.filter(function (n) { return n !== nome; }); }"""
PAGINA = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Agenda</title>
<style>:root{--cor:#7a2e4d} body{margin:16px;overflow-wrap:anywhere} button{min-height:44px}</style></head><body>
<h1>Agenda</h1><label for="c">Cliente</label> <input id="c"> <button id="m">Marcar</button> <p id="aviso" role="status"></p><ul id="l"></ul>
<a href="https://wa.me/5531999990000">Falar no WhatsApp</a>
<script src="logica.js"></script>
<script>
var lista = [], ruim = false, aviso = document.getElementById("aviso");
try { lista = JSON.parse(localStorage.getItem("agenda") || "[]"); if (!Array.isArray(lista)) throw 1; }
catch (e) { lista = []; ruim = true; aviso.textContent = "Dados estragados"; }
function guardar(nova) { if (ruim) return; lista = nova; localStorage.setItem("agenda", JSON.stringify(lista)); mostrar(); }
function mostrar() {
  var l = document.getElementById("l"); l.textContent = "";
  lista.forEach(function (n) {
    var li = document.createElement("li"); li.textContent = n + " ";
    var b = document.createElement("button"); b.textContent = "Cancelar"; b.onclick = function () { guardar(remover(lista, n)); };
    li.appendChild(b); l.appendChild(li);
  });
}
document.getElementById("m").onclick = function () {
  try { guardar(marcar(lista, document.getElementById("c").value)); aviso.textContent = ""; document.getElementById("c").value = ""; }
  catch (e) { aviso.textContent = e.message; }
};
mostrar();
</script></body></html>"""
TESTES = """teste("acrescenta", () => igual(marcar(["Bia"], "Ana"), ["Bia", "Ana"]));
teste("recusa vazio", () => lanca(() => marcar([], " ")));
teste("tira espaco", () => igual(marcar([], " Ana "), ["Ana"]));
teste("nao altera a lista recebida", () => { const l = ["Bia"]; igual(marcar(l, "Ana").length, 2); igual(l, ["Bia"]); });"""
P = lambda acao, **k: dict(acao=acao, **k)  # noqa: E731
MARCA = [P("preencher", campo="Cliente", valor="Ana"), P("clicar", botao="Marcar"), P("ver", texto="Ana")]
CENAS = [
    {"nome": "marca e continua", "passos": MARCA + [P("recarregar"), P("ver", texto="Ana")]},
    {"nome": "cancela um so", "passos": MARCA + [P("preencher", campo="Cliente", valor="Bia"), P("clicar", botao="Marcar"),
                                               P("clicar", botao="Cancelar", na_linha="Ana"), P("nao_ver", texto="Ana"), P("ver", texto="Bia")]},
    {"nome": "avisa vazio", "passos": [P("clicar", botao="Marcar"), P("ver", texto="Diga o nome")]},
]


def codigo(pagina=PAGINA, logica=LOGICA):
    return arquivo("logica.js", logica).replace("\n=== FIM ===", "\n") + arquivo("index.html", pagina)


def testes(cenas=CENAS):
    return arquivo("testes.js", TESTES).replace("\n=== FIM ===", "\n") + arquivo("cenas.json", json.dumps(cenas))


@unittest.skipIf(FALTA, "sem navegador: " + FALTA)
class TestNavegador(unittest.TestCase):
    def fabricar(self, constroi, testa=None):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.pasta = Path(d.name) / "x"
        self.equipe = EquipeFalsa(constroi, testa or [testes(), '{"invalidos": []}'])
        return fabrica.fabricar("agenda", dict(SPEC), self.pasta, self.equipe, avisar=lambda *_: None)

    def defeito(self, *trocas):
        pagina = PAGINA
        for a, b in trocas:
            self.assertIn(a, pagina)
            pagina = pagina.replace(a, b)
        oficina = web.Web(SPEC)
        r = oficina.rodar(oficina.ler_codigo(fabrica._blocos(codigo(pagina))), oficina.ler_testes(fabrica._blocos(testes())), set())
        return r["falhas"]

    def test_certo_de_primeira_e_entrega_instalavel(self):
        rel = self.fabricar([codigo()])
        self.assertEqual((rel["veredito"], rel["testes"], rel["correcoes"]), ("pronto", 7, 0), rel)
        html = (self.pasta / "index.html").read_text(encoding="utf-8")
        self.assertIn("function marcar", html)
        self.assertNotIn('src="logica.js"', html)
        self.assertEqual(json.loads((self.pasta / "manifest.webmanifest").read_text(encoding="utf-8"))["theme_color"], "#7a2e4d")
        self.assertTrue((self.pasta / "icone.png").read_bytes().startswith(b"\x89PNG"))

    def test_botao_ligado_errado_e_pego_pela_cena_e_corrigido(self):
        rel = self.fabricar([codigo(PAGINA.replace("guardar(remover(lista, n))", "guardar([])")), codigo()])
        self.assertEqual((rel["veredito"], rel["correcoes"]), ("pronto", 1), rel)
        self.assertIn("cancela um so", self.equipe.pedidos[-1][1])

    def test_cena_com_caminho_errado_e_consertada_por_quem_testou(self):
        torta = [dict(CENAS[0], passos=[P("preencher", campo="Clientela", valor="Ana")] + CENAS[0]["passos"][1:])] + CENAS[1:]
        reviu = json.dumps({"invalidos": [{"teste": "marca e continua", "motivo": "rótulo", "passos": CENAS[0]["passos"]}]})
        rel = self.fabricar([codigo()], [testes(torta), reviu])
        self.assertEqual((rel["veredito"], rel["testes_consertados"], rel["testes_retirados"]), ("pronto", ["marca e continua"], []), rel)

    def test_sem_cenas_de_tela_nao_aprova(self):
        torta = [dict(CENAS[0], passos=[P("preencher", campo="Clientela", valor="Ana")] + CENAS[0]["passos"][1:])] + CENAS[1:]
        for reviu in ({"teste": "marca e continua"}, {"teste": "marca e continua", "passos": MARCA}):
            rel = self.fabricar([codigo()], [testes(torta), json.dumps({"invalidos": [reviu]})])
            self.assertEqual(rel["veredito"], "sem_prova", rel)
            self.assertIn("cenas", rel["motivo"])

    def test_arquivo_escolhido_pela_pessoa(self):
        pagina = PAGINA.replace("<h1>", '<label for="f">Escolher músicas</label><input type="file" id="f" multiple onchange="aviso.textContent=[...this.files].map(f=>f.name).join()"><audio id="a"></audio><h1>')
        cenas = [{"nome": "musica", "passos": [P("anexar", campo="Escolher músicas", arquivos=["um.mp3", "dois.mp3"]), P("ver", texto="um.mp3,dois.mp3")]}] + CENAS[:2]
        oficina = web.Web(SPEC)
        r = oficina.rodar(oficina.ler_codigo(fabrica._blocos(codigo(pagina))), oficina.ler_testes(fabrica._blocos(testes(cenas))), set())
        self.assertEqual(r["falhas"], {})

    def test_testes_que_nao_rodam_sao_recusados(self):
        with self.assertRaisesRegex(ValueError, "não roda"):
            web.Web.ler_testes(fabrica._blocos(testes().replace('teste("acrescenta"', 'test("acrescenta"')))

    def test_pagina_certa_passa_em_tudo(self):
        self.assertEqual(self.defeito(), {})

    def test_defeitos_que_todo_app_precisa_evitar(self):
        geral = "(usar a página no celular)"
        casos = {
            "perdeu os dados estragados": (("if (ruim) return; ", ""),),
            "quebra com dados estragados": (("try { lista = JSON", "{ lista = JSON"), ("catch (e) { lista = []; ruim = true; aviso.textContent = \"Dados estragados\"; }", "")),
            "passa da largura": (("<h1>", '<h1 style="width:600px">'),),
            "campo sem rótulo": (('<label for="c">Cliente</label> <input id="c">', '<label for="c">Cliente</label> <input id="c"><input id="d">'),),
            "arquivo de fora": (("<h1>", '<img src="https://exemplo.com/a.png" alt=""><h1>'),),
            "texto vira HTML": (("li.textContent = n + \" \"", "li.innerHTML = n"),),
        }
        for nome, trocas in casos.items():
            with self.subTest(nome):
                self.assertIn(geral, self.defeito(*trocas))

    def test_nao_continua_depois_de_recarregar(self):
        self.assertIn("marca e continua", self.defeito(('localStorage.setItem("agenda", JSON.stringify(lista)); ', "")))

    def test_data_link_e_escolha(self):
        pagina = PAGINA.replace("<h1>", '<label for="d">Dia</label><input type="date" id="d" oninput="aviso.textContent=\'dia \'+this.value">'
                                '<label for="s">Serviço</label><select id="s"><option>Corte</option><option>Unha</option></select><h1>')
        cenas = [{"nome": "campos", "passos": [P("preencher", campo="Dia", valor="12/03/2026"), P("ver", texto="dia 2026-03-12"),
                                               P("escolher", campo="Serviço", valor="Unha"), P("link", nome="Falar no WhatsApp", contem="wa.me/5531")]}] + CENAS[:2]
        oficina = web.Web(SPEC)
        r = oficina.rodar(oficina.ler_codigo(fabrica._blocos(codigo(pagina))), oficina.ler_testes(fabrica._blocos(testes(cenas))), set())
        self.assertEqual(r["falhas"], {})


class TestFormato(unittest.TestCase):
    def test_recusa_resposta_incompleta(self):
        oficina = web.Web(SPEC)
        for ruim in (arquivo("index.html", PAGINA), codigo(logica="const marcar = 1;"), codigo(PAGINA.replace('src="logica.js"', "")),
                     codigo(PAGINA.replace("</html>", ""))):
            with self.assertRaises(ValueError):
                oficina.ler_codigo(fabrica._blocos(ruim))

    def test_recusa_cena_que_nao_confere_nada(self):
        for ruins in (CENAS[:2], CENAS[:2] + [{"nome": "x", "passos": [P("clicar", botao="Marcar")]}],
                      CENAS[:2] + [{"nome": "x", "passos": [P("voar"), P("ver", texto="a")]}], CENAS + CENAS[:1]):
            with self.assertRaises(ValueError):
                web.Web.ler_testes(fabrica._blocos(testes(ruins)))

    def test_terminal_so_quando_a_pessoa_pede(self):
        self.assertEqual(fabrica.escolher_tipo("um script em Python que renomeia arquivos"), "programa")
        if not FALTA:
            self.assertEqual(fabrica.escolher_tipo("agenda para meu salão"), "web")


if __name__ == "__main__":
    unittest.main()
