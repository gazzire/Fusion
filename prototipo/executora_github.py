"""Executora dentro do GitHub: constrói o pacote da rodada sem sair
do repositório, escrevendo somente pela porta do Porteiro.

Substitui a construção que antes nascia fora do GitHub. A executora
roda como trabalho do fluxo do repositório, com a credencial efêmera
do próprio repositório: nenhuma escrita dela passa por conector
externo, nenhuma gera cartão de aprovação humana.

Fluxo:
1. Lê o pacote da rodada, o estado e o desenho oficial.
2. Pede a construção a um modelo gratuito (cadeia de reserva:
   OpenRouter, Groq, Mistral), com saída estrita em JSON.
3. Valida os caminhos: dentro do repositório, fora dos fluxos e
   fora do próprio Porteiro. A porta não se reescreve.
4. Aplica os arquivos, roda a suíte de testes; falha gera uma
   rodada de reparo com a saída da falha; segunda falha vira
   resultado declarado de falha, nunca construção quebrada empurrada
   como pronta.
5. Grava o resultado, registra a escrita no Porteiro e grava tudo
   com a identidade do robô do repositório.
6. Dispara o julgamento pelo evento de disparo manual do fluxo do
   ciclo, porque gravação feita com a credencial do repositório não
   dispara fluxo de pedido de fusão sozinha.

Somente biblioteca padrão. Chaves vêm do ambiente (segredos do
repositório), nunca do código.
"""

from __future__ import annotations

import json
import os
import ast
import importlib.util
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "kernel"))

import porteiro  # noqa: E402

MODELOS = (
    ("openrouter-gemma-26b", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1/chat/completions",
     "google/gemma-4-26b-a4b-it:free"),
    ("openrouter-gemma", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1/chat/completions",
     "google/gemma-4-31b-it:free"),
    ("openrouter-lightning", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1/chat/completions",
     "nvidia/nemotron-3.5-lightning:free"),
    ("openrouter-intellect", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1/chat/completions",
     "prime-intellect/intellect-4:free"),
    ("openrouter-flint", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1/chat/completions",
     "recursive/flint-v1.1:free"),
    ("openrouter-glm", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1/chat/completions",
     "z-ai/glm-5.3:free"),
    ("openrouter-nemotron", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1/chat/completions",
     "nvidia/nemotron-3-ultra-550b-a55b:free"),
    ("groq", "GROQ_API_KEY",
     "https://api.groq.com/openai/v1/chat/completions",
     "llama-3.3-70b-versatile"),
    ("mistral", "MISTRAL_API_KEY",
     "https://api.mistral.ai/v1/chat/completions",
     "mistral-small-latest"),
    ("openrouter-glm-pago", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1/chat/completions",
     "z-ai/glm-5.3"),
    ("openrouter-nemotron-pago", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1/chat/completions",
     "nvidia/nemotron-3-ultra-550b-a55b"),
    ("openrouter-livre", "OPENROUTER_API_KEY",
     "https://openrouter.ai/api/v1/chat/completions",
     "openrouter/free"),
)

CAMINHOS_PROIBIDOS = (".github/workflows/", "kernel/porteiro.py")
REGISTRO = "prototipo/rodadas/registro-escritas.jsonl"
REPOSITORIO = os.environ.get("GITHUB_REPOSITORY", "gazzire/fusion")


def _carregar(nome, arquivo):
    spec = importlib.util.spec_from_file_location(
        nome, Path(__file__).resolve().parent / arquivo)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


class ErroExecutora(Exception):
    pass


def _abrir_padrao(url, dados, cabecalhos):
    pedido = urllib.request.Request(url, data=dados, headers=cabecalhos,
                                    method="POST")
    try:
        with urllib.request.urlopen(pedido, timeout=600) as resposta:
            return resposta.status, resposta.read().decode("utf-8")
    except urllib.error.HTTPError as erro:
        return erro.code, erro.read().decode("utf-8", "replace")


def chamar_modelo(mensagens, ambiente=None, abrir=None, modelos=None):
    """Chama o primeiro modelo gratuito que responder. Devolve
    (nome_do_modelo, texto). Sem chave ou sem resposta: ErroExecutora
    nomeando cada tentativa."""
    ambiente = os.environ if ambiente is None else ambiente
    abrir = _abrir_padrao if abrir is None else abrir
    tentativas = []
    for nome, variavel, url, modelo in (MODELOS if modelos is None else modelos):
        chave = ambiente.get(variavel, "")
        if not chave:
            tentativas.append("%s: sem chave" % nome)
            continue
        pedido = {
            "model": modelo,
            "messages": mensagens,
            "temperature": 0.2,
            "max_tokens": 32768,
        }
        if not nome.startswith("openrouter"):
            pedido["response_format"] = {"type": "json_object"}
        corpo = json.dumps(pedido).encode("utf-8")
        cabecalhos = {"Authorization": "Bearer " + chave,
                      "Content-Type": "application/json"}
        try:
            estado, texto = abrir(url, corpo, cabecalhos)
        except urllib.error.HTTPError as erro:
            try:
                corpo_erro = erro.read().decode("utf-8", "replace")[:300]
            except Exception:
                corpo_erro = ""
            tentativas.append("%s: %s corpo=%s" % (nome, erro, corpo_erro))
            continue
        except OSError as erro:
            tentativas.append("%s: %s" % (nome, erro))
            continue
        if estado != 200:
            tentativas.append(
                "%s: resposta %s corpo=%s" % (nome, estado, texto[:300]))
            continue
        try:
            dados = json.loads(texto)
            conteudo = dados["choices"][0]["message"].get("content")
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            tentativas.append("%s: resposta ilegível" % nome)
            continue
        if not isinstance(conteudo, str) or not conteudo.strip():
            tentativas.append("%s: conteúdo vazio" % nome)
            continue
        return nome, conteudo
    raise ErroExecutora("nenhum modelo respondeu: "
                        + "; ".join(tentativas))


def validar_caminhos(arquivos):
    for caminho in arquivos:
        if caminho.startswith("/") or ".." in Path(caminho).parts:
            raise ErroExecutora("caminho fora do repositório: %s"
                                % caminho)
        for proibido in CAMINHOS_PROIBIDOS:
            if caminho == proibido or caminho.startswith(proibido):
                raise ErroExecutora(
                    "caminho proibido para a executora: %s" % caminho)


def interpretar_resposta(texto, escopo=None):
    if not isinstance(texto, str) or not texto.strip():
        raise ErroExecutora("resposta do modelo vazia")
    try:
        dados = json.loads(texto)
    except (ValueError, TypeError):
        raise ErroExecutora("resposta do modelo não é JSON válido")
    arquivos = dados.get("arquivos")
    resultado = dados.get("resultado")
    if not isinstance(arquivos, dict) or not arquivos:
        raise ErroExecutora("resposta sem arquivos de construção")
    if not isinstance(resultado, dict):
        raise ErroExecutora("resposta sem resultado da rodada")
    for caminho, conteudo in arquivos.items():
        if not isinstance(conteudo, str):
            raise ErroExecutora("conteúdo não textual em %s" % caminho)
    validar_caminhos(list(arquivos))
    if escopo is not None:
        fora = _carregar("_escopo_plano", "escopo_positivo_plano.py") \
            .conferir_escrita(list(arquivos), escopo)
        if fora:
            raise ErroExecutora("escrita fora do escopo do plano: %s"
                                % ", ".join(sorted(fora)))
    return arquivos, resultado


def aplicar_arquivos(arquivos, raiz=RAIZ):
    for caminho, conteudo in arquivos.items():
        destino = raiz / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(conteudo, encoding="utf-8")


def rodar_testes(raiz=RAIZ, executar=None):
    executar = subprocess.run if executar is None else executar
    processo = executar(
        [sys.executable, "-m", "unittest", "discover", "-s", "testes"],
        cwd=str(raiz), capture_output=True, text=True, timeout=900)
    saida = (processo.stdout or "") + (processo.stderr or "")
    if processo.returncode == 0:
        return True, saida[-4000:]
    linhas_falha = [l for l in saida.splitlines()
                    if l.startswith(("FAIL:", "ERROR:"))]
    resumo = "\n".join(linhas_falha[:40])
    return False, (resumo + "\n" + saida[-3000:])[-6000:]


def montar_mensagens(pacote, estado, desenho, falha_anterior=None,
                     arquivos_anteriores=None, plano=None):
    instrucao = (
        "Você é a executora do FUSION. Construa exatamente o que o "
        "pacote pede, sem sair do escopo. Responda somente JSON no "
        "formato {\"arquivos\": {\"caminho\": \"conteúdo completo\"}, "
        "\"resultado\": {\"construido\": [\"item com evidência "
        "arquivo::simbolo#impressão ou arquivo:linha\"], "
        "\"testes\": \"resumo\"}}. Caminhos relativos ao repositório. "
        "Nunca altere fluxos nem kernel/porteiro.py. Você não tem "
        "ferramentas, não pode explorar o repositório e não haverá "
        "turno seguinte: esta é a sua única resposta, e ela precisa "
        "trazer todos os arquivos completos agora, nunca um anúncio "
        "de início nem arquivos vazios.")
    contexto = ("PACOTE:\n%s\n\nESTADO:\n%s\n\nDESENHO (trecho):\n%s"
                % (json.dumps(pacote, ensure_ascii=False)[:8000],
                   json.dumps(estado, ensure_ascii=False)[:2000],
                   desenho[:8000]))
    if plano:
        contexto += ("\n\nPLANO APROVADO (escreva somente estes arquivos "
                     "e inclua os testes de aceitação nomeados):\n"
                     + json.dumps({"arquivos": plano["arquivos"],
                                   "testes_aceitacao":
                                   plano["testes_aceitacao"],
                                   "invariantes": plano["invariantes"],
                                   "ordem": plano["ordem"]},
                                  ensure_ascii=False)[:4000])
    mensagens = [{"role": "system", "content": instrucao},
                 {"role": "user", "content": contexto}]
    if falha_anterior:
        conteudo = ("A construção anterior falhou nos testes. "
                    "Saída da falha:\n" + falha_anterior)
        if arquivos_anteriores:
            trechos = []
            for caminho, texto in arquivos_anteriores.items():
                trechos.append("ARQUIVO ATUAL %s:\n%s"
                               % (caminho, texto[:6000]))
            conteudo += ("\n\nConteúdo atual dos arquivos que você "
                         "gravou:\n" + "\n\n".join(trechos))
        conteudo += ("\nCorrija somente o que as falhas apontam e "
                     "responda o JSON completo de novo, com todos "
                     "os arquivos inteiros.")
        mensagens.append({"role": "user", "content": conteudo})
    return mensagens


def saude_modelos(ambiente=None, abrir=None):
    """Testa cada modelo da cadeia. Devolve a tupla dos saudáveis."""
    ambiente = os.environ if ambiente is None else ambiente
    abrir = _abrir_padrao if abrir is None else abrir
    relatorios = []
    saudaveis = []
    for nome, variavel, url, modelo in MODELOS:
        chave = ambiente.get(variavel, "")
        if not chave:
            relatorios.append("%s: sem chave" % nome)
            continue
        if nome.startswith("openrouter"):
            mensagens = [{"role": "user", "content": "ok"}]
            pedido = {
                "model": modelo,
                "messages": mensagens,
                "temperature": 0,
                "max_tokens": 256,
            }
        else:
            mensagens = [
                {"role": "user",
                 "content": "Responda somente com o JSON {\"ok\": true}."},
            ]
            pedido = {
                "model": modelo,
                "messages": mensagens,
                "temperature": 0,
                "max_tokens": 256,
                "response_format": {"type": "json_object"},
            }
        corpo = json.dumps(pedido).encode("utf-8")
        cabecalhos = {
            "Authorization": "Bearer %s" % chave,
            "Content-Type": "application/json",
        }
        try:
            estado, texto = abrir(url, corpo, cabecalhos)
        except urllib.error.HTTPError as erro:
            try:
                corpo_erro = erro.read().decode("utf-8", "replace")[:300]
            except Exception:
                corpo_erro = ""
            relatorios.append(
                "%s: %s corpo=%s" % (nome, erro, corpo_erro))
            continue
        except OSError as erro:
            relatorios.append("%s: %s" % (nome, erro))
            continue
        if estado != 200:
            relatorios.append(
                "%s: resposta %s corpo=%s" % (nome, estado, texto[:300]))
            continue
        try:
            dados = json.loads(texto)
            conteudo = dados["choices"][0]["message"].get("content")
        except (ValueError, KeyError, IndexError, TypeError,
                AttributeError):
            relatorios.append("%s: resposta ilegível" % nome)
            continue
        if not isinstance(conteudo, str) or not conteudo.strip():
            relatorios.append("%s: conteúdo vazio" % nome)
            continue
        relatorios.append("%s: saudável" % nome)
        saudaveis.append((nome, variavel, url, modelo))
    print("SAUDE_MODELOS " + " | ".join(relatorios))
    return tuple(saudaveis)


def rodar_aceitacao(plano, raiz=RAIZ, executar=None):
    """Roda os testes de aceitação do plano. Teste ausente conta falha."""
    executar = subprocess.run if executar is None else executar
    arquivos = sorted({t["arquivo"] for t in plano["testes_aceitacao"]})
    for teste in plano["testes_aceitacao"]:
        alvo = raiz / teste["arquivo"]
        texto = alvo.read_text(encoding="utf-8") if alvo.is_file() else ""
        if not re.search(r"def %s\(" % re.escape(teste["id"]), texto):
            return False, ("teste de aceitação do plano ausente: %s em %s"
                           % (teste["id"], teste["arquivo"]))
    processo = executar(
        [sys.executable, "-m", "unittest", *arquivos],
        cwd=str(raiz), capture_output=True, text=True, timeout=900)
    saida = (processo.stdout or "") + (processo.stderr or "")
    return processo.returncode == 0, saida[-3000:]


def _conferir_construcao(plano, raiz, executar):
    if plano:
        ok, saida = rodar_aceitacao(plano, raiz=raiz, executar=executar)
        if not ok:
            return False, "TESTES DE ACEITACAO DO PLANO FALHARAM:\n" + saida
    return rodar_testes(raiz=raiz, executar=executar)


def construir(pacote, estado, desenho, ambiente=None, abrir=None,
              raiz=RAIZ, executar=None, plano=None):
    """Constrói, testa, repara uma vez se preciso. Devolve
    (arquivos_aplicados, resultado, modelo, testes_ok, saida)."""
    escopo = None
    if plano:
        escopo = _carregar("_plano", "engenharia_plano.py").escopo_do_plano(plano)
    saudaveis = saude_modelos(ambiente=ambiente, abrir=abrir)
    if not saudaveis:
        raise ErroExecutora("nenhum modelo saudável no teste de saúde")
    tentativas_interpretacao = []
    melhor_falha = None
    originais = {}

    def _guardar_originais(arquivos):
        for caminho in arquivos:
            if caminho not in originais:
                alvo = raiz / caminho
                originais[caminho] = (alvo.read_bytes()
                                      if alvo.exists() else None)

    def _restaurar_originais():
        for caminho, conteudo in originais.items():
            alvo = raiz / caminho
            if conteudo is None:
                if alvo.exists():
                    alvo.unlink()
            else:
                alvo.parent.mkdir(parents=True, exist_ok=True)
                alvo.write_bytes(conteudo)
    for entrada in saudaveis:
        falha = None
        arquivos_anteriores = None
        for tentativa in (1, 2, 3):
            mensagens = montar_mensagens(pacote, estado, desenho, falha,
                                         arquivos_anteriores, plano=plano)
            try:
                modelo, texto = chamar_modelo(mensagens, ambiente=ambiente,
                                              abrir=abrir, modelos=(entrada,))
            except ErroExecutora as exc:
                tentativas_interpretacao.append(f"{entrada[0]}: {exc}")
                break
            try:
                arquivos, resultado = interpretar_resposta(texto, escopo)
            except ErroExecutora as exc:
                reparo = mensagens + [
                    {"role": "assistant", "content": texto},
                    {"role": "user", "content":
                     "Sua resposta não trouxe a construção: " + str(exc)
                     + ". Não explore, não anuncie início e não devolva "
                       "arquivos vazios. Devolva agora somente o JSON "
                       "completo, com todos os arquivos da correção "
                       "inteiros no campo arquivos e o resultado no "
                       "campo resultado."}]
                try:
                    modelo, texto = chamar_modelo(
                        reparo, ambiente=ambiente, abrir=abrir,
                        modelos=(entrada,))
                    arquivos, resultado = interpretar_resposta(texto, escopo)
                except ErroExecutora as exc2:
                    trecho = " ".join(texto.split())[:200]
                    tentativas_interpretacao.append(
                        f"{modelo}: {exc2} inicio_da_resposta={trecho!r}")
                    break
            _guardar_originais(arquivos)
            aplicar_arquivos(arquivos, raiz=raiz)
            ok, saida = _conferir_construcao(plano, raiz, executar)
            if ok:
                return arquivos, resultado, modelo, True, saida
            falha = saida
            arquivos_anteriores = arquivos
            melhor_falha = (arquivos, resultado, modelo, False, saida)
            if tentativa == 3:
                tentativas_interpretacao.append(
                    f"{modelo}: testes reprovados após três tentativas")
                break
    if melhor_falha is not None:
        # Impedimento do empurrao com testes reprovados: a construcao que
        # reprova nos testes nao entra no ramo. Os arquivos voltam ao
        # estado anterior e so o resultado declara a falha.
        _restaurar_originais()
        _arquivos, resultado, modelo, _ok, saida = melhor_falha
        resultado = dict(resultado)
        resultado["construcao_nao_gravada"] = (
            "testes reprovados apos todas as tentativas; nenhum arquivo "
            "de codigo foi gravado")
        return {}, resultado, modelo, False, saida
    raise ErroExecutora("nenhum modelo entregou construção interpretável: "
                        + " | ".join(tentativas_interpretacao))


NOMES_RECUSA = {"SimboloInexistente": "simbolo_inexistente",
                "PacoteSemTarefa": "pacote_sem_tarefa",
                "PacoteSemFugas": "pacote_sem_fugas_declaradas",
                "FichaInvalida": "ficha_invalida",
                "TarefaInvalida": "tarefa_invalida",
                "PacoteInvalido": "pacote_invalido"}


def pacote_de_engenharia(pacote):
    """Traduz o pacote da rodada para o pacote da Engenharia. Fugas são os
    escapes; arquivos e símbolos vêm das evidências citadas, ou do
    campo dados.plano quando o pacote o declara."""
    dados = pacote.get("dados") if isinstance(pacote.get("dados"), dict) else {}
    declarado = dados.get("plano") if isinstance(dados.get("plano"), dict) else {}
    escapes = dados.get("escapes") if isinstance(dados.get("escapes"), dict) else {}
    tarefa = str(pacote.get("tarefa", ""))
    texto = json.dumps(escapes, ensure_ascii=False)
    arquivos = sorted({a for a in re.findall(r"[\w./-]+/[\w.-]+\.py", texto)
                       if not a.startswith("/")})
    simbolos = sorted({"%s::%s" % par for par in re.findall(
        r"([\w./-]+\.py)::(\w+)", texto)})
    slug = re.sub(r"\W+", "_", tarefa).strip("_") or "rodada"
    instrucoes = pacote.get("instrucoes")
    problema = (instrucoes if isinstance(instrucoes, str) and instrucoes.strip()
                else tarefa)
    tarefas = declarado.get("tarefas")
    if tarefas is None:
        tarefas = ([{"id": "t1", "descricao": problema[:300] or tarefa,
                     "arquivos": arquivos, "simbolos": simbolos}]
                   if arquivos else [])
    saida = {"id": slug, "tipo": "correcao" if escapes else "construcao",
             "problema": problema, "tarefas": tarefas,
             "fugas": [{"id": k, "descricao": str(v)[:300]}
                       for k, v in escapes.items()],
             "invariantes": declarado.get("invariantes") or [
                 "o resultado declara só o que existe, com evidência",
                 "nunca altera fluxos nem kernel/porteiro.py"],
             "limites": declarado.get("limites") or [],
             "arquivo_testes": declarado.get("arquivo_testes")
             or "testes/test_aceitacao_%s.py" % slug}
    return saida


def simbolos_reais(raiz=RAIZ):
    reais = []
    for pasta in ("prototipo", "kernel"):
        for arquivo in sorted((raiz / pasta).glob("*.py")):
            try:
                arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
            except (SyntaxError, ValueError, OSError):
                continue
            for no in arvore.body:
                if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef,
                                   ast.ClassDef)):
                    reais.append("%s/%s::%s" % (pasta, arquivo.name, no.name))
    return reais


def fichas_da_biblioteca(problema, raiz=RAIZ):
    """Fichas devolvidas pela ponte. Índice ausente ou fora do formato
    não inventa ficha: devolve lista vazia e o plano marca a lacuna."""
    try:
        ponte = _carregar("_ponte", "biblioteca_ponte.py")
        indice = ponte.carregar_indice(raiz / "prototipo/dados/fichas.json")
        return [c["ficha"] for c in
                ponte.buscar_por_problema(indice, problema, 3)]
    except Exception:  # índice inutilizável: vira lacuna, nunca ficha inventada
        return []


def planejar(pacote, raiz=RAIZ):
    """Monta e confere o plano. Devolve (plano, recusas); plano é None
    quando a montagem recusa. Plano com recusas não constrói."""
    eng = _carregar("_plano", "engenharia_plano.py")
    pacote_eng = pacote_de_engenharia(pacote)
    fichas = fichas_da_biblioteca(pacote_eng["problema"], raiz=raiz)
    reais = simbolos_reais(raiz=raiz)
    try:
        plano = eng.montar_plano(pacote_eng, fichas, reais)
    except eng.PlanoErro as exc:
        nome = NOMES_RECUSA.get(type(exc).__name__, type(exc).__name__.lower())
        return None, [{"recusa": nome, "detalhe": str(exc)}]
    recusas = eng.conferir_plano(plano, fichas, reais)
    return (plano if not recusas else None), recusas


def resumo_do_plano(plano, recusas):
    if plano is None:
        return {"aprovado": False, "recusas": recusas}
    return {"aprovado": True, "recusas": [], "arquivos": plano["arquivos"],
            "fichas": plano["fichas"], "lacunas": plano["lacunas"],
            "testes_aceitacao": [t["id"] for t in plano["testes_aceitacao"]]}


def cabeca_atual(raiz=RAIZ, executar=None):
    executar = subprocess.run if executar is None else executar
    processo = executar(["git", "rev-parse", "HEAD"], cwd=str(raiz),
                        capture_output=True, text=True, timeout=60)
    return processo.stdout.strip()


def gravar_resultado_e_registrar(tarefa, arquivos, resultado, modelo,
                                 testes_ok, saida_testes,
                                 ambiente=None, abrir_porteiro=None,
                                 raiz=RAIZ, executar=None):
    resultado = dict(resultado)
    resultado["executora"] = "executora-github"
    resultado["modelo"] = modelo
    resultado["testes_ok"] = testes_ok
    resultado["saida_testes"] = saida_testes[-1000:]
    caminho_resultado = ("prototipo/rodadas/resultado-muse-%s.json"
                         % tarefa)
    (raiz / caminho_resultado).write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2),
        encoding="utf-8")
    escritos = sorted(list(arquivos) + [caminho_resultado, REGISTRO])
    porteiro.registrar_escrita(
        raiz / REGISTRO, REPOSITORIO, "executora-github", escritos,
        cabeca_atual(raiz=raiz, executar=executar),
        ambiente=ambiente, abrir=abrir_porteiro)
    return caminho_resultado


def main():
    pacote = json.loads((RAIZ / "prototipo/rodadas/pacote-muse.json")
                        .read_text(encoding="utf-8"))
    estado = json.loads((RAIZ / "prototipo/rodadas/estado.json")
                        .read_text(encoding="utf-8"))
    desenho = (RAIZ / "FUSION-DESENHO-OFICIAL.md").read_text(
        encoding="utf-8")
    tarefa = pacote["tarefa"]
    caminho_resultado = (RAIZ / ("prototipo/rodadas/resultado-muse-%s.json"
                                 % tarefa))
    if caminho_resultado.exists():
        print("resultado já existe para %s; nada a construir" % tarefa)
        return 0
    plano, recusas = planejar(pacote)
    if plano is None:
        # plano reprovado não constrói: o resultado declara a recusa nomeada
        gravar_resultado_e_registrar(
            tarefa, {}, {"construido": [], "testes": "plano reprovado: "
                         "nada foi construído",
                         "plano": resumo_do_plano(None, recusas)},
            "nenhum", False, "plano reprovado")
        print("plano reprovado: %s" % ", ".join(r["recusa"] for r in recusas))
        return 0
    arquivos, resultado, modelo, ok, saida = construir(
        pacote, estado, desenho, plano=plano)
    resultado = dict(resultado)
    resultado["plano"] = resumo_do_plano(plano, [])
    gravar_resultado_e_registrar(tarefa, arquivos, resultado, modelo,
                                 ok, saida)
    print("construção gravada; testes_ok=%s modelo=%s" % (ok, modelo))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
