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
     "openai/gpt-oss-120b"),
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
    # registrado antes de executar: dataclass com anotacoes futuras
    # resolve tipos pelo modulo em sys.modules (item 7, custo_medido)
    sys.modules[nome] = modulo
    spec.loader.exec_module(modulo)
    return modulo


class ErroGovernanta(Exception):
    pass


def _abrir_padrao(url, dados, cabecalhos):
    # sem User-Agent proprio o Groq recusa com 403 (error code: 1010)
    pedido = urllib.request.Request(
        url, data=dados, method="POST",
        headers={"User-Agent": "fusion-governanta/1.0", **cabecalhos})
    try:
        with urllib.request.urlopen(pedido, timeout=600) as resposta:
            return resposta.status, resposta.read().decode("utf-8")
    except urllib.error.HTTPError as erro:
        return erro.code, erro.read().decode("utf-8", "replace")


def cadeia_permitida(ambiente):
    """Modelo pago fica fora da cadeia, inclusive do teste de saude, ate o
    dono ligar a variavel FUSION_PERMITIR_PAGO = sim no repositorio."""
    if ambiente.get("FUSION_PERMITIR_PAGO") == "sim":
        return MODELOS
    return tuple(m for m in MODELOS if not m[0].endswith("-pago"))


def chamar_modelo_com_uso(mensagens, ambiente=None, abrir=None, modelos=None,
                          medidor=None, livro=None, etapa="construcao",
                          arquivo=""):
    """Chama o primeiro modelo gratuito que responder. Devolve
    (nome_do_modelo, texto, uso). Uso traz fichas e custo reais da
    resposta do provedor (campo usage); campo ausente fica None e o
    medidor o declara como medicao_ausente, nunca zero assumido.
    Com medidor, cada chamada real entra no MedidorCustoRodada (item 7);
    com livro, o consumo entra no LivroDeCota (item 3)."""
    ambiente = os.environ if ambiente is None else ambiente
    abrir = _abrir_padrao if abrir is None else abrir
    tentativas = []
    for nome, variavel, url, modelo in (
            cadeia_permitida(ambiente) if modelos is None else modelos):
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
        uso_bruto = dados.get("usage") if isinstance(dados, dict) else None
        uso_bruto = uso_bruto if isinstance(uso_bruto, dict) else {}
        uso = {"fichas_entrada": uso_bruto.get("prompt_tokens"),
               "fichas_saida": uso_bruto.get("completion_tokens"),
               "custo_usd": uso_bruto.get("cost")}
        if medidor is not None:
            medidor.registrar_chamada(
                etapa=etapa, modelo=nome, arquivo=arquivo,
                fichas_entrada=uso["fichas_entrada"],
                fichas_saida=uso["fichas_saida"],
                custo_usd=uso["custo_usd"])
        if livro is not None:
            livro.registrar_consumo(nome.split("-")[0], time.time())
        return nome, conteudo, uso
    raise ErroGovernanta("nenhum modelo respondeu: "
                        + "; ".join(tentativas))


def chamar_modelo(mensagens, ambiente=None, abrir=None, modelos=None,
                  medidor=None, livro=None, etapa="construcao", arquivo=""):
    """Chama o primeiro modelo gratuito que responder. Devolve
    (nome_do_modelo, texto). Sem chave ou sem resposta: ErroGovernanta
    nomeando cada tentativa."""
    nome, conteudo, _uso = chamar_modelo_com_uso(
        mensagens, ambiente=ambiente, abrir=abrir, modelos=modelos,
        medidor=medidor, livro=livro, etapa=etapa, arquivo=arquivo)
    return nome, conteudo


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


def interpretar_resposta(texto, escopo=None, fonte_escopo="plano"):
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
            raise ErroGovernanta("escrita fora do escopo do %s: %s"
                                % (fonte_escopo, ", ".join(sorted(fora))))
    return arquivos, resultado


def aplicar_arquivos(arquivos, raiz=RAIZ):
    for caminho, conteudo in arquivos.items():
        destino = raiz / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(conteudo, encoding="utf-8")


def rodar_testes(raiz=RAIZ, executar=None, arquivos_alterados=None,
                 julgamento_final=False):
    executar = subprocess.run if executar is None else executar
    comando = [sys.executable, "-m", "unittest", "discover", "-s", "testes"]
    if arquivos_alterados:
        incremental = _carregar("_teste_incremental", "teste_incremental.py")
        selecionados, suite_inteira = incremental.selecionar_testes(
            raiz, arquivos_alterados, julgamento_final=julgamento_final)
        if selecionados and not suite_inteira:
            comando = [sys.executable, "-m", "unittest"] + [
                "testes." + nome[:-3] for nome in selecionados]
    processo = executar(
        comando,
        cwd=str(raiz), capture_output=True, text=True, timeout=900)
    saida = (processo.stdout or "") + (processo.stderr or "")
    if processo.returncode == 0:
        return True, saida[-4000:]
    linhas_falha = [l for l in saida.splitlines()
                    if l.startswith(("FAIL:", "ERROR:"))]
    resumo = "\n".join(linhas_falha[:40])
    return False, (resumo + "\n" + saida[-3000:])[-6000:]


_COFRE_CONTEXTO = _carregar(
    "_contexto_reaproveitado", "contexto_reaproveitado.py").CofreDeContexto()


def _codigo_do_simbolo(arquivo, nome, raiz):
    """Código atual de um símbolo citado (assinatura e corpo), lido da árvore.
    Devolve o texto do símbolo, ou None quando arquivo ou símbolo não existe."""
    caminho = Path(raiz) / arquivo
    try:
        fonte = caminho.read_text(encoding="utf-8")
        arvore = ast.parse(fonte)
    except (OSError, SyntaxError, ValueError):
        return None
    alvo = nome.split(".")[-1]
    linhas = fonte.splitlines()
    candidatos = [no for no in ast.walk(arvore)
                  if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef,
                                     ast.ClassDef)) and no.name == alvo]
    if not candidatos:
        return None
    # o símbolo do topo do arquivo vem primeiro; método depois
    candidatos.sort(key=lambda no: (no.col_offset, no.lineno))
    no = candidatos[0]
    inicio = min([d.lineno for d in no.decorator_list] + [no.lineno])
    fim = getattr(no, "end_lineno", no.lineno)
    return "\n".join(linhas[inicio - 1:fim])


def _codigo_dos_simbolos_do_plano(plano, raiz):
    """E53: código dos símbolos citados no plano, para a Governanta construir
    contra as assinaturas reais. Símbolo não localizado entra nomeado, nunca
    omitido em silêncio."""
    simbolos = sorted(set(plano.get("simbolos") or [])
                      | {s for t in plano.get("tarefas") or []
                         for s in t.get("simbolos") or []})
    if not simbolos:
        return ""
    trechos = []
    total = 0
    for simbolo in simbolos:
        arquivo, _, nome = simbolo.partition("::")
        codigo = _codigo_do_simbolo(arquivo, nome, raiz) if nome else None
        if codigo is None:
            trechos.append("SÍMBOLO NÃO LOCALIZADO: %s" % simbolo)
            continue
        codigo = codigo[:6000]
        total += len(codigo)
        if total > 24000:
            trechos.append("SÍMBOLO %s: código omitido por limite de "
                           "contexto, assinatura acima no plano" % simbolo)
            continue
        trechos.append("SÍMBOLO %s:\n%s" % (simbolo, codigo))
    return ("\n\nCÓDIGO DOS SÍMBOLOS CITADOS NO PLANO (assinaturas e corpo "
            "atuais; construa contra estas assinaturas, sem inventar "
            "outras):\n" + "\n\n".join(trechos))


def montar_mensagens(pacote, estado, desenho, falha_anterior=None,
                     arquivos_anteriores=None, plano=None, raiz=RAIZ):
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
    cofre_mod = _carregar("_contexto_reaproveitado", "contexto_reaproveitado.py")
    registro_ctx, _motivo_ctx = _COFRE_CONTEXTO.reaproveitar(
        "desenho", "FUSION-DESENHO-OFICIAL.md", desenho)
    if registro_ctx is None:
        trecho_desenho = desenho[:8000]
        _COFRE_CONTEXTO.guardar("desenho", "FUSION-DESENHO-OFICIAL.md", desenho,
                                {"trecho": trecho_desenho})
    else:
        trecho_desenho = registro_ctx["trecho"]
    contexto = ("PACOTE:\n%s\n\nESTADO:\n%s\n\nDESENHO (trecho):\n%s"
                % (json.dumps(pacote, ensure_ascii=False)[:8000],
                   json.dumps(estado, ensure_ascii=False)[:2000],
                   trecho_desenho))
    if plano:
        contexto += ("\n\nPLANO APROVADO (escreva somente estes arquivos "
                     "e inclua os testes de aceitação nomeados):\n"
                     + json.dumps({"arquivos": plano["arquivos"],
                                   "testes_aceitacao":
                                   plano["testes_aceitacao"],
                                   "invariantes": plano["invariantes"],
                                   "ordem": plano["ordem"]},
                                  ensure_ascii=False)[:4000])
        contexto += _texto_das_fichas(plano, raiz)
        contexto += _codigo_dos_simbolos_do_plano(plano, raiz)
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
    for nome, variavel, url, modelo in cadeia_permitida(ambiente):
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
                "max_tokens": 1024,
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
                "max_tokens": 1024,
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


def declarar_orcamento(medicao, segundos, medidor=None):
    """Declaração da Governanta e fechamento único da rodada (custo_guardrail).
    Medição ausente vira fechamento medicao_ausente, nunca zero silencioso.
    Item 7: com medidor de custo real (MedidorCustoRodada), a declaração
    nasce das fichas e do custo reais por chamada; medição incompleta
    (alguma chamada sem usage) fecha como medicao_ausente, sem total
    parcial apresentado como completo."""
    custo = _carregar("_custo", "custo_guardrail.py")
    declaracoes = []
    if medidor is not None and medidor.registros:
        resumo = medidor.resumo()
        if resumo["medicao_completa"]:
            total_custo = resumo["total_custo_usd"]
            declaracoes.append(custo.declarar_medicao(
                "governanta",
                sum(r["fichas_entrada"] for r in resumo["registros"]),
                sum(r["fichas_saida"] for r in resumo["registros"]),
                resumo["total_chamadas"],
                max(0.0, float(segundos)),
                total_custo if total_custo > 0 else None,
                None if total_custo > 0 else "gratuito"))
        return custo.fechar_rodada(declaracoes)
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
              raiz=RAIZ, executar=None, plano=None, medicao=None, ponto=None,
              medidor=None, livro=None, usar_paralelo=False):
    """Constrói, testa, repara uma vez se preciso. Devolve
    (arquivos_aplicados, resultado, modelo, testes_ok, saida).
    Item 1: com usar_paralelo e plano aprovado, constrói em paralelo
    por arquivo (construcao_paralela) com os mesmos portões.
    Item 7: com medidor, cada chamada real grava fichas e custo."""
    # E52: o teto da escrita é o escopo do pacote quando ele o declara; o
    # escopo derivado do plano só vale sem escopo do pacote. Plano com
    # arquivo fora do escopo do pacote recusa antes de chamar modelo.
    escopo = escopo_do_pacote(pacote)
    fonte_escopo = "pacote" if escopo else "plano"
    if escopo and plano:
        fora = _carregar("_escopo_pacote", "escopo_positivo.py") \
            .conferir_escrita(list(plano["arquivos"]), escopo)
        if fora:
            raise ErroGovernanta(
                "plano fora do escopo do pacote: %s" % ", ".join(sorted(fora)))
    if escopo is None and plano:
        escopo = _carregar("_plano", "engenharia_plano.py").escopo_do_plano(plano)
    if usar_paralelo and plano:
        return construir_em_paralelo(
            pacote, estado, desenho, ambiente=ambiente, abrir=abrir,
            raiz=raiz, executar=executar, plano=plano, medicao=medicao,
            ponto=ponto, medidor=medidor, livro=livro, escopo=escopo,
            fonte_escopo=fonte_escopo)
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
                if escopo:
                    fora = _carregar("_escopo_retomada", "escopo_positivo.py") \
                        .conferir_escrita(list(arquivos), escopo)
                    if fora:
                        raise ErroGovernanta(
                            "escrita fora do escopo do %s: %s"
                            % (fonte_escopo, ", ".join(sorted(fora))))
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
                                         arquivos_anteriores, plano=plano,
                                         raiz=raiz)
            try:
                modelo, texto = medir(
                    "modelo:%s:%d" % (entrada[0], tentativa),
                    lambda: chamar_modelo(mensagens, ambiente=ambiente,
                                          abrir=abrir, modelos=(entrada,),
                                          medidor=medidor, livro=livro,
                                          etapa="construcao:%s:%d" % (entrada[0], tentativa)))
                _medir(medicao, mensagens, texto)
            except ErroGovernanta as exc:
                # erro de chamada pode ser passageiro: nao esgota o modelo
                tentativas_interpretacao.append(f"{entrada[0]}: {exc}")
                break
            try:
                arquivos, resultado = interpretar_resposta(texto, escopo, fonte_escopo)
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
                                              abrir=abrir, modelos=(entrada,),
                                              medidor=medidor, livro=livro,
                                              etapa="reparo:%s:%d" % (entrada[0], tentativa)))
                    _medir(medicao, reparo, texto)
                    arquivos, resultado = interpretar_resposta(texto, escopo, fonte_escopo)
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


def construir_em_paralelo(pacote, estado, desenho, ambiente=None, abrir=None,
                          raiz=RAIZ, executar=None, plano=None, medicao=None,
                          ponto=None, medidor=None, livro=None, escopo=None,
                          fonte_escopo="plano"):
    """Conserto da rodada 022 costurado: corrida paralela de modelos
    (primeiro saudavel vence), escrita incremental do Porteiro com
    ponto de salvamento por arquivo, orcamento por etapa com corte e
    retomada, e fechamento da rodada por evento.

    A escrita incremental cai numa area de preparacao da rodada
    (prototipo/rodadas/construcao-<tarefa>): cada arquivo fica gravado
    assim que pronto e a retomada pula o que ja esta gravado, tambem
    entre execucoes, porque o conteudo gravado entra no ponto de
    salvamento da Governanta. A arvore so recebe os arquivos na
    juncao conferida (aceitacao do plano e suite); juncao reprovada
    desfaz a arvore e roda uma passada de reparo com a falha no
    contexto. O fechamento por evento monta o evento de construcao
    gravada (disparo_evento) no instante em que o ultimo arquivo e
    gravado. Devolve (arquivos, resultado, modelo, ok, saida)."""
    import shutil
    import threading
    rapida = _carregar("_rodada_rapida", "governanta_rodada_rapida.py")
    incremental = _carregar("_porteiro_incremental", "porteiro_incremental.py")
    disparo = _carregar("_disparo_evento", "disparo_evento.py")
    medido = _carregar("_custo_medido", "custo_medido.py")
    if medidor is None:
        medidor = medido.MedidorCustoRodada(
            rodada_id=str(pacote.get("tarefa", "rodada")))
    tarefa = str(pacote.get("tarefa", "rodada"))
    slug = re.sub(r"\W+", "_", tarefa).strip("_") or "rodada"

    def medir(nome, funcao):
        return funcao() if ponto is None else ponto.medir(nome, funcao)

    saudaveis = medir("saude", lambda: saude_modelos(ambiente=ambiente, abrir=abrir))
    if not saudaveis:
        raise ErroGovernanta("nenhum modelo saudável no teste de saúde")
    por_nome = {e[0]: e for e in saudaveis}
    # modelo pago so entra quando nenhum gratuito esta saudavel: a corrida e
    # paralela e chamaria (e cobraria) o pago junto com os gratuitos
    nomes_modelos = ([e[0] for e in saudaveis if not e[0].endswith("-pago")]
                     or [e[0] for e in saudaveis])
    arquivos_alvo = list(plano["arquivos"])
    resultados_modelo = {}
    teto_estourado = {}
    trava = threading.Lock()
    orcamento = rapida.OrcamentoEtapa(
        chamada_modelo_s=600.0, construcao_arquivo_s=900.0,
        rodada_total_s=3000.0)

    def invocar(modelo_nome, arquivo, falha_anterior=None, anteriores=None):
        mensagens = montar_mensagens(
            pacote, estado, desenho, falha_anterior, anteriores, plano=plano,
            raiz=raiz)
        mensagens.append({"role": "user", "content":
                          "Nesta chamada, construa somente o arquivo %s e "
                          "devolva o JSON completo com esse arquivo em "
                          "arquivos." % arquivo})
        try:
            nome, texto, _uso = chamar_modelo_com_uso(
                mensagens, ambiente=ambiente, abrir=abrir,
                modelos=(por_nome[modelo_nome],), medidor=medidor,
                livro=livro, etapa="construcao:%s" % arquivo, arquivo=arquivo)
        except medido.TetoExcedidoError as exc:
            with trava:
                teto_estourado["motivo"] = str(exc)
            raise
        _medir(medicao, mensagens, texto)
        arquivos, resultado = interpretar_resposta(texto, escopo, fonte_escopo)
        conteudo = arquivos.get(arquivo, "")
        if not conteudo.strip():
            raise ErroGovernanta("resposta sem o arquivo %s" % arquivo)
        if arquivo.endswith(".py"):
            try:
                ast.parse(conteudo)
            except (SyntaxError, ValueError) as exc:
                raise ErroGovernanta(
                    "sintaxe invalida em %s: %s" % (arquivo, exc))
        with trava:
            resultados_modelo[arquivo] = {"resultado": resultado,
                                          "modelo": nome,
                                          "conteudo": conteudo}
        return conteudo

    def persistir_no_ponto(porteiro_inc):
        if ponto is None:
            return
        gravados = {}
        for arq in arquivos_alvo:
            if porteiro_inc.ja_gravado(arq):
                caminho = porteiro_inc.dir_saida / arq
                gravados[arq] = {
                    "conteudo": caminho.read_text(encoding="utf-8"),
                    "modelo": porteiro_inc.estado_snapshot()
                    ["arquivos_gravados"].get(arq, {}).get("modelo", "")}
        with trava:
            ponto.dados["rapido"] = gravados
            ponto.gravar()

    def passada(sufixo, falha_anterior=None):
        porteiro_inc = incremental.PorteiroIncremental(
            Path(raiz) / "prototipo" / "rodadas",
            "construcao-%s%s" % (slug, sufixo), arquivos_alvo)
        evento = {}

        def ao_fechar(recibo):
            try:
                cabeca = cabeca_atual(raiz=raiz, executar=executar)
            except Exception:
                cabeca = ""
            evento["recibo"] = recibo
            evento["disparo"] = disparo.evento_de_construcao(
                tarefa, cabeca or "sem-cabeca")

        porteiro_inc.registrar_fechamento(ao_fechar)
        if ponto is not None and not sufixo:
            for arq, salvo in (ponto.dados.get("rapido") or {}).items():
                if arq in arquivos_alvo and not porteiro_inc.ja_gravado(arq):
                    porteiro_inc.gravar_arquivo(
                        arq, salvo.get("conteudo", ""),
                        salvo.get("modelo", ""), 0.0)
                    resultados_modelo[arq] = {
                        "resultado": {}, "modelo": salvo.get("modelo", ""),
                        "conteudo": salvo.get("conteudo", "")}
        anteriores = None
        if falha_anterior:
            anteriores = {arq: resultados_modelo.get(arq, {}).get("conteudo", "")
                          for arq in arquivos_alvo}
        rel = medir("construcao_rapida%s" % sufixo, lambda:
                    rapida.executar_construcao_governanta(
                        porteiro=porteiro_inc,
                        tarefas_arquivos={arq: arq for arq in arquivos_alvo},
                        modelos=nomes_modelos,
                        invocar_fn=lambda modelo, arq: invocar(
                            modelo, arq, falha_anterior, anteriores),
                        orcamento=orcamento, max_arquivos_paralelos=4))
        persistir_no_ponto(porteiro_inc)
        return porteiro_inc, rel, evento

    def juncao(porteiro_inc, rel, evento):
        if teto_estourado:
            raise ErroGovernanta("parada declarada no teto de custo: %s"
                                 % teto_estourado["motivo"])
        if not rel["fechada"]:
            motivos = "; ".join("%s: %s" % kv for kv in rel["falhas"].items())
            if rel["corte_por_orcamento"]:
                motivos = ("corte por orcamento de tempo; " + motivos).strip()
            return None, ("construcao rapida nao fechou: %s; pendentes: %s"
                          % (motivos or "sem falha nomeada",
                             ", ".join(rel["pendentes_apos_execucao"])))
        mapa = {arq: (porteiro_inc.dir_saida / arq).read_text(encoding="utf-8")
                for arq in arquivos_alvo}
        validar_caminhos(list(mapa))
        _conferir_segredos(dict(mapa))
        aplicar_arquivos(mapa, raiz=raiz)
        ok, saida = medir("testes:juncao", lambda:
                          _conferir_construcao(plano, raiz, executar))
        if not ok:
            desfazer_arquivos(mapa, raiz=raiz, executar=executar)
            return None, saida
        return (mapa, saida, evento), ""

    porteiro_inc, rel, evento = passada("")
    fechado, falha = juncao(porteiro_inc, rel, evento)
    if fechado is None and rel["fechada"]:
        # juncao reprovada: uma passada de reparo com a falha no contexto
        porteiro_inc, rel, evento = passada("-reparo", falha_anterior=falha)
        fechado, falha = juncao(porteiro_inc, rel, evento)
    if fechado is None:
        return {}, {"construido": [],
                    "testes": "construcao rapida reprovada",
                    "custo_medido": medidor.resumo()},             None, False, "construcao rapida reprovada: " + falha[-1500:]
    mapa, saida, evento = fechado
    construído = []
    for arq in mapa:
        parcial = resultados_modelo.get(arq, {}).get("resultado", {})
        construído.extend(parcial.get("construido", []))
    resultado = {"construido": construído,
                 "testes": "juncao conferida, construcao rapida em %.3fs"
                           % rel["duracao_s"],
                 "custo_medido": medidor.resumo(),
                 "construcao_rapida": {
                     "duracao_s": rel["duracao_s"],
                     "pulados_por_checkpoint": rel["pulados_por_checkpoint"],
                     "gravados_agora": rel["gravados_agora"],
                     "evento_fechamento": evento.get("disparo")}}
    modelo = next(iter(resultados_modelo.values()), {}).get("modelo")
    shutil.rmtree(porteiro_inc.dir_saida, ignore_errors=True)
    if ponto is not None:
        with trava:
            ponto.dados["rapido"] = {}
            ponto.gravar()
    return mapa, resultado, modelo, True, saida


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


class RecusaPacote(ErroGovernanta):
    """Recusa nomeada da tradução do pacote: carrega o nome da recusa e o
    detalhe nomeia o campo do pacote que a causou (E51)."""

    def __init__(self, recusa, detalhe):
        super().__init__(detalhe)
        self.recusa = recusa


CAMPOS_PACOTE_CONHECIDOS = frozenset({"tarefa", "dados", "instrucoes"})
CAMPOS_DADOS_CONHECIDOS = frozenset({
    "escapes", "escapes_a_provar", "escopo_positivo", "plano",
    "por_que_mudou", "pre_condicao_do_dono", "referencias",
    "tambem_do_dono", "teto_tokens", "teto_custo_usd"})
CAMPOS_PLANO_CONHECIDOS = frozenset({
    "tarefas", "invariantes", "limites", "arquivo_testes",
    "testes_aceitacao"})
CAMPOS_ESCOPO_PACOTE = frozenset({"arquivos", "criterio_aceitacao", "nota"})
CAMPOS_TAREFA_CONHECIDOS = frozenset({
    "id", "descricao", "arquivos", "simbolos", "fichas", "depende_de"})
# Renomeação executora -> governanta: evidência antiga cita o arquivo pelo
# nome antigo; o símbolo real mora no nome novo.
ARQUIVOS_RENOMEADOS = {"prototipo/executora_github.py":  # executora -> governanta
                       "prototipo/governanta_github.py"}


def _recusar_campos_desconhecidos(campos, conhecidos, prefixo):
    desconhecidos = sorted(set(campos) - conhecidos)
    if desconhecidos:
        raise RecusaPacote(
            "campo_desconhecido",
            "campo desconhecido no pacote: %s"
            % ", ".join("%s.%s" % (prefixo, c) for c in desconhecidos))


def escopo_do_pacote(pacote):
    """E52: escopo positivo declarado em dados.escopo_positivo do pacote.
    Devolve o escopo validado, ou None sem declaração. Campo desconhecido
    ou escopo malformado recusa nomeando o campo (E51)."""
    if not isinstance(pacote, dict):
        return None
    dados = pacote.get("dados") if isinstance(pacote.get("dados"), dict) else {}
    bruto = dados.get("escopo_positivo")
    if bruto is None:
        return None
    if not isinstance(bruto, dict):
        raise RecusaPacote(
            "pacote_invalido",
            "dados.escopo_positivo deve ser objeto com arquivos e "
            "criterio_aceitacao")
    _recusar_campos_desconhecidos(bruto, CAMPOS_ESCOPO_PACOTE,
                                  "dados.escopo_positivo")
    modulo = _carregar("_escopo_pacote", "escopo_positivo.py")
    try:
        return modulo.validar_escopo(
            {"arquivos": bruto.get("arquivos"),
             "criterio_aceitacao": bruto.get("criterio_aceitacao")})
    except modulo.EscopoErro as exc:
        raise RecusaPacote("pacote_invalido",
                           "dados.escopo_positivo inválido: %s" % exc)


def _escapes_do_pacote(dados):
    """Escapes do pacote: dados.escapes e dados.escapes_a_provar (formato do
    pacote 021) são a mesma declaração; os dois se fundem, com dados.escapes
    vencendo em id repetido. Campo presente sem ser objeto recusa nomeando."""
    escapes = {}
    for campo in ("escapes_a_provar", "escapes"):
        bruto = dados.get(campo)
        if bruto is None:
            continue
        if not isinstance(bruto, dict):
            raise RecusaPacote(
                "pacote_invalido",
                "dados.%s deve ser objeto de escapes por id" % campo)
        escapes.update(bruto)
    return escapes


def pacote_de_engenharia(pacote):
    """Traduz o pacote da rodada para o pacote da Engenharia. Fugas são os
    escapes (dados.escapes ou dados.escapes_a_provar); com
    dados.escopo_positivo, os arquivos da tarefa são os do escopo do
    pacote e o escopo viaja para o plano como teto da escrita (E52);
    sem escopo, arquivos e símbolos vêm das evidências citadas, ou do
    campo dados.plano quando o pacote o declara. Campo desconhecido do
    pacote recusa nomeando o campo, nunca vira pacote_sem_tarefa (E51)."""
    if not isinstance(pacote, dict):
        raise RecusaPacote("pacote_invalido", "pacote deve ser objeto")
    _recusar_campos_desconhecidos(pacote, CAMPOS_PACOTE_CONHECIDOS, "pacote")
    dados = pacote.get("dados") if isinstance(pacote.get("dados"), dict) else {}
    _recusar_campos_desconhecidos(dados, CAMPOS_DADOS_CONHECIDOS, "dados")
    declarado = dados.get("plano") if isinstance(dados.get("plano"), dict) else {}
    if dados.get("plano") is not None and not isinstance(dados.get("plano"), dict):
        raise RecusaPacote("pacote_invalido", "dados.plano deve ser objeto")
    _recusar_campos_desconhecidos(declarado, CAMPOS_PLANO_CONHECIDOS,
                                  "dados.plano")
    escapes = _escapes_do_pacote(dados)
    escopo = escopo_do_pacote(pacote)
    tarefa = str(pacote.get("tarefa", ""))
    texto = json.dumps(escapes, ensure_ascii=False)
    arquivos_citados = sorted({
        ARQUIVOS_RENOMEADOS.get(a, a)
        for a in re.findall(r"[\w./-]+/[\w.-]+\.py", texto)
        if not a.startswith("/") and "//" not in a
        and not a.startswith("./")})
    simbolos = sorted({"%s::%s" % (ARQUIVOS_RENOMEADOS.get(arq, arq), sim)
                       for arq, sim in re.findall(
                           r"([\w./-]+\.py)::(\w+)", texto)})
    # E52: com escopo do pacote, a tarefa escreve só os arquivos do escopo;
    # arquivo citado como evidência não vira permissão de escrita.
    arquivos = list(escopo["arquivos"]) if escopo else arquivos_citados
    slug = re.sub(r"\W+", "_", tarefa).strip("_") or "rodada"
    instrucoes = pacote.get("instrucoes")
    if isinstance(instrucoes, list):
        instrucoes = "\n".join(str(i) for i in instrucoes)
    problema = (instrucoes if isinstance(instrucoes, str) and instrucoes.strip()
                else tarefa)
    tarefas = declarado.get("tarefas")
    if tarefas is not None:
        # E57: campo desconhecido dentro de dados.plano.tarefas recusa
        # nomeando o campo, nunca some em silêncio (regra 29).
        if not isinstance(tarefas, list):
            raise RecusaPacote("pacote_invalido",
                               "dados.plano.tarefas deve ser lista")
        for tarefa_declarada in tarefas:
            if not isinstance(tarefa_declarada, dict):
                raise RecusaPacote(
                    "pacote_invalido",
                    "dados.plano.tarefas deve conter objetos")
            _recusar_campos_desconhecidos(
                tarefa_declarada, CAMPOS_TAREFA_CONHECIDOS,
                "dados.plano.tarefas")
    if tarefas is None:
        tarefas = ([{"id": "t1", "descricao": problema[:300] or tarefa,
                     "arquivos": arquivos, "simbolos": simbolos}]
                   if arquivos else [])
    arquivo_testes = declarado.get("arquivo_testes")
    if not arquivo_testes:
        # com escopo do pacote, o arquivo de aceitação nasce dentro do
        # escopo: o primeiro arquivo declarado pelo pacote
        arquivo_testes = (escopo["arquivos"][0] if escopo
                          else "testes/test_aceitacao_%s.py" % slug)
    saida = {"id": slug, "tipo": "correcao" if escapes else "construcao",
             "problema": problema, "tarefas": tarefas,
             "fugas": [{"id": k, "descricao": str(v)[:300]}
                       for k, v in escapes.items()],
             "invariantes": declarado.get("invariantes") or [
                 "o resultado declara só o que existe, com evidência",
                 "nunca altera fluxos nem kernel/porteiro.py"],
             "limites": declarado.get("limites") or [],
             "arquivo_testes": arquivo_testes,
             "escopo_positivo": escopo}
    if declarado.get("testes_aceitacao") is not None:
        saida["testes_aceitacao"] = declarado["testes_aceitacao"]
    return saida


def simbolos_reais(raiz=RAIZ):
    """Símbolos que existem na árvore: funções, classes e métodos citados
    por nome (arquivo::nome). Método citado como evidência é símbolo real;
    nome que não existe em nenhum arquivo continua recusado."""
    reais = []
    for pasta in ("prototipo", "kernel"):
        for arquivo in sorted((raiz / pasta).glob("*.py")):
            try:
                arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
            except (SyntaxError, ValueError, OSError):
                continue
            nomes = []
            for no in ast.walk(arvore):
                if isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef,
                                   ast.ClassDef)) and no.name not in nomes:
                    nomes.append(no.name)
            reais.extend("%s/%s::%s" % (pasta, arquivo.name, nome)
                         for nome in nomes)
    return reais


def fichas_da_biblioteca(problema, raiz=RAIZ):
    """Fichas devolvidas pela ponte. Índice ausente ou fora do formato
    não inventa ficha: devolve lista vazia e o plano marca a lacuna."""
    try:
        ponte = _carregar("_ponte", "biblioteca_ponte.py")
        indice = ponte.carregar_indice(raiz / "prototipo/dados/fichas.json")
        acertos = _acertos_por_ficha(raiz)
        for ficha in indice:
            ficha["usos_provados"] += acertos.get(ficha["id"], 0)
        # uma palavra em comum nao e assunto em comum
        return [c["ficha"] for c in ponte.buscar_por_problema(indice, problema, 50)
                if c["encontros"] >= 2][:3]
    except Exception as exc:  # índice inutilizável: vira lacuna, nunca ficha inventada
        print("[BIBLIOTECA] sem fichas: %s: %s" % (type(exc).__name__, exc))
        return []


def _acertos_por_ficha(raiz):
    """Devolucoes com resultado funcionou: e o uso provado que ordena a busca."""
    try:
        historico = json.loads((raiz / ARQUIVO_EMPRESTIMOS).read_text(encoding="utf-8"))["historico"]
    except (OSError, ValueError, KeyError, TypeError):
        return {}
    acertos = {}
    for e in historico:
        if e.get("resultado") == "funcionou":
            acertos[e["ficha_id"]] = acertos.get(e["ficha_id"], 0) + 1
    return acertos


def _texto_das_fichas(plano, raiz):
    """A ficha so ajuda se quem constroi a le: titulo e licao entram no pedido."""
    if not plano.get("fichas"):
        return ""
    try:
        indice = _carregar("_ponte", "biblioteca_ponte.py").carregar_indice(
            raiz / "prototipo/dados/fichas.json")
    except Exception:
        return ""
    linhas = ["%s, %s: %s" % (f["id"], f.get("titulo", ""), f["licao"])
              for f in indice if f["id"] in plano["fichas"] and f.get("licao")]
    if not linhas:
        return ""
    return ("\n\nFICHAS DA BIBLIOTECA (o que rodadas anteriores provaram; siga):\n"
            + "\n".join(linhas))[:2500]


def planejar(pacote, raiz=RAIZ):
    """Monta e confere o plano. Devolve (plano, recusas); plano é None
    quando a montagem recusa. Plano com recusas não constrói."""
    eng = _carregar("_plano", "engenharia_plano.py")
    try:
        pacote_eng = pacote_de_engenharia(pacote)
    except RecusaPacote as exc:
        return None, [{"recusa": exc.recusa, "detalhe": str(exc)}]
    fichas = fichas_da_biblioteca(pacote_eng["problema"], raiz=raiz)
    reais = simbolos_reais(raiz=raiz)
    escopo_mod = eng._escopo()
    try:
        plano = eng.montar_plano(pacote_eng, fichas, reais)
        recusas = eng.conferir_plano(plano, fichas, reais)
    except eng.PlanoErro as exc:
        nome = NOMES_RECUSA.get(type(exc).__name__, type(exc).__name__.lower())
        return None, [{"recusa": nome, "detalhe": str(exc)}]
    except escopo_mod.EscopoErro as exc:
        # E56: caminho do plano fora do formato (./, //, .. ou absoluto)
        # vira recusa nomeada, nunca exceção crua para quem chamou.
        return None, [{"recusa": "caminho_fora_do_formato",
                       "detalhe": "%s: %s" % (type(exc).__name__, exc)}]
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
    # o orcamento e os emprestimos ja entraram no registro do Porteiro: descartar aqui faria a
    # prova de zero cartao reprovar toda construcao reprovada
    manter = {recente, REGISTRO, ARQUIVO_ORCAMENTO, ARQUIVO_EMPRESTIMOS}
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


def falta_de_provedor(modelo, ok, saida, tentativas):
    """Construcao que parou porque nenhum modelo respondeu nao e reprovacao: na
    primeira vez vira tentativa interrompida, com o ponto salvo, e a vigia tenta
    de novo. Gravar resultado gastaria um julgamento e um ataque sem codigo novo.
    Na segunda vez grava o resultado, para o ciclo nunca repetir sem fim."""
    return (not ok and modelo is None and tentativas < 2
            and "Nenhum modelo saudavel respondeu" in (saida or ""))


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
    medidor = _carregar("_custo_medido", "custo_medido.py").MedidorCustoRodada(
        rodada_id=tarefa,
        teto_fichas=(pacote.get("dados") or {}).get("teto_tokens"),
        teto_custo_usd=(pacote.get("dados") or {}).get("teto_custo_usd"))
    livro = _carregar("_cota", "cota_modelos.py").LivroDeCota()
    inicio = time.monotonic()
    ponto = _carregar("_ponto", "ponto_de_salvamento.py").Ponto(RAIZ, tarefa)
    ponto.abrir_tentativa(os.environ.get("GITHUB_RUN_ID", ""))
    arquivos, resultado, modelo, ok, saida = construir(
        pacote, estado, desenho, plano=plano, medicao=medicao, ponto=ponto,
        medidor=medidor, livro=livro, usar_paralelo=True)
    if falta_de_provedor(modelo, ok, saida, len(ponto.dados["tentativas"])):
        raise ErroGovernanta("falta de provedor, tentativa guardada no ponto: "
                             + saida[-400:])
    resultado = dict(resultado)
    resultado["plano"] = resumo_do_plano(plano, [])
    resultado["orcamento"] = declarar_orcamento(
        medicao, time.monotonic() - inicio, medidor=medidor)
    devolver_do_plano(registro, plano, tarefa, ok)
    if not ok:
        # impedimento: testes reprovados gravam só o registro da falha
        desfazer_arquivos(arquivos)
        arquivos = {}
    ponto.concluir()
    resultado["tempo_por_etapa"] = [t["etapas"] for t in ponto.dados["tentativas"]]
    resultado["alertas_de_medicao"] = ponto.dados["alertas"]
    # Registro da prova de zero cartão: o orçamento é escrita do ciclo e
    # entra no registro do Porteiro junto do resultado; escrever antes de
    # registrar, nunca depois sem entrada correspondente.
    escrever_orcamento(resultado["orcamento"])
    escritos = dict(arquivos, **{
        ponto.caminho.relative_to(RAIZ).as_posix(): "",
        ARQUIVO_ORCAMENTO: ""})
    if registro is not None:
        escritos[ARQUIVO_EMPRESTIMOS] = ""
    gravar_resultado_e_registrar(tarefa, escritos, resultado, modelo,
                                 ok, saida)
    print("construção gravada; testes_ok=%s modelo=%s" % (ok, modelo))
    return 0


def executar_e_sair(funcao):
    """Encerra o processo assim que o trabalho acaba. A saida comum do Python
    espera as chamadas de modelo que perderam a corrida: o resultado ficava
    pronto e o fluxo seguia preso (13 minutos na 025, 22 na 026)."""
    try:
        codigo = int(funcao() or 0)
    except SystemExit as exc:
        codigo = exc.code if isinstance(exc.code, int) else int(exc.code is not None)
    except BaseException:
        import traceback
        traceback.print_exc()
        codigo = 1
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(codigo)


if __name__ == "__main__":
    executar_e_sair(main)
