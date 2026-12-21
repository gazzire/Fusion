"""Governanta dentro do GitHub: constrói o pacote da rodada sem sair
do repositório, escrevendo somente pela porta do Porteiro.

Substitui a construção que antes nascia fora do GitHub. A governanta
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
import posixpath
import unicodedata
import importlib.util
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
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

# E47: pasta inteira dos fluxos, do nucleo e da Sentinela; e os arquivos que so o
# processo oficial escreve (estado, pacote, desenho). Comparacao sem maiuscula.
PASTAS_PROIBIDAS = (".github/workflows", "kernel", "sentinela")
ARQUIVOS_PROIBIDOS = ("prototipo/rodadas/estado.json",
                      "prototipo/rodadas/pacote-muse.json",
                      "FUSION-DESENHO-OFICIAL.md")
CAMINHOS_PROIBIDOS = tuple(p + "/" for p in PASTAS_PROIBIDAS) + ARQUIVOS_PROIBIDOS
REGISTRO = "prototipo/rodadas/registro-escritas.jsonl"
# Renomeacao (executora -> governanta): so o nome muda. O resultado novo nasce como
# resultado-governanta-<tarefa>.json; o nome antigo resultado-muse-<tarefa>.json
# continua legivel em toda leitura (resultados ja gravados, ponte da Muse).
ATOR = "governanta-github"
ATOR_ANTIGO = "executora-github"
PREFIXO_RESULTADO = "resultado-governanta-"
PREFIXOS_RESULTADO_LEGADOS = ("resultado-muse-",)
PASTA_RESULTADOS = "prototipo/rodadas"
REPOSITORIO = os.environ.get("GITHUB_REPOSITORY", "gazzire/fusion")


def _carregar(nome, arquivo):
    spec = importlib.util.spec_from_file_location(
        nome, Path(__file__).resolve().parent / arquivo)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


class ErroGovernanta(Exception):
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
    (nome_do_modelo, texto). Sem chave ou sem resposta: ErroGovernanta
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
    raise ErroGovernanta("nenhum modelo respondeu: "
                        + "; ".join(tentativas))


def normalizar_caminho(caminho):
    """E47: devolve o caminho normalizado ou recusa. Recusa o caminho cujo texto muda
    ao normalizar (./, //, barra invertida, a/../b, barra final, ponto ou espaco no
    fim do nome, forma Unicode compativel) em vez de conferir o texto limpo: a recusa
    nomeia o disfarce, e o que o modelo escreveu e o que se confere e o mesmo texto."""
    if not isinstance(caminho, str) or not caminho:
        raise ErroGovernanta("caminho precisa ser texto nao vazio")
    if any(ord(c) < 32 or ord(c) == 127 for c in caminho):
        raise ErroGovernanta("caminho com caractere de controle: %r" % caminho)
    if caminho.startswith("/") or re.match(r"^[A-Za-z]:", caminho):
        raise ErroGovernanta("caminho fora do repositório: %s" % caminho)
    if ".." in Path(caminho.replace("\\", "/")).parts:
        raise ErroGovernanta("caminho fora do repositório: %s" % caminho)
    normal = posixpath.normpath(caminho.replace("\\", "/"))
    normal = unicodedata.normalize("NFKC", normal)
    if normal != caminho or normal == ".":
        raise ErroGovernanta("caminho disfarçado, o texto muda ao normalizar: "
                            "%r vira %r" % (caminho, normal))
    for parte in normal.split("/"):
        if parte != parte.rstrip(" .") or not parte:
            raise ErroGovernanta("caminho disfarçado, nome termina em ponto "
                                "ou espaço: %r" % caminho)
    return normal


def validar_caminhos(arquivos):
    for caminho in arquivos:
        normal = normalizar_caminho(caminho)
        baixo = normal.casefold()
        for pasta in PASTAS_PROIBIDAS:
            if baixo == pasta or baixo.startswith(pasta + "/"):
                raise ErroGovernanta(
                    "caminho proibido para a governanta: %s" % caminho)
        if baixo.startswith("prototipo/rodadas/ponto-"):
            raise ErroGovernanta("caminho proibido para a governanta: %s" % caminho)
        for arquivo in ARQUIVOS_PROIBIDOS:
            if baixo == arquivo.casefold():
                raise ErroGovernanta(
                    "caminho proibido para a governanta: %s" % caminho)


def _conferir_segredos(textos):
    """Segurança enxuta antes de qualquer escrita: recusa com arquivo, tipo e
    linha nomeados. O valor do segredo nunca entra na mensagem nem no registro."""
    seguranca = _carregar("_seguranca", "seguranca_enxuta.py")
    try:
        seguranca.conferir_escrita_segura(dict(textos))
    except seguranca.SegredoEncontrado as exc:
        nomes = "; ".join("%s: %s linha %s" % (a["arquivo"], a["tipo"], a.get("linha"))
                          for a in exc.achados)
        raise ErroGovernanta("escrita recusada, padrão de segredo em " + nomes)


def interpretar_resposta(texto, escopo=None):
    if not isinstance(texto, str) or not texto.strip():
        raise ErroGovernanta("resposta do modelo vazia")
    try:
        dados = json.loads(texto)
    except (ValueError, TypeError):
        raise ErroGovernanta("resposta do modelo não é JSON válido")
    arquivos = dados.get("arquivos")
    resultado = dados.get("resultado")
    if not isinstance(arquivos, dict) or not arquivos:
        raise ErroGovernanta("resposta sem arquivos de construção")
    if not isinstance(resultado, dict):
        raise ErroGovernanta("resposta sem resultado da rodada")
    for caminho, conteudo in arquivos.items():
        if not isinstance(conteudo, str):
            raise ErroGovernanta("conteúdo não textual em %s" % caminho)
    validar_caminhos(list(arquivos))
    _conferir_segredos(arquivos)
    if escopo is not None:
        fora = _carregar("_escopo_plano", "escopo_positivo.py") \
            .conferir_escrita(list(arquivos), escopo)
        if fora:
            raise ErroGovernanta("escrita fora do escopo do plano: %s"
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
        "Você é a governanta do FUSION. Construa exatamente o que o "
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


def _medir(medicao, mensagens, texto):
    """Declaração na origem: conta chamadas e fichas (palavras) de entrada e saída."""
    if medicao is None:
        return
    medicao["chamadas"] = medicao.get("chamadas", 0) + 1
    medicao["fichas_entrada"] = medicao.get("fichas_entrada", 0) + sum(
        len(str(m.get("content", "")).split()) for m in mensagens)
    medicao["fichas_saida"] = medicao.get("fichas_saida", 0) + len(str(texto).split())


def declarar_orcamento(medicao, segundos):
    """Declaração da Governanta e fechamento único da rodada (custo_guardrail).
    Medição ausente vira fechamento medicao_ausente, nunca zero silencioso."""
    custo = _carregar("_custo", "custo_guardrail.py")
    declaracoes = []
    if medicao and medicao.get("chamadas", 0) >= 1:
        declaracoes.append(custo.declarar_medicao(
            "governanta", medicao["fichas_entrada"], medicao["fichas_saida"],
            medicao["chamadas"], max(0.0, float(segundos)), None, "gratuito"))
    return custo.fechar_rodada(declaracoes)


def desfazer_arquivos(arquivos, raiz=RAIZ, executar=None):
    """Impedimento do empurrão: construção reprovada nos testes não deixa
    código no ramo. Arquivo rastreado volta ao que era; arquivo novo sai."""
    executar = subprocess.run if executar is None else executar
    for caminho in sorted(arquivos):
        rastreado = executar(["git", "ls-files", "--error-unmatch", caminho],
                             cwd=str(raiz), capture_output=True, text=True,
                             timeout=60).returncode == 0
        if rastreado:
            executar(["git", "checkout", "--", caminho], cwd=str(raiz),
                     capture_output=True, text=True, timeout=60)
        else:
            alvo = raiz / caminho
            if alvo.is_file():
                alvo.unlink()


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
              raiz=RAIZ, executar=None, plano=None, medicao=None, ponto=None):
    """Constrói, testa, repara uma vez se preciso. Devolve
    (arquivos_aplicados, resultado, modelo, testes_ok, saida)."""
    escopo = None
    if plano:
        escopo = _carregar("_plano", "engenharia_plano.py").escopo_do_plano(plano)
    def medir(nome, funcao):
        return funcao() if ponto is None else ponto.medir(nome, funcao)

    saudaveis = medir("saude", lambda: saude_modelos(ambiente=ambiente, abrir=abrir))
    if not saudaveis:
        raise ErroGovernanta("nenhum modelo saudável no teste de saúde")
    tentativas_interpretacao = []
    melhor_falha = None
    if ponto is not None and all(e[0] in ponto.dados["esgotados"] for e in saudaveis):
        ponto.dados["esgotados"] = []  # cadeia inteira percorrida: recomeca a volta
    for entrada in saudaveis:
        falha = None
        arquivos_anteriores = None
        primeira = 1
        if ponto is not None:
            if entrada[0] in ponto.dados["esgotados"]:
                continue
            salvo = ponto.dados["pendente"]
            if salvo and ponto.dados["modelo"] == entrada[0]:
                # retomada: a resposta ja paga e testada sem chamar o modelo de novo
                arquivos, resultado = salvo["arquivos"], salvo["resultado"]
                modelo, primeira = salvo["modelo"], salvo["tentativa"]
                validar_caminhos(arquivos)
                aplicar_arquivos(arquivos, raiz=raiz)
                ok, saida = medir("testes:%s:%d" % (entrada[0], primeira),
                                  lambda: _conferir_construcao(plano, raiz, executar))
                if ok:
                    return arquivos, resultado, modelo, True, saida
                falha, arquivos_anteriores = saida, arquivos
                melhor_falha = (arquivos, resultado, modelo, False, saida)
                ponto.dados["pendente"] = None
                primeira += 1
                if primeira > 3:
                    ponto.dados["esgotados"].append(entrada[0])
                ponto.gravar()
        for tentativa in range(primeira, 4):
            mensagens = montar_mensagens(pacote, estado, desenho, falha,
                                         arquivos_anteriores, plano=plano)
            try:
                modelo, texto = medir(
                    "modelo:%s:%d" % (entrada[0], tentativa),
                    lambda: chamar_modelo(mensagens, ambiente=ambiente,
                                          abrir=abrir, modelos=(entrada,)))
                _medir(medicao, mensagens, texto)
            except ErroGovernanta as exc:
                # erro de chamada pode ser passageiro: nao esgota o modelo
                tentativas_interpretacao.append(f"{entrada[0]}: {exc}")
                break
            try:
                arquivos, resultado = interpretar_resposta(texto, escopo)
            except ErroGovernanta as exc:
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
                    modelo, texto = medir(
                        "reparo:%s:%d" % (entrada[0], tentativa),
                        lambda: chamar_modelo(reparo, ambiente=ambiente,
                                              abrir=abrir, modelos=(entrada,)))
                    _medir(medicao, reparo, texto)
                    arquivos, resultado = interpretar_resposta(texto, escopo)
                except ErroGovernanta as exc2:
                    trecho = " ".join(texto.split())[:200]
                    tentativas_interpretacao.append(
                        f"{modelo}: {exc2} inicio_da_resposta={trecho!r}")
                    _esgotar(ponto, entrada[0])
                    break
            if ponto is not None:
                # o ponto vai para o ramo: passa pela Seguranca antes de ser gravado
                _conferir_segredos(dict(arquivos, resultado=json.dumps(resultado, ensure_ascii=False)))
                ponto.dados.update(modelo=entrada[0], pendente={
                    "arquivos": arquivos, "resultado": resultado,
                    "modelo": modelo, "tentativa": tentativa})
                ponto.gravar()
            aplicar_arquivos(arquivos, raiz=raiz)
            ok, saida = medir("testes:%s:%d" % (entrada[0], tentativa),
                              lambda: _conferir_construcao(plano, raiz, executar))
            if ok:
                return arquivos, resultado, modelo, True, saida
            falha = saida
            arquivos_anteriores = arquivos
            melhor_falha = (arquivos, resultado, modelo, False, saida)
            if tentativa == 3:
                tentativas_interpretacao.append(
                    f"{modelo}: testes reprovados após três tentativas")
                _esgotar(ponto, entrada[0])
                break
    if melhor_falha is not None:
        return melhor_falha
    raise ErroGovernanta("nenhum modelo entregou construção interpretável: "
                        + " | ".join(tentativas_interpretacao))


def _esgotar(ponto, nome):
    if ponto is not None:
        ponto.dados["esgotados"].append(nome)
        ponto.dados["pendente"] = None
        ponto.gravar()


def salvar_ponto(motivo_parada=None, raiz=RAIZ, executar=None, ambiente=None,
                 abrir_porteiro=None):
    """Grava no Porteiro a escrita do ponto (tentativa interrompida ou parada
    declarada). Devolve os caminhos a gravar, ou lista vazia sem ponto."""
    pacote = json.loads((raiz / "prototipo/rodadas/pacote-muse.json").read_text(encoding="utf-8"))
    ponto = _carregar("_ponto", "ponto_de_salvamento.py").Ponto(raiz, pacote["tarefa"])
    if motivo_parada:
        ponto.dados["parada"] = {"motivo": motivo_parada,
                                 "instante": datetime.now(timezone.utc).isoformat()}
        ponto.gravar()
    if not ponto.caminho.is_file():
        print("sem ponto de salvamento para %s" % pacote["tarefa"])
        return []
    escritos = [ponto.caminho.relative_to(raiz).as_posix(), REGISTRO]
    porteiro.registrar_escrita(
        raiz / REGISTRO, REPOSITORIO, ATOR, escritos,
        cabeca_atual(raiz=raiz, executar=executar),
        ambiente=ambiente, abrir=abrir_porteiro, papel="ciclo")
    return escritos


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


ARQUIVO_EMPRESTIMOS = "prototipo/rodadas/emprestimos-ponte.json"
ARQUIVO_ORCAMENTO = "prototipo/rodadas/orcamento.json"


def emprestar_do_plano(plano, tarefa, raiz=RAIZ):
    """Empresta as fichas citadas pelo plano. Sem ficha, não há registro (lacuna)."""
    if not plano["fichas"]:
        return None
    ponte = _carregar("_ponte", "biblioteca_ponte.py")
    caminho = raiz / ARQUIVO_EMPRESTIMOS
    if caminho.is_file():
        registro = json.loads(caminho.read_text(encoding="utf-8"))
    else:
        registro = {"fichas": sorted(plano["fichas"]), "historico": []}
    registro["fichas"] = sorted(set(registro["fichas"]) | set(plano["fichas"]))
    for ficha in plano["fichas"]:
        ponte.emprestar(registro, ficha, tarefa)
    _gravar_json(caminho, registro)
    return registro


def devolver_do_plano(registro, plano, tarefa, ok, raiz=RAIZ):
    """Devolução com evidência: resultado funcionou/falhou e o texto da rodada."""
    if registro is None:
        return
    ponte = _carregar("_ponte", "biblioteca_ponte.py")
    for ficha in plano["fichas"]:
        ponte.devolver(registro, ficha, "funcionou" if ok else "falhou",
                       "rodada %s: testes_ok=%s" % (tarefa, ok))
    _gravar_json(raiz / ARQUIVO_EMPRESTIMOS, registro)


def escrever_orcamento(fechamento, raiz=RAIZ):
    """Único escritor do fechamento da rodada: o Cão de Guarda o lê."""
    _gravar_json(raiz / ARQUIVO_ORCAMENTO, {"fechamento": fechamento})


def _gravar_json(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2,
                                  sort_keys=True), encoding="utf-8")


def cabeca_atual(raiz=RAIZ, executar=None):
    executar = subprocess.run if executar is None else executar
    processo = executar(["git", "rev-parse", "HEAD"], cwd=str(raiz),
                        capture_output=True, text=True, timeout=60)
    return processo.stdout.strip()


def gravar_resultado_e_registrar(tarefa, arquivos, resultado, modelo,
                                 testes_ok, saida_testes,
                                 ambiente=None, abrir_porteiro=None,
                                 raiz=RAIZ, executar=None, agora=None):
    resultado = dict(resultado)
    # E37: o resultado nasce com o nome do pacote; tarefa de outro pacote recusa.
    if resultado.get("tarefa", tarefa) != tarefa:
        raise ErroGovernanta(
            "resultado_tarefa_divergente: o resultado traz a tarefa %r e o "
            "pacote e %r" % (resultado.get("tarefa"), tarefa))
    resultado["tarefa"] = tarefa
    textos = {c: (raiz / c).read_text(encoding="utf-8")
              for c in arquivos if (raiz / c).is_file()}
    textos["resultado"] = json.dumps(resultado, ensure_ascii=False)
    _conferir_segredos(textos)
    # E50: o instante da gravacao e da governanta, em UTC; o que o modelo mandou
    # (esse campo ou os apelidos que a escolha do mais recente tambem le) e ignorado.
    for apelido in ("registrado_em", "recorded_at"):
        resultado.pop(apelido, None)
    resultado["gravado_em"] = (agora or (lambda: datetime.now(timezone.utc)))() \
        .astimezone(timezone.utc).isoformat()
    resultado["governanta"] = "governanta-github"
    resultado["modelo"] = modelo
    resultado["testes_ok"] = testes_ok
    resultado["saida_testes"] = saida_testes[-1000:]
    caminho_resultado = ("%s/%s%s.json" % (PASTA_RESULTADOS, PREFIXO_RESULTADO, tarefa))
    (raiz / caminho_resultado).write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2),
        encoding="utf-8")
    escritos = sorted(list(arquivos) + [caminho_resultado, REGISTRO])
    porteiro.registrar_escrita(
        raiz / REGISTRO, REPOSITORIO, ATOR, escritos,
        cabeca_atual(raiz=raiz, executar=executar),
        ambiente=ambiente, abrir=abrir_porteiro, papel="ciclo")
    return caminho_resultado


# Nomes antigos continuam importaveis durante a transicao.
ErroExecutora = ErroGovernanta


def _ler_resultado_gravado(caminho):
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return dados if isinstance(dados, dict) else None


def barreira_de_gravacao(raiz=RAIZ, executar=None):
    """Segunda barreira (fluxo da Governanta): antes de gravar no ramo, le o resultado
    mais recente; se os testes dele nao foram aprovados (testes_ok diferente de true),
    descarta todo o resto do que mudou na arvore e deixa so o resultado e o registro.
    Devolve {"decisao": "gravar_tudo"|"so_resultado", "descartados": [...], "resultado": ...}.
    Resultado ilegivel ou sem testes_ok verdadeiro conta como reprovado: na duvida,
    nao empurra codigo."""
    executar = subprocess.run if executar is None else executar
    raiz = Path(raiz)
    pasta = raiz / "prototipo" / "rodadas"
    candidatos = sorted(
        c for prefixo in (PREFIXO_RESULTADO,) + PREFIXOS_RESULTADO_LEGADOS
        for c in pasta.glob(prefixo + "*.json"))
    if not candidatos:
        return {"decisao": "gravar_tudo", "descartados": [], "resultado": None}
    mais = _carregar("_interpelacao_recencia", "interpelacao_gemini.py")
    cwd_antes = os.getcwd()
    os.chdir(str(raiz))
    try:
        recente = mais.resultado_mais_recente()
    finally:
        os.chdir(cwd_antes)
    recente = recente.replace("\\", "/")
    dados = _ler_resultado_gravado(raiz / recente)
    if dados is not None and dados.get("testes_ok") is True:
        return {"decisao": "gravar_tudo", "descartados": [], "resultado": recente}
    manter = {recente, REGISTRO}
    manter.update(c.relative_to(raiz).as_posix() for c in pasta.glob("ponto-*.json"))
    saida = executar(["git", "status", "--porcelain", "--untracked-files=all"],
                     cwd=str(raiz), capture_output=True, text=True, timeout=60).stdout or ""
    descartados = []
    for linha in saida.splitlines():
        caminho = linha[3:].strip().strip('"')
        if " -> " in caminho:
            caminho = caminho.split(" -> ")[-1]
        if not caminho or caminho in manter:
            continue
        rastreado = executar(["git", "ls-files", "--error-unmatch", caminho], cwd=str(raiz),
                             capture_output=True, text=True, timeout=60).returncode == 0
        if rastreado:
            executar(["git", "checkout", "HEAD", "--", caminho], cwd=str(raiz),
                     capture_output=True, text=True, timeout=60)
        else:
            alvo = raiz / caminho
            if alvo.is_file():
                alvo.unlink()
        descartados.append(caminho)
    return {"decisao": "so_resultado", "descartados": sorted(descartados), "resultado": recente}


def main():
    if "--barreira" in sys.argv[1:]:
        decisao = barreira_de_gravacao()
        print("barreira: %s; resultado=%s; descartados=%d"
              % (decisao["decisao"], decisao["resultado"], len(decisao["descartados"])))
        for caminho in decisao["descartados"]:
            print("descartado: %s" % caminho)
        return 0
    if "--salvar-ponto" in sys.argv[1:]:
        salvar_ponto(os.environ.get("FUSION_PARADA") or None)
        return 0
    pacote = json.loads((RAIZ / "prototipo/rodadas/pacote-muse.json")
                        .read_text(encoding="utf-8"))
    estado = json.loads((RAIZ / "prototipo/rodadas/estado.json")
                        .read_text(encoding="utf-8"))
    desenho = (RAIZ / "FUSION-DESENHO-OFICIAL.md").read_text(
        encoding="utf-8")
    tarefa = pacote["tarefa"]
    caminho_resultado = (RAIZ / ("%s/%s%s.json" % (PASTA_RESULTADOS, PREFIXO_RESULTADO, tarefa)))
    legados = [RAIZ / ("%s/%s%s.json" % (PASTA_RESULTADOS, p, tarefa))
               for p in PREFIXOS_RESULTADO_LEGADOS]
    if caminho_resultado.exists() or any(l.exists() for l in legados):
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
    registro = emprestar_do_plano(plano, tarefa)
    medicao = {}
    inicio = time.monotonic()
    ponto = _carregar("_ponto", "ponto_de_salvamento.py").Ponto(RAIZ, tarefa)
    ponto.abrir_tentativa(os.environ.get("GITHUB_RUN_ID", ""))
    arquivos, resultado, modelo, ok, saida = construir(
        pacote, estado, desenho, plano=plano, medicao=medicao, ponto=ponto)
    resultado = dict(resultado)
    resultado["plano"] = resumo_do_plano(plano, [])
    resultado["orcamento"] = declarar_orcamento(medicao, time.monotonic() - inicio)
    devolver_do_plano(registro, plano, tarefa, ok)
    if not ok:
        # impedimento: testes reprovados gravam só o registro da falha
        desfazer_arquivos(arquivos)
        arquivos = {}
    ponto.concluir()
    resultado["tempo_por_etapa"] = [t["etapas"] for t in ponto.dados["tentativas"]]
    resultado["alertas_de_medicao"] = ponto.dados["alertas"]
    gravar_resultado_e_registrar(tarefa, dict(arquivos, **{
        ponto.caminho.relative_to(RAIZ).as_posix(): ""}), resultado, modelo,
        ok, saida)
    escrever_orcamento(resultado["orcamento"])
    print("construção gravada; testes_ok=%s modelo=%s" % (ok, modelo))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
