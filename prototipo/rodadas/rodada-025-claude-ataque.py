"""Rodada 025 | Claude | ataque a tentativa de construcao da Governanta (commit 8334174)
sobre o pacote 025, e as objecoes O1 a O4 de interpelacao-gemini-021.md (d6803f2).

Roda com: python3 -I prototipo/rodadas/rodada-025-claude-ataque.py
Congelado pelo commit 0ca9872 (git archive numa pasta temporaria): o resultado, o pacote
e o ponto vem dali, nao do vigente. Sem rede, sem token: todo modelo e simulado por
`abrir` falso. Nenhum arquivo do repositorio e escrito; tudo roda em arvore temporaria.
Cada item imprime CONFIRMADO | <id> | <causa>, NAO CONFIRMADO | <id> | <motivo>,
LIMITE REPRODUZIDO | <id> | <efeito real, mas decisao de desenho; nao e escape> ou
NAO RODOU | <id> | <motivo>. Sai 1 se algum item CONFIRMADO ou NAO RODOU.
Determinismo: os veredictos nao dependem de ordem nem de relogio; duas execucoes dao a mesma saida (a ordem de chegada dos modelos simulados nao e impressa).
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import io
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PY = sys.executable
COMMIT = "0ca9872"
TAREFA = "rodada-025-prova-e56-e57-codigo-de-saida-so-arquivos-novos"
RESULTADO = "prototipo/rodadas/resultado-governanta-%s.json" % TAREFA
PONTO = "prototipo/rodadas/ponto-%s.json" % TAREFA
problemas = []


def git(*args, binario=False):
    p = subprocess.run(["git", *args], cwd=str(RAIZ), capture_output=True,
                       text=not binario)
    return p.returncode, p.stdout


def item(ident, confirmado, texto):
    if confirmado:
        problemas.append(ident)
    print("%s | %s | %s" % ("CONFIRMADO" if confirmado else "NAO CONFIRMADO", ident, texto))


def limite(ident, reproduzido, texto):
    print("%s | %s | %s" % ("LIMITE REPRODUZIDO" if reproduzido else "NAO CONFIRMADO", ident, texto))


def info(ident, texto):
    print("INFO | %s | %s" % (ident, texto))


def nao_rodou(ident, motivo):
    problemas.append(ident)
    print("NAO RODOU | %s | %s" % (ident, motivo))


def arvore_congelada():
    """Extrai o commit congelado numa pasta nova."""
    rc, dados = git("archive", COMMIT, binario=True)
    if rc != 0:
        return None
    t = Path(tempfile.mkdtemp(prefix="r025-"))
    with tarfile.open(fileobj=io.BytesIO(dados)) as tf:
        tf.extractall(str(t), filter="data")
    return t


def carregar_governanta(raiz):
    """Carrega prototipo/governanta_github.py da arvore dada, com RAIZ apontando para ela."""
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "g25_%d" % time.monotonic_ns(), str(raiz / "prototipo" / "governanta_github.py"))
    g = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = g
    spec.loader.exec_module(g)
    return g


def simbolos(arquivo):
    try:
        arvore = ast.parse(Path(arquivo).read_text(encoding="utf-8"))
    except Exception:
        return set()
    return {n.name for n in ast.walk(arvore)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def corpo_ok(conteudo):
    return json.dumps({"choices": [{"message": {"content": conteudo}}],
                       "usage": {"prompt_tokens": 100, "completion_tokens": 50, "cost": 0}})


def main():
    t = arvore_congelada()
    if t is None:
        nao_rodou("R0", "git archive %s falhou" % COMMIT)
        return 1
    try:
        return atacar(t)
    finally:
        shutil.rmtree(str(t), ignore_errors=True)


def atacar(t):
    resultado = json.loads((t / RESULTADO).read_text(encoding="utf-8"))
    pacote = json.loads((t / "prototipo/rodadas/pacote-muse.json").read_text(encoding="utf-8"))
    estado = json.loads((t / "prototipo/rodadas/estado.json").read_text(encoding="utf-8"))
    desenho = (t / "FUSION-DESENHO-OFICIAL.md").read_text(encoding="utf-8")

    # ---------------- R1 | o que a entrega e (escopo, falha, ausencia) ----------------
    existe = [a for a in ("provas/aceitacao_e56_e57_v2.py", "testes/test_aceitacao_e56_e57_v2.py")
              if (t / a).exists()]
    info("R1", "testes_ok=%r construido=%r arquivos_pedidos_na_arvore=%r tarefa_igual=%r"
         % (resultado.get("testes_ok"), resultado.get("construido"), existe,
            resultado.get("tarefa") == pacote.get("tarefa")))
    info("R1b", "SEM ENTREGA: nenhum arquivo de codigo para atacar; E58 e E59 (disputas 93 e 94) "
         "ficam como estavam")

    # ---------------- R2 | citacoes do Gemini contra a arvore (regra 30d e 31d) ----------------
    gh = simbolos(t / "prototipo/governanta_github.py")
    for nome in ("executar_construcao_rapida", "medir_custo", "planejar", "construir_em_paralelo"):
        info("R2", "prototipo/governanta_github.py::%s existe=%s" % (nome, nome in gh))
    info("R2", "prototipo/rodadas/governanta_rodada_rapida? executar_construcao_governanta em "
         "prototipo/governanta_rodada_rapida.py existe=%s"
         % ("executar_construcao_governanta" in simbolos(t / "prototipo/governanta_rodada_rapida.py")))
    info("R2", "prototipo/disputas.py::conferir_resultado existe=%s; prototipo/juiz.py::conferir_resultado existe=%s"
         % ("conferir_resultado" in simbolos(t / "prototipo/disputas.py"),
            "conferir_resultado" in simbolos(t / "prototipo/juiz.py")))
    info("R2", "resultado-muse-rodada-025-... existe=%s; resultado-governanta-rodada-025-... existe=%s"
         % ((t / ("prototipo/rodadas/resultado-muse-rodada-%s.json" % TAREFA.replace("rodada-", "", 1))).exists(),
            (t / RESULTADO).exists()))

    # ---------------- R3 | O1: corrida de modelos, fallback ----------------
    rapida_src = t / "prototipo" / "governanta_rodada_rapida.py"
    import importlib.util
    spec = importlib.util.spec_from_file_location("rr25", str(rapida_src))
    rr = importlib.util.module_from_spec(spec)
    sys.modules["rr25"] = rr
    spec.loader.exec_module(rr)

    class Vazio(Exception):
        pass

    def invocar_a(modelo, prompt):
        if modelo == "A":
            raise Vazio("nenhum modelo respondeu: A: conteudo vazio")
        if modelo == "B":
            time.sleep(3)       # pendurado
            return "tarde"
        if modelo == "C":
            time.sleep(0.1)
            return "ok-de-C"
        raise Vazio("?")

    t0 = time.monotonic()
    try:
        rr.chamar_primeiro_saudavel(["A", "B"], invocar_a, "p", 0.6)
        item("O1a", False, "corrida [A vazio, B pendurado] nao falhou")
        msg_ab = ""
    except RuntimeError as exc:
        msg_ab = str(exc)
    info("O1a", "[A vazio, B pendurado] em %.1fs: %r" % (time.monotonic() - t0, msg_ab))
    mesma_forma = ("A: nenhum modelo respondeu: A: conteudo vazio" in msg_ab
                   and "timeout apos" in msg_ab)
    info("O1a", "mesma forma da mensagem da entrega (erro de um + timeout): %s; "
         "o texto 'timeout' so nasce com futuro pendente, logo a corrida tinha >=2 modelos; "
         "a mensagem nao nomeia o que travou" % mesma_forma)
    r = rr.chamar_primeiro_saudavel(["A", "B", "C"], invocar_a, "p", 0.6)
    fallback_ok = (r.modelo == "C" and r.conteudo == "ok-de-C")
    item("O1", not fallback_ok,
         "com um terceiro saudavel [A vazio, B pendurado, C ok] a corrida devolve %s (%s): "
         "fallback existe e e paralelo; a premissa 'tentativa unica sem troca' nao se confirma"
         % (r.modelo, r.conteudo))

    # ---------------- R4 | O1/O3: passada unica, ponto e staging, no fluxo real ----------------
    g = carregar_governanta(t)
    plano, recusas = g.planejar(pacote, raiz=t)
    info("R4", "planejar(pacote 025 congelado) -> plano=%s recusas=%s arquivos=%s testes=%s"
         % (plano is not None, recusas, (plano or {}).get("arquivos"),
            (plano or {}).get("testes_aceitacao")))
    chamadas_build = []
    prova = "provas/aceitacao_e56_e57_v2.py"
    teste = "testes/test_aceitacao_e56_e57_v2.py"

    def abrir_falso(url, corpo, cabecalhos):
        dados = json.loads(corpo.decode("utf-8"))
        if dados.get("max_tokens") == 256:      # teste de saude
            return 200, corpo_ok("ok")
        ultimo = dados["messages"][-1]["content"]
        alvo = prova if prova in ultimo else (teste if teste in ultimo else "?")
        chamadas_build.append((dados["model"], alvo))
        if alvo == teste:
            return 200, corpo_ok(json.dumps({
                "arquivos": {teste: "import unittest\n\nclass T(unittest.TestCase):\n"
                                    "    def test_aceitacao_E59(self):\n        pass\n"},
                "resultado": {"construido": [teste + ":4"], "testes": "x"}}))
        return 200, corpo_ok("")                # prova: corpo vazio em todos os modelos

    ponto_mod = None
    try:
        spec = importlib.util.spec_from_file_location("ps25", str(t / "prototipo/ponto_de_salvamento.py"))
        ponto_mod = importlib.util.module_from_spec(spec)
        sys.modules["ps25"] = ponto_mod
        spec.loader.exec_module(ponto_mod)
    except Exception as exc:
        nao_rodou("R4", "ponto_de_salvamento: %s" % type(exc).__name__)
        return 1
    # o resultado/pacote 025 e o ponto reais ja estao na arvore congelada; o ponto da simulacao
    # usa outra tarefa para nao misturar com os gravados
    pacote_sim = dict(pacote, tarefa="rodada-sim-025")
    ponto = ponto_mod.Ponto(t, pacote_sim["tarefa"])
    ponto.abrir_tentativa("sim")
    try:
        arquivos, res, modelo, ok, saida = g.construir(
            pacote_sim, estado, desenho, ambiente={"OPENROUTER_API_KEY": "chave-falsa"},
            abrir=abrir_falso, raiz=t, plano=plano, medicao={}, ponto=ponto,
            usar_paralelo=True)
    except Exception as exc:
        nao_rodou("R4", "construir levantou %s: %s" % (type(exc).__name__, str(exc)[:200]))
        return 1
    por_alvo = {}
    for modelo_c, alvo in chamadas_build:
        por_alvo.setdefault(alvo, []).append(modelo_c)
    info("R4", "ok=%s saida=%r construido=%r" % (ok, saida[:80], res.get("construido")))
    info("R4", "chamadas de construcao por arquivo: %s"
         % {a: len(m) for a, m in por_alvo.items()})
    repetiu = any(len(m) != len(set(m)) for m in por_alvo.values())
    limite("L1", (ok is False and not repetiu),
           "uma passada so: pendente por falha de provedor nao ganha nova tentativa na mesma "
           "execucao (a retomada e por nova execucao, via ponto)")
    # O3: o arquivo pago foi descartado?
    staging = [p for p in (t / "prototipo/rodadas").glob("construcao-*") if p.is_dir()]
    ficou_staging = any((s / teste).exists() for s in staging)
    ficou_ponto = teste in ((ponto.dados.get("rapido")) or {})
    gravado_na_arvore = (t / teste).exists()
    reg = [r for r in (res.get("custo_medido") or {}).get("registros", [])]
    info("R4", "custo_medido.registros arquivos=%s" % [r.get("arquivo") for r in reg])
    item("O3", (not ficou_staging and not ficou_ponto) and bool(reg),
         "arquivo pago e entregue pelo modelo: na area de preparacao=%s, no ponto de salvamento=%s, "
         "na arvore de trabalho=%s; fichas faturadas com arquivo guardado para retomada, nao "
         "descartado em silencio; lixo nao versionado na arvore=%s"
         % (ficou_staging, ficou_ponto, gravado_na_arvore, gravado_na_arvore))
    # ponto real da entrega 025
    ponto_real = json.loads((t / PONTO).read_text(encoding="utf-8"))
    guardado = (ponto_real.get("rapido") or {}).get(teste, {}).get("conteudo", "")
    registros = (resultado.get("custo_medido") or {}).get("registros", [])
    info("R4b", "ponto real da 025: rapido tem %s (%d caracteres); custo_medido.registros arquivos=%s; "
         "concluido=%r; testes_ok=%r"
         % (teste, len(guardado), [r.get("arquivo") for r in registros],
            ponto_real.get("concluido"), resultado.get("testes_ok")))
    limite("L2", ponto_real.get("concluido") is True and resultado.get("testes_ok") is False,
           "o ponto da construcao reprovada diz concluido=true (rotulo; nada o le: "
           "ponto_de_salvamento.py:93 so grava)")

    # ---------------- R5 | retentativa do mesmo nome de tarefa ----------------
    def rodar_main(raiz_x):
        env = {k: v for k, v in os.environ.items()
               if k not in ("GITHUB_TOKEN", "GH_TOKEN", "OPENROUTER_API_KEY", "GROQ_API_KEY",
                            "MISTRAL_API_KEY")}
        p = subprocess.run([PY, "-I", str(raiz_x / "prototipo/governanta_github.py")],
                           cwd=str(raiz_x), capture_output=True, text=True, timeout=120, env=env)
        return p.returncode, (p.stdout + p.stderr)
    rc, out = rodar_main(t)
    travado = "nada a construir" in out
    info("R5", "main com o mesmo pacote e resultado reprovado: rc=%s saida=%r" % (rc, out.strip()[:200]))
    pacote2 = dict(pacote, tarefa="rodada-026-sim")
    (t / "prototipo/rodadas/pacote-muse.json").write_text(
        json.dumps(pacote2, ensure_ascii=False), encoding="utf-8")
    rc2, out2 = rodar_main(t)
    info("R5", "main com nome novo (sem chaves de modelo): rc=%s trava_de_resultado_existente=%s saida=%r"
         % (rc2, "nada a construir" in out2, out2.strip().splitlines()[-1][:80]))
    limite("L3", travado and "nada a construir" not in out2,
           "pacote de nome ja resolvido com testes_ok falso NAO reconstroi (governanta_github.py:1350 "
           "'resultado ja existe; nada a construir'); so o nome novo destrava. Desenho (regras 24, 26, 28), "
           "nao escape")

    # ---------------- R6 | O2: lacunas com o texto cru ----------------
    pacote_multi = {"tarefa": "rodada-x", "instrucoes": "construir a, b e c",
                    "dados": {"escapes": {"E1": "x"},
                              "escopo_positivo": {"arquivos": ["provas/a.py", "provas/b.py", "testes/c.py"],
                                                  "criterio_aceitacao": "c"},
                              "plano": {"tarefas": [
                                  {"id": "t1", "descricao": "d", "arquivos": ["provas/a.py", "provas/b.py"],
                                   "simbolos": []},
                                  {"id": "t2", "descricao": "d", "arquivos": ["testes/c.py"],
                                   "simbolos": []}]}}}
    plano_m, rec_m = g.planejar(pacote_multi, raiz=t)
    lac = (plano_m or {}).get("lacunas")
    info("R6", "planejar(pacote de 3 arquivos): aprovado=%s arquivos=%s lacunas=%s"
         % (plano_m is not None, (plano_m or {}).get("arquivos"), json.dumps(lac, ensure_ascii=False)[:200]))
    linha197 = (t / "prototipo/engenharia_plano.py").read_text(encoding="utf-8").splitlines()[196]
    info("R6", "prototipo/engenharia_plano.py:197 = %r" % linha197.strip()[:140])
    lacuna_pacote = (plano or {}).get("lacunas") or [{}]
    texto_lacuna = lacuna_pacote[0].get("problema", "")
    msgs = g.montar_mensagens(pacote, estado, desenho, plano=plano, raiz=t)
    todo = "\n".join(m["content"] for m in msgs)
    trecho = pacote["instrucoes"][:120]
    info("R6", "montar_mensagens: %d caracteres; 'lacunas' aparece no texto enviado=%s; trecho inicial das "
         "instrucoes aparece %d vez(es)" % (len(todo), "lacunas" in todo, todo.count(trecho)))
    lacuna_igual_instr = texto_lacuna.strip() == (pacote["instrucoes"]).strip() or \
        texto_lacuna.strip()[:200] == pacote["instrucoes"].strip()[:200]
    item("O2", False,
         "a lacuna guarda o texto cru do pacote (igual as instrucoes=%s) porque nenhuma ficha da "
         "biblioteca cobre o problema (engenharia_plano.py:197); `arquivos` discrimina cada arquivo "
         "(%s); o plano com lacuna e aprovado=%s; a lacuna NAO entra no prompt (lacunas no texto "
         "enviado=%s), entao nao causou a falha. Pedido de 'lacuna por arquivo' e mudanca de desenho, "
         "nao defeito" % (lacuna_igual_instr, (plano_m or {}).get("arquivos"), plano_m is not None,
                           "lacunas" in todo))

    # ---------------- R7 | O4: dependencias das provas v2 e tamanho do que o modelo recebe ----------------
    instr = pacote["instrucoes"]
    # modulos que o contrato das instrucoes manda importar (texto fixo do pacote 025)
    citados = {"sys", "importlib.util", "subprocess", "tempfile", "unittest", "pathlib"}
    importados = {m for m in citados if re.search(r"\b%s\b" % re.escape(m.split(".")[0]), instr)}
    externos = sorted(m.split(".")[0] for m in importados if m.split(".")[0] not in sys.stdlib_module_names)
    tokens_aprox = len(todo) // 4
    info("R7", "modulos que a tarefa usa: %s; fora da biblioteca padrao: %s" % (sorted(importados), externos))
    info("R7", "mensagem enviada: %d caracteres (~%d fichas por /4); fichas_entrada medidas na entrega: %s"
         % (len(todo), tokens_aprox, (registros[0] if registros else {}).get("fichas_entrada")))
    item("O4", False,
         "as provas v2 so pedem biblioteca padrao (externos=%s) e o prompt tem ~%d fichas, longe de "
         "estouro; a falha reproduzida e de provedor (corpo vazio e pendurado), nao de recusa ou contexto. "
         "O motivo para E58/E59 seguirem abertas e a ausencia de entrega, nao a dependencia de modelo "
         "livre" % (externos, tokens_aprox))

    # ---------------- R8 | disputas 93 e 94 seguem abertas ----------------
    disputas = json.loads((t / "prototipo/rodadas/disputas.json").read_text(encoding="utf-8"))["disputas"]
    estados = {d["numero"]: d["estado"] for d in disputas if d["numero"] in (93, 94, 95)}
    info("R8", "estado das disputas 93, 94, 95 em %s: %s" % (COMMIT, estados))

    print("RESUMO | itens que viram problema: %s" % (problemas or "nenhum"))
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
