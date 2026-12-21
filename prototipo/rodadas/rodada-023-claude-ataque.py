"""Rodada 023 | Claude | ataque ao HEAD de semente-001 (arvore fe59c61 do dono, com as correcoes de E51 a E53).

Roda com: python3 -I prototipo/rodadas/rodada-023-claude-ataque.py
Alvo: pacote 023 (congelado pelo hash do commit, regra 30c: o ataque nao le o
pacote vigente, que a proxima rodada troca), resultado da Governanta 023,
fluxo governanta.yml e a arvore vigente. Sem rede, sem token.
Cada item imprime CONFIRMADO | <id> | <causa>, NAO CONFIRMADO | <id> | <motivo>
ou NAO RODOU | <id> | <motivo>. Sai 1 se algum item se confirmar ou nao rodar.
Se anti-surto e conexao-viva nao estiverem instalados, o item da suite diz
NAO RODOU (ambiente), nunca verde (regra 30e).
Determinismo: nenhum item usa processo concorrente nem relogio; duas execucoes
seguidas dao a mesma saida.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PY = sys.executable
PACOTE_023 = "aa7d055:prototipo/rodadas/pacote-muse.json"
BASE_FLUXO_ANTIGO = "c873e6b"
RESULTADO = ("prototipo/rodadas/resultado-governanta-rodada-023-provas-e51-e52-"
             "com-contrato-de-api-so-arquivos-novos.json")
CARGA = (
    "import sys, json, importlib.util\n"
    "def carregar(nome, arq):\n"
    "    s = importlib.util.spec_from_file_location(nome, %r + '/' + arq)\n"
    "    m = importlib.util.module_from_spec(s); sys.modules[nome] = m\n"
    "    s.loader.exec_module(m); return m\n"
) % str(RAIZ / "prototipo")

problemas = []


def rodar(codigo, entrada=None, limite=300):
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GH_TOKEN")}
    p = subprocess.run([PY, "-I", "-c", CARGA + codigo], cwd=str(RAIZ), input=entrada,
                       capture_output=True, text=True, timeout=limite, env=env)
    return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()[-400:]


def git(*args):
    p = subprocess.run(["git", *args], cwd=str(RAIZ), capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr.strip()[-300:]


def item(ident, confirmado, texto):
    if confirmado:
        problemas.append(ident)
    print("%s | %s | %s" % ("CONFIRMADO" if confirmado else "NAO CONFIRMADO", ident, texto))


def nao_rodou(ident, motivo):
    problemas.append(ident)
    print("NAO RODOU | %s | %s" % (ident, motivo))


# ---------------------------------------------------------------- R1 (E51)
# Pacote sintetico no formato antigo (regra 30c), nunca o pacote vigente.
rc, out, err = rodar(
    "g = carregar('g', 'governanta_github.py')\n"
    "pacote = {'tarefa': 'rodada-x', 'instrucoes': 'provar',\n"
    "  'dados': {'escapes_a_provar': {'E51': 'x'},\n"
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

# ---------------------------------------------------------------- R3 (E54, O2 do Gemini)
# O plano do pacote 023 exige so os testes que as instrucoes do mesmo pacote nomeiam?
rcg, pacote_txt, errg = git("show", PACOTE_023)
if rcg != 0:
    nao_rodou("R3", "git show %s falhou: %s" % (PACOTE_023, errg))
else:
    rc, out, err = rodar(
        "import re\n"
        "g = carregar('g', 'governanta_github.py')\n"
        "p = json.loads(sys.stdin.read())\n"
        "plano, rec = g.planejar(p)\n"
        "ids = [t['id'] for t in plano['testes_aceitacao']] if plano else None\n"
        "nomeados = sorted(set(re.findall(r'test_aceitacao_E\\d+', p['instrucoes'])))\n"
        "print(json.dumps({'plano': plano is not None, 'rec': rec, 'ids': ids, 'nomeados': nomeados,\n"
        "  'escapes': sorted(p['dados']['escapes'])}))\n", entrada=pacote_txt)
    if rc != 0:
        nao_rodou("R3", "import falhou: " + err)
    else:
        d = json.loads(out.splitlines()[-1])
        if not d["plano"]:
            item("E54 (R3)", False, "plano do pacote 023 recusado: %s" % d["rec"])
        else:
            extras = sorted(set(d["ids"]) - set(d["nomeados"]))
            item("E54 (R3) prototipo/governanta_github.py::pacote_de_engenharia#fugas_vem_de_dados_escapes",
                 bool(extras),
                 "plano aprovado do pacote 023 exige os testes %s; as instrucoes do mesmo pacote nomeiam %s; "
                 "dados.escapes tem %s; extras exigidos pelo plano e nao pedidos pelo contrato: %s"
                 % (d["ids"], d["nomeados"], d["escapes"], extras))

# ---------------------------------------------------------------- R4 (E53 resolvido pelo contrato?)
if rcg == 0:
    rc, out, err = rodar(
        "g = carregar('g', 'governanta_github.py')\n"
        "p = json.loads(sys.stdin.read())\n"
        "e = {}\n"
        "d = open('FUSION-DESENHO-OFICIAL.md', encoding='utf-8').read()\n"
        "plano, rec = g.planejar(p)\n"
        "msgs = g.montar_mensagens(p, e, d, plano=plano)\n"
        "texto = '\\n'.join(m['content'] for m in msgs)\n"
        "alvos = ['g.planejar(pacote: dict)', 'g.interpretar_resposta(texto: str', 'ErroGovernanta',\n"
        "         'escopo_do_plano', 'CONFIRMADO | E', 'NAO RODOU']\n"
        "print(json.dumps({'tamanho_pacote': len(json.dumps(p, ensure_ascii=False)),\n"
        "  'faltam': [a for a in alvos if a not in texto]}))\n", entrada=pacote_txt)
    if rc != 0:
        nao_rodou("R4", "import falhou: " + err)
    else:
        d = json.loads(out.splitlines()[-1])
        item("E53 (R4) prototipo/governanta_github.py::montar_mensagens#contrato_chega_ao_modelo",
             bool(d["faltam"]) or d["tamanho_pacote"] > 8000,
             "pacote 023 tem %d caracteres (limite enviado 8000); pecas do contrato que nao chegam ao "
             "modelo: %s" % (d["tamanho_pacote"], d["faltam"]))

# ---------------------------------------------------------------- R5 (O1: ambiente do fluxo)
r1, antigo, _ = git("show", "%s:.github/workflows/governanta.yml" % BASE_FLUXO_ANTIGO)
vigente = (RAIZ / ".github/workflows/governanta.yml").read_text(encoding="utf-8")
if r1 != 0:
    nao_rodou("R5", "git show do fluxo antigo falhou")
else:
    pip = "pip install anti-surto==1.0.0 conexao-viva==1.0.0"
    res = json.loads((RAIZ / RESULTADO).read_text(encoding="utf-8"))
    falhas = re.search(r"failures=(\d+)", res["saida_testes"])
    item("O1 (R5) .github/workflows/governanta.yml::Instalar_os_dois_portoes#fluxo_que_gerou_o_resultado",
         pip not in vigente,
         "no commit %s (que gerou o resultado) o fluxo instala os portoes=%s; no HEAD instala=%s; "
         "failures do resultado=%s. A causa das falhas de ambiente ja esta corrigida pelo dono; "
         "nao e escape do HEAD" % (BASE_FLUXO_ANTIGO, pip in antigo, pip in vigente,
                                   falhas.group(1) if falhas else "?"))

# ---------------------------------------------------------------- R6 (O1, O3, O4: citacoes e entrega)
cita_muse = (RAIZ / "prototipo/rodadas/resultado-muse-rodada-023-provas-e51-e52-com-contrato-de-api-"
             "so-arquivos-novos.json").exists()
cita_viva = (RAIZ / "testes/test_aceitacao_viva.py").exists()
ausentes = [c for c in ("provas/aceitacao_e51_e52.py", "testes/test_aceitacao_e51_e52.py")
            if not (RAIZ / c).exists()]
res = json.loads((RAIZ / RESULTADO).read_text(encoding="utf-8"))
item("O1 (R6) resultado-governanta-rodada-023#entrega_nula_barreira",
     not (len(ausentes) == 2 and res["testes_ok"] is False and res["construido"] == []) or cita_muse or cita_viva,
     "resultado-muse-rodada-023 existe=%s; testes/test_aceitacao_viva.py existe=%s; testes_ok=%s, "
     "construido=%s, arquivos da entrega ausentes da arvore=%s: a barreira descartou a construcao "
     "reprovada, nenhum residuo no ramo" % (cita_muse, cita_viva, res["testes_ok"], res["construido"], ausentes))

# ---------------------------------------------------------------- R7 (suite com os portoes; O3 e O4)
p = subprocess.run([PY, "-I", "-c", "import anti_surto, conexao_viva"],
                   capture_output=True, text=True, cwd=str(RAIZ))
if p.returncode != 0:
    nao_rodou("R7", "ambiente: anti-surto e conexao-viva nao instalados em %s; a suite nao e julgada aqui" % PY)
else:
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_TOKEN", "GH_TOKEN")}
    env.setdefault("FUSION_SENTINELA", str(RAIZ / "sentinela"))
    alvos_gemini = ["testes.test_portoes_conexao_viva.TestPortoesConexaoViva.test_item_fora_do_escopo_reprova_o_fechamento"]
    s = subprocess.run([PY, "-I", "-m", "unittest", "discover", "-s", "testes", "-t", "."],
                       capture_output=True, text=True, cwd=str(RAIZ), timeout=900, env=env)
    linhas = [l for l in (s.stderr + s.stdout).splitlines() if l.startswith(("Ran ", "OK", "FAILED"))]
    nomes = [l for l in (s.stderr + s.stdout).splitlines() if l.startswith(("FAIL:", "ERROR:"))]
    ctx = (s.stderr + s.stdout)
    gemini_dentro = ("test_item_fora_do_escopo_reprova_o_fechamento" not in " ".join(nomes)
                     and "test_1_aplicativo_reunioes_ponta_a_ponta" not in " ".join(nomes))
    item("R7 testes/::unittest_discover (suite inteira)", s.returncode != 0,
         "rc=%d; %s; testes que falham: %s; os dois testes citados por O3 e O4 falham=%s"
         % (s.returncode, " / ".join(linhas), [n[:110] for n in nomes] or "nenhum", not gemini_dentro))

# ---------------------------------------------------------------- R9 (E55: teste do dono le o pacote vivo)
alvo_teste = RAIZ / "testes/test_escapes_e51_e52_e53.py"
rc9, out9, err9 = rodar(
    "import subprocess\n"
    "p = subprocess.run([sys.executable, '-I', '-m', 'unittest', 'discover', '-s', 'testes', '-t', '.',\n"
    "    '-p', 'test_escapes_e51_e52_e53.py', '-k', 'test_pacote_real_da_rodada_021_gera_plano'],\n"
    "    capture_output=True, text=True)\n"
    "print(json.dumps({'rc': p.returncode, 'cauda': (p.stdout + p.stderr)[-200:]}))\n")
rcz, congelado, _ = git("show", "7bb93db:prototipo/rodadas/pacote-muse.json")
if rc9 != 0 or rcz != 0 or not alvo_teste.exists():
    nao_rodou("R9", "teste, subprocesso ou fixture 7bb93db indisponivel: %s" % err9)
else:
    d = json.loads(out9.splitlines()[-1])
    le_vivo = "prototipo/rodadas/pacote-muse.json" in alvo_teste.read_text(encoding="utf-8")
    rc, outc, errc = rodar(
        "g = carregar('g', 'governanta_github.py')\n"
        "plano, rec = g.planejar(json.loads(sys.stdin.read()))\n"
        "print(json.dumps({'plano': plano is not None, 'arquivos': plano['arquivos'] if plano else None}))\n",
        entrada=congelado)
    cong = json.loads(outc.splitlines()[-1]) if rc == 0 else {}
    esperado = ["provas/aceitacao_e26_a_e30.py", "provas/aceitacao_e45_a_e50.py"]
    item("E55 (R9) testes/test_escapes_e51_e52_e53.py::test_pacote_real_da_rodada_021_gera_plano#le_pacote_vivo",
         d["rc"] != 0 and le_vivo and cong.get("arquivos") == esperado,
         "o teste le prototipo/rodadas/pacote-muse.json vigente=%s e falha (rc=%s) porque o pacote vigente nao e o 021; "
         "o pacote 021 congelado em 7bb93db da plano com %s, que e o que o teste espera" % (le_vivo, d["rc"], cong.get("arquivos")))

# ---------------------------------------------------------------- R10 (E56: excecao crua em planejar)
rc, out, err = rodar(
    "g = carregar('g', 'governanta_github.py')\n"
    "res = {}\n"
    "esc = {'arquivos': ['provas/so_isto.py'], 'criterio_aceitacao': 'c'}\n"
    "for rotulo, arq in (('ponto_barra', './provas/so_isto.py'), ('barra_dupla', 'provas//so_isto.py'),\n"
    "                    ('subida', 'provas/../prototipo/juiz.py'), ('absoluto', '/etc/x.py')):\n"
    "    p = {'tarefa': 'r', 'instrucoes': 'x', 'dados': {'escapes': {'E1': 'x'}, 'escopo_positivo': esc,\n"
    "         'plano': {'tarefas': [{'id': 't1', 'descricao': 'd', 'arquivos': [arq], 'simbolos': []}]}}}\n"
    "    try:\n"
    "        plano, rec = g.planejar(p); res[rotulo] = 'devolveu'\n"
    "    except BaseException as exc:\n"
    "        res[rotulo] = type(exc).__name__\n"
    "print(json.dumps(res))\n")
if rc != 0:
    nao_rodou("R10", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    cruas = {k: v for k, v in d.items() if v != "devolveu"}
    item("E56 (R10) prototipo/governanta_github.py::planejar#excecao_crua_com_caminho_do_plano",
         bool(cruas),
         "planejar(pacote) devia devolver (None, recusas) e lancou excecao crua para %s; "
         "main chama planejar sem try em prototipo/governanta_github.py:1330" % cruas)

# ---------------------------------------------------------------- R11 (E57: campo desconhecido em tarefas[])
rc, out, err = rodar(
    "g = carregar('g', 'governanta_github.py')\n"
    "p = {'tarefa': 'r', 'instrucoes': 'x', 'dados': {'escapes': {'E1': 'x'},\n"
    "  'escopo_positivo': {'arquivos': ['provas/so_isto.py'], 'criterio_aceitacao': 'c'},\n"
    "  'plano': {'tarefas': [{'id': 't1', 'descricao': 'd', 'arquivos': ['provas/so_isto.py'],\n"
    "                         'simbolos': [], 'campo_inventado': 1}]}}}\n"
    "plano, rec = g.planejar(p)\n"
    "print(json.dumps({'plano': plano is not None, 'rec': rec}))\n")
if rc != 0:
    nao_rodou("R11", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    item("E57 (R11) prototipo/governanta_github.py::pacote_de_engenharia#campo_desconhecido_em_tarefas",
         d["plano"] is True and d["rec"] == [],
         "dados.plano.tarefas[0].campo_inventado e aceito em silencio (plano=%s, recusas=%s); a regra 29 "
         "pede recusa com o nome do campo e CAMPOS_PLANO_CONHECIDOS so confere o nivel dados.plano"
         % (d["plano"], d["rec"]))

# ---------------------------------------------------------------- R12 (correcoes que resistem: E51 nivel dados, E52, E53)
rc, out, err = rodar(
    "g = carregar('g', 'governanta_github.py')\n"
    "base = lambda **d: {'tarefa': 'r', 'instrucoes': 'x', 'dados': d}\n"
    "esc = {'arquivos': ['provas/so_isto.py'], 'criterio_aceitacao': 'c'}\n"
    "r = {}\n"
    "plano, rec = g.planejar(dict(base(escapes={'E1': 'x'}), extra=1)); r['topo'] = (plano is None, rec[0]['detalhe'] if rec else '')\n"
    "plano, rec = g.planejar(base(escapes={'E1': 'x'}, campo_inventado=1)); r['dados'] = (plano is None, rec[0]['detalhe'] if rec else '')\n"
    "plano, rec = g.planejar(base(escapes={'E1': 'x'}, escopo_positivo=dict(esc, foo=1))); r['escopo'] = (plano is None, rec[0]['detalhe'] if rec else '')\n"
    "p52 = base(escapes={'E1': 'x'}, escopo_positivo=esc, plano={'tarefas': [{'id': 't1', 'descricao': 'd',\n"
    "    'arquivos': ['provas/so_isto.py', 'prototipo/juiz.py'], 'simbolos': []}]})\n"
    "plano, rec = g.planejar(p52); r['plano_largo'] = (plano is None, [x['recusa'] for x in rec])\n"
    "ep = g.escopo_do_pacote(base(escapes={'E1': 'x'}, escopo_positivo=esc))\n"
    "aceitos = []\n"
    "for a in ('prototipo/juiz.py', './prototipo/juiz.py', 'prototipo//juiz.py', 'provas/so_isto.py/../../prototipo/juiz.py'):\n"
    "    try:\n"
    "        g.interpretar_resposta(json.dumps({'arquivos': {a: 'x=1\\n'}, 'resultado': {'construido': []}}), ep, 'pacote'); aceitos.append(a)\n"
    "    except g.ErroGovernanta:\n"
    "        pass\n"
    "r['aceitos_fora_do_escopo'] = aceitos\n"
    "pac = {'tarefa': 'r', 'instrucoes': 'x', 'dados': {'escapes': {'E1': 'prototipo/governanta_github.py::interpretar_resposta'},\n"
    "   'plano': {'tarefas': [{'id': 't1', 'descricao': 'd', 'arquivos': ['provas/x.py'],\n"
    "     'simbolos': ['prototipo/governanta_github.py::interpretar_resposta']}]}}}\n"
    "plano, rec = g.planejar(pac)\n"
    "msgs = g.montar_mensagens(pac, {}, 'desenho', plano=plano)\n"
    "r['codigo_do_simbolo_chega'] = 'def interpretar_resposta' in '\\n'.join(m['content'] for m in msgs)\n"
    "print(json.dumps(r, ensure_ascii=False))\n")
if rc != 0:
    nao_rodou("R12", "import falhou: " + err)
else:
    d = json.loads(out.splitlines()[-1])
    furou = (not d["topo"][0] or "pacote.extra" not in d["topo"][1] or not d["dados"][0]
             or "dados.campo_inventado" not in d["dados"][1] or not d["escopo"][0]
             or "escopo_positivo.foo" not in d["escopo"][1] or not d["plano_largo"][0]
             or bool(d["aceitos_fora_do_escopo"]) or not d["codigo_do_simbolo_chega"])
    item("E51-E53 (R12) prototipo/governanta_github.py::pacote_de_engenharia#correcao_do_dono_resiste",
         furou, "campo desconhecido no topo, em dados e no escopo recusa nomeando=%s; plano largo recusado=%s; "
         "escritas fora do escopo do pacote aceitas=%s (lista vazia e o certo); codigo do simbolo citado chega ao modelo=%s"
         % (d["topo"][0] and d["dados"][0] and d["escopo"][0], d["plano_largo"][0],
            d["aceitos_fora_do_escopo"], d["codigo_do_simbolo_chega"]))

# ---------------------------------------------------------------- R8 (nenhum arquivo novo fora de escopo)
sujos = [l for l in git("status", "--porcelain")[1].splitlines()
         if not l[3:].startswith(("sentinela/", "prototipo/rodadas/", "FUSION-DESENHO-OFICIAL.md"))]
item("R8 git::status#arvore_sem_residuo_fora_das_rodadas", bool(sujos),
     "caminhos modificados ou novos fora de prototipo/rodadas/, FUSION-DESENHO-OFICIAL.md e sentinela/: %s" % (sujos or "nenhum"))

print("\nconfirmados ou nao rodados: %d (%s)" % (len(problemas), ", ".join(problemas) or "-"))
sys.exit(1 if problemas else 0)
