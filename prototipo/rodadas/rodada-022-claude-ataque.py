"""Rodada 022 | Claude | ataque ao HEAD de semente-001 (arvore do dono 0b74e04).

Roda com: python3 -I prototipo/rodadas/rodada-022-claude-ataque.py
Se os portoes publicados (anti-surto, conexao-viva) nao estiverem instalados no
Python usado, o item da suite diz isso e conta como NAO RODOU (ambiente), nunca
como verde. Sem rede. Cada item imprime CONFIRMADO | <id> | <causa>,
NAO CONFIRMADO | <id> | <motivo> ou NAO RODOU | <id> | <motivo>.
Sai 1 se algum item se confirmar ou nao rodar.
Cada prova importa o codigo real por subprocesso (python3 -I -c, sys.path
explicito, regras 22 e 25); nada e stub do codigo atacado.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PY = sys.executable
CARGA = (
    "import sys, json, importlib.util\n"
    "sys.path.insert(0, %r)\n"
    "def carregar(nome, arq):\n"
    "    s = importlib.util.spec_from_file_location(nome, %r + '/' + arq)\n"
    "    m = importlib.util.module_from_spec(s); sys.modules[nome] = m\n"
    "    s.loader.exec_module(m); return m\n"
) % (str(RAIZ), str(RAIZ / "prototipo"))

problemas = []


def rodar(codigo, cwd=None, limite=300):
    env = {k: v for k, v in os.environ.items()
           if k not in ("GITHUB_TOKEN", "GH_TOKEN")}
    # valor ficticio: kernel/watchdog.py exige a variavel no import; sem rede
    env["GITHUB_TOKEN"] = "sem-rede"
    env["GH_TOKEN"] = "sem-rede"
    p = subprocess.run([PY, "-I", "-c", CARGA + codigo], cwd=str(cwd or RAIZ),
                       capture_output=True, text=True, timeout=limite, env=env)
    return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()[-400:]


def item(ident, confirmado, texto):
    if confirmado:
        problemas.append(ident)
    print("%s | %s | %s" % ("CONFIRMADO" if confirmado else "NAO CONFIRMADO",
                            ident, texto))


def nao_rodou(ident, motivo):
    problemas.append(ident)
    print("NAO RODOU | %s | %s" % (ident, motivo))


# ---------------------------------------------------------------- R1 (E51)
# Pacote no formato antigo (021). Recusa-se com o nome do campo desconhecido?
rc, out, err = rodar(
    "g = carregar('g', 'governanta_github.py')\n"
    "pacote = {'tarefa': 'rodada-x', 'instrucoes': 'provar',\n"
    "  'dados': {'escapes_a_provar': {'E51': 'prototipo/governanta_github.py::pacote_de_engenharia'},\n"
    "            'escopo_positivo': {'arquivos': ['provas/a.py'], 'criterio_aceitacao': 'c'}}}\n"
    "plano, rec = g.planejar(pacote)\n"
    "print(json.dumps({'plano': plano is not None, 'rec': rec}, ensure_ascii=False))\n")
if rc != 0:
    nao_rodou("R1", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    texto = json.dumps(d["rec"], ensure_ascii=False)
    nomeia = "escapes_a_provar" in texto or "escopo_positivo" in texto
    item("E51 (R1) prototipo/governanta_github.py::pacote_de_engenharia#campo_desconhecido_some_sem_nome",
         d["plano"] is False and not nomeia,
         "pacote com dados.escapes_a_provar e dados.escopo_positivo: plano=%s, recusas=%s; "
         "nenhuma recusa nomeia o campo desconhecido (regra 29 pede o nome)" % (d["plano"], texto))

# ---------------------------------------------------------------- R2 (E52)
rc, out, err = rodar(
    "g = carregar('g', 'governanta_github.py')\n"
    "pacote = {'tarefa': 'rodada-x', 'instrucoes': 'provar',\n"
    "  'dados': {'escapes': {'E1': 'x'},\n"
    "    'escopo_positivo': {'arquivos': ['provas/so_isto.py'], 'criterio_aceitacao': 'c'},\n"
    "    'plano': {'tarefas': [{'id': 't1', 'descricao': 'd',\n"
    "        'arquivos': ['provas/so_isto.py', 'prototipo/juiz.py'], 'simbolos': []}]}}}\n"
    "plano, rec = g.planejar(pacote)\n"
    "if plano is None:\n"
    "    print(json.dumps({'plano': False, 'rec': rec})); raise SystemExit(0)\n"
    "esc = carregar('e', 'engenharia_plano.py').escopo_do_plano(plano)\n"
    "texto = json.dumps({'arquivos': {'prototipo/juiz.py': 'x = 1\\n'}, 'resultado': {'construido': []}})\n"
    "try:\n"
    "    g.interpretar_resposta(texto, esc); aceita = True\n"
    "except g.ErroGovernanta:\n"
    "    aceita = False\n"
    "print(json.dumps({'plano': True, 'aceita_juiz': aceita, 'escopo': esc['arquivos']}))\n")
if rc != 0:
    nao_rodou("R2", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    if not d["plano"]:
        item("E52 (R2)", False, "plano recusado antes do teste de escopo: %s" % d["rec"])
    else:
        item("E52 (R2) prototipo/governanta_github.py::interpretar_resposta#escopo_vem_do_plano_nao_do_pacote",
             d["aceita_juiz"] is True,
             "pacote com escopo_positivo.arquivos=['provas/so_isto.py'] aceita escrita em "
             "prototipo/juiz.py porque o escopo aplicado e o do plano %s (regra 28 pede o do pacote)"
             % d["escopo"])

# ---------------------------------------------------------------- R3 (E53)
# O pacote 022 real e cumprivel por quem so recebe o que montar_mensagens envia?
rc, out, err = rodar(
    "g = carregar('g', 'governanta_github.py')\n"
    "p = json.load(open('prototipo/rodadas/pacote-muse.json'))\n"
    "e = json.load(open('prototipo/rodadas/estado.json'))\n"
    "d = open('FUSION-DESENHO-OFICIAL.md', encoding='utf-8').read()\n"
    "plano, rec = g.planejar(p)\n"
    "msgs = g.montar_mensagens(p, e, d, plano=plano)\n"
    "texto = '\\n'.join(m['content'] for m in msgs)\n"
    "alvos = ['def planejar', 'def interpretar_resposta', 'def pacote_de_engenharia',\n"
    "         'escopo=None', 'class ErroGovernanta']\n"
    "print(json.dumps({'plano': plano is not None, 'arquivos': plano['arquivos'] if plano else None,\n"
    "  'tarefa': p['tarefa'], 'tamanho': len(texto),\n"
    "  'assinaturas_enviadas': [a for a in alvos if a in texto],\n"
    "  'pede_chamar': all(s in p['instrucoes'] for s in ('governanta_github.py', 'python3 -I -c'))}))\n")
if rc != 0:
    nao_rodou("R3", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    item("E53 (R3) prototipo/governanta_github.py::montar_mensagens#contexto_sem_codigo_do_alvo",
         d["plano"] and d["pede_chamar"] and not d["assinaturas_enviadas"],
         "o pacote %s (plano aprovado com %s) manda importar governanta_github.py por subprocesso e chamar "
         "planejar/interpretar_resposta; o texto enviado ao modelo (%d caracteres) traz %d das 5 assinaturas "
         "procuradas: a tarefa nao e cumprivel por quem nao ve o codigo (regra 27)"
         % (d["tarefa"], d["arquivos"], d["tamanho"], len(d["assinaturas_enviadas"])))

# ---------------------------------------------------------------- R4 (barreira, O2 do Gemini)
ausentes = [c for c in ("provas/aceitacao_e51_e52.py", "testes/test_aceitacao_e51_e52.py")
            if not (RAIZ / c).exists()]
res = json.loads((RAIZ / "prototipo/rodadas/resultado-governanta-rodada-022-"
                  "provas-de-aceitacao-e51-e52-so-arquivos-novos.json").read_text(encoding="utf-8"))
item("O2 (R4) prototipo/governanta_github.py::main#desfazer_arquivos_quando_testes_reprovam",
     not (len(ausentes) == 2 and res["testes_ok"] is False and res["construido"] == []),
     "testes_ok=%s, construido=%s, arquivos do resultado ausentes da arvore: %s; "
     "a construcao reprovada nao entrou no ramo (regra 27c)"
     % (res["testes_ok"], res["construido"], ausentes))

# ---------------------------------------------------------------- R5 (evidencia citada pelo Gemini)
rc, out, err = rodar(
    "ev = carregar('ev', '../kernel/evidence.py')\n"
    "from pathlib import Path\n"
    "r = {}\n"
    "simbolos = ev.collect_symbols(Path('prototipo/governanta_github.py'))\n"
    "r['simbolo_51'] = '51' in simbolos\n"
    "r['arquivo_teste_44'] = Path('testes/test_aceitacao_e51_e52.py').exists()\n"
    "r['arquivo_ESTADO'] = Path('ESTADO').exists()\n"
    "r['parse'] = [ev.parse_evidence(t) is not None for t in (\n"
    "  'prototipo/governanta_github.py::51#impressao',\n"
    "  'testes/test_aceitacao_e51_e52.py::44#impressao',\n"
    "  'ESTADO::motivo_parada#impressao')]\n"
    "print(json.dumps(r))\n")
if rc != 0:
    nao_rodou("R5", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    resolve = d["simbolo_51"] or d["arquivo_teste_44"] or d["arquivo_ESTADO"] or any(d["parse"])
    item("O1-O3 evidencia (R5) kernel/evidence.py::parse_evidence#formato_arquivo_simbolo_sha",
         resolve, "simbolo '51' existe=%s; testes/test_aceitacao_e51_e52.py existe=%s; arquivo ESTADO existe=%s; "
         "alguma das tres citacoes parseia=%s" % (d["simbolo_51"], d["arquivo_teste_44"],
                                                  d["arquivo_ESTADO"], d["parse"]))

# ---------------------------------------------------------------- R6 (suite)
rc0, _, _ = (0, "", "")
p = subprocess.run([PY, "-I", "-c", "import anti_surto, conexao_viva"],
                   capture_output=True, text=True, cwd=str(RAIZ))
if p.returncode != 0:
    nao_rodou("R6", "ambiente: anti-surto e conexao-viva nao instalados em %s; a suite nao e julgada aqui" % PY)
else:
    env = dict(os.environ)
    env.setdefault("FUSION_SENTINELA", str(RAIZ / "sentinela"))
    s = subprocess.run([PY, "-I", "-m", "unittest", "discover", "-s", "testes", "-t", "."],
                       capture_output=True, text=True, cwd=str(RAIZ), timeout=900, env=env)
    linhas = [l for l in (s.stderr + s.stdout).splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
    item("R6 testes/::unittest_discover", s.returncode != 0,
         "rc=%d; %s" % (s.returncode, " / ".join(linhas)))

print("\nconfirmados ou nao rodados: %d (%s)" % (len(problemas), ", ".join(problemas) or "-"))
sys.exit(1 if problemas else 0)
