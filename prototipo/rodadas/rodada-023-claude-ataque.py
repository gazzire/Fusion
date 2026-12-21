"""Rodada 023 | Claude | ataque ao HEAD de semente-001 (arvore aa7d055).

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
    item("O3-O4 (R7) testes/::unittest_discover", s.returncode != 0,
         "rc=%d; %s; test_item_fora_do_escopo_reprova_o_fechamento e test_1_aplicativo_reunioes_ponta_a_ponta "
         "estao dentro desta execucao" % (s.returncode, " / ".join(linhas)))

# ---------------------------------------------------------------- R8 (nenhum arquivo novo fora de escopo)
sujos = [l for l in git("status", "--porcelain")[1].splitlines()
         if not l[3:].startswith(("sentinela/", "prototipo/rodadas/", "FUSION-DESENHO-OFICIAL.md"))]
item("R8 git::status#arvore_sem_residuo_fora_das_rodadas", bool(sujos),
     "caminhos modificados ou novos fora de prototipo/rodadas/, FUSION-DESENHO-OFICIAL.md e sentinela/: %s" % (sujos or "nenhum"))

print("\nconfirmados ou nao rodados: %d (%s)" % (len(problemas), ", ".join(problemas) or "-"))
sys.exit(1 if problemas else 0)
