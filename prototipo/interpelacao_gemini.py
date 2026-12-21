#!/usr/bin/env python3
"""Interpelacao do Gemini no ciclo FUSION.

Papel do Gemini: interpelador. Ele le o resultado mais recente da
Muse, o estado e o desenho, e grava perguntas e objecoes que o
Claude deve enfrentar no ataque. O Gemini nao aprova nada e nao
constroi: ele interpela.

A chave vem da variavel de ambiente GEMINI_API_KEY, guardada como
segredo do repositorio pelo dono. Sem chave, o script para com
erro declarado e nao chama nada. Modelo da faixa gratuita.

Correcao de 18/12/2026: falha da chamada nao derruba mais o
ciclo em silencio. Erro passageiro (429, 500, 503) tenta de
novo uma vez. Falha final grava arquivo de ausencia declarada
com o codigo e a mensagem do erro, sem nenhum valor de chave,
e o Claude ataca sabendo que o Gemini nao interpelou. O
resultado interpelado e o de gravacao mais recente, nao o
ultimo nome em ordem alfabetica.

Correcao da rodada 004 (escapes E1, E3 e E4): modelo listado
pela conta mas recusado na chamada (404 ou recusa por modelo
indisponivel) nao encerra a tentativa: o script monta a lista
de candidatos (preferencias presentes na conta, depois os
modelos flash restantes) e tenta cada um na chamada real. A
ausencia declarada so sai depois de esgotar a lista, citando
todos os modelos tentados e o erro de cada um. Qualquer falha
da chamada (rede, conexao cortada, resposta invalida, conta
sem modelo utilizavel) vira ausencia declarada: o script nao
sai com excecao nao tratada por causa do Gemini. O instante
de gravacao e comparado como data e hora com fuso, com
desempate pelo numero da rodada.

Correcao da rodada 005 (escapes E5 e E6, endurecimentos O1b e
H3): nenhuma excecao nascida dentro de um tratamento de erro
escapa da cadeia de candidatos: a leitura do corpo do erro
HTTP tem tratamento proprio e, se falhar, a cadeia segue o
fluxo normal. A forma de toda resposta e validada antes do
uso: resposta que nao e objeto, candidates, content ou parts
de tipo errado e texto que nao e texto contam como falha
daquele candidato e a cadeia passa ao proximo; so a lista
esgotada grava ausencia. Resposta com sucesso mas sem texto
tambem passa ao proximo candidato; bloqueio do pedido
inteiro encerra a lista cedo, declarado no motivo. Todo texto
de erro que entra em arquivo versionavel ou em linha impressa
passa por redacao: o valor da chave e qualquer trecho de
chave em endereco sao trocados por [chave-omitida].

Correcao da rodada 006 (escapes E7 e E8): texto que vem de
fora e normalizado antes de imprimir ou gravar: substituto
isolado (\\ud800 em JSON valido) e caractere nao gravavel em
utf-8 viram U+FFFD, para o print dentro do tratamento de
erro e a gravacao final nao levantarem UnicodeEncodeError.
Todo o corpo dos tratamentos de erro de chamar_gemini e
caminho de falha: imprimir nunca levanta e, se uma excecao
ainda nascer dentro de um tratamento, ela conta como falha
daquele candidato e a cadeia segue para o proximo. A
gravacao final entra no try da chamada principal e grava
por arquivo temporario movido de uma vez: o arquivo de
interpelacao nunca fica pela metade, e falha na gravacao
final vira ausencia declarada.
"""
import glob
import http.client
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

MODELOS_PREFERIDOS = (
    "gemini-2.5-flash",
    "gemini-flash-latest",
    "gemini-2.0-flash",
    "gemini-2.5-flash-lite",
    "gemini-3.5-flash-lite",
)
BASE = "https://generativelanguage.googleapis.com/v1beta"
MODELO = MODELOS_PREFERIDOS[0]
ESPERA_REPETICAO_SEGUNDOS = 20
CODIGOS_PASSAGEIROS = (429, 500, 503)


def _gravavel(caractere):
    try:
        caractere.encode("utf-8")
        return True
    except UnicodeEncodeError:
        return False


def normalizar_texto(texto):
    """Texto gravavel em utf-8: substituto isolado vira U+FFFD.

    Texto que vem de fora (corpo de erro, texto da resposta,
    motivo de ausencia) pode trazer substituto isolado
    (\\ud800 em JSON valido), que o utf-8 estrito recusa ao
    imprimir ou gravar. Normalizar antes de imprimir ou
    gravar impede que a falha nasca dentro do tratamento de
    erro ou na gravacao final (escape E7).
    """
    resultado = str(texto)
    try:
        resultado.encode("utf-8")
        return resultado
    except UnicodeEncodeError:
        return "".join(
            caractere if _gravavel(caractere) else "\ufffd"
            for caractere in resultado
        )


def imprimir_seguro(linha):
    """Imprime linha normalizada; imprimir nunca levanta (E7)."""
    try:
        print(normalizar_texto(linha))
    except Exception:
        pass


def redigir_chave(texto, chave=None):
    """Troca o valor da chave por [chave-omitida] em texto de erro.

    Vale para o valor conhecido da chave (argumento ou variavel
    de ambiente) e para qualquer trecho de chave em endereco,
    no formato de parametro de consulta ou de cabecalho. O
    texto sai normalizado: substituto isolado vira U+FFFD
    antes de qualquer impressao ou gravacao (escape E7).
    """
    resultado = normalizar_texto(texto)
    valor = chave if chave is not None else os.environ.get("GEMINI_API_KEY", "")
    if valor:
        resultado = resultado.replace(valor, "[chave-omitida]")
    resultado = re.sub(
        r"([?&]key=)[^&\s\"'<>]+", r"\1[chave-omitida]", resultado
    )
    resultado = re.sub(
        r"(x-goog-api-key\s*[:=]\s*)[^\s\"'<>]+",
        r"\1[chave-omitida]",
        resultado,
        flags=re.IGNORECASE,
    )
    return resultado


class FalhaGemini(Exception):
    """Lista de candidatos esgotada: guarda modelo e erro de cada um."""

    def __init__(self, tentativas):
        self.tentativas = [
            (modelo, redigir_chave(erro)) for modelo, erro in tentativas
        ]
        detalhes = "; ".join(
            f"{modelo}: {erro}" for modelo, erro in self.tentativas
        )
        super().__init__(
            f"nenhum modelo candidato respondeu; tentados: {detalhes}"
        )


def modelos_disponiveis(chave):
    """Modelos da conta que aceitam generateContent."""
    pedido = urllib.request.Request(
        BASE + "/models",
        headers={"x-goog-api-key": chave},
        method="GET",
    )
    with urllib.request.urlopen(pedido, timeout=60) as resposta:
        dados = json.loads(resposta.read().decode("utf-8"))
    if not isinstance(dados, dict):
        raise ValueError(
            "resposta da lista de modelos com forma invalida: "
            f"esperado objeto, veio {type(dados).__name__}"
        )
    lista = dados.get("models", [])
    if not isinstance(lista, list):
        raise ValueError(
            "resposta da lista de modelos com forma invalida: "
            f"models nao e lista, veio {type(lista).__name__}"
        )
    disponiveis = {}
    for modelo in lista:
        if not isinstance(modelo, dict):
            raise ValueError(
                "resposta da lista de modelos com forma invalida: "
                f"item nao e objeto, veio {type(modelo).__name__}"
            )
        nome_bruto = modelo.get("name", "")
        metodos = modelo.get("supportedGenerationMethods", [])
        if not isinstance(nome_bruto, str) or not isinstance(metodos, list):
            raise ValueError(
                "resposta da lista de modelos com forma invalida: "
                "name ou supportedGenerationMethods de tipo errado"
            )
        nome = nome_bruto.replace("models/", "")
        if "generateContent" in metodos:
            disponiveis[nome] = True
    return disponiveis


def candidatos_modelos(chave):
    """Lista ordenada de modelos a tentar na chamada real.

    Primeiro as preferencias presentes na conta, na ordem das
    preferencias; depois os modelos flash restantes, em ordem
    alfabetica. Modelo listado nao garante chamada aceita
    (licao da rodada 004): quem decide e a chamada real.
    """
    disponiveis = modelos_disponiveis(chave)
    candidatos = [
        preferido
        for preferido in MODELOS_PREFERIDOS
        if preferido in disponiveis
    ]
    for nome in sorted(disponiveis):
        if "flash" in nome and nome not in candidatos:
            candidatos.append(nome)
    if not candidatos:
        raise RuntimeError(
            "nenhum modelo com generateContent na conta; "
            f"disponiveis: {sorted(disponiveis)[:10]}"
        )
    return candidatos


def escolher_modelo(chave):
    """Primeiro candidato da lista da conta."""
    return candidatos_modelos(chave)[0]


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def _git_do_arquivo(caminho, *argumentos):
    """Saida do git na pasta do arquivo, ou None quando o git nao responde."""
    try:
        processo = subprocess.run(
            ["git", *argumentos], cwd=os.path.dirname(os.path.abspath(caminho)),
            capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return processo.stdout.strip() if processo.returncode == 0 else None


def instante_no_historico(caminho):
    """Instante de um arquivo sem gravado_em.

    No git e sem alteracao local: o do ultimo commit que o gravou. A data em
    disco de uma copia recem-baixada e a hora do download, e faria resultado
    velho vencer o mais novo. Fora do git (ou alterado e ainda nao gravado):
    a data em disco. Clone raso nao tem historico que preste: menor instante.
    """
    minimo = datetime.min.replace(tzinfo=timezone.utc)
    nome = os.path.basename(caminho)
    if _git_do_arquivo(caminho, "status", "--porcelain", "--ignored", "--", nome) == "":
        data = _git_do_arquivo(caminho, "log", "-1", "--format=%cI", "--", nome)
        if data:
            if _git_do_arquivo(caminho, "rev-parse", "--is-shallow-repository") != "false":
                return minimo
            return datetime.fromisoformat(data.replace("Z", "+00:00"))
    try:
        return datetime.fromtimestamp(os.path.getmtime(caminho), tz=timezone.utc)
    except OSError:
        return minimo


def instante_gravado(caminho):
    """Instante de gravacao como data e hora com fuso.

    Sem instante valido, vale o historico (instante_no_historico):
    resultado antigo sem o campo nao perde para instante
    autodeclarado de arquivo mais velho (escape E50) nem vence o
    mais novo so por ter sido baixado agora. O desempate final
    continua no numero da rodada. Arquivo com forma que nao e
    objeto conta como sem instante valido.
    """
    invalido = datetime.min.replace(tzinfo=timezone.utc)
    try:
        dados = json.loads(ler(caminho))
    except (OSError, ValueError):
        return invalido
    if not isinstance(dados, dict):
        return invalido
    for campo in ("gravado_em", "registrado_em", "recorded_at"):
        valor = dados.get(campo)
        if isinstance(valor, str) and valor:
            try:
                instante = datetime.fromisoformat(
                    valor.replace("Z", "+00:00")
                )
            except ValueError:
                return instante_no_historico(caminho)
            if instante.tzinfo is None:
                instante = instante.replace(tzinfo=timezone.utc)
            return instante
    return instante_no_historico(caminho)


def numero_da_rodada(caminho):
    achado = re.search(r"rodada-(\d+)", caminho)
    return int(achado.group(1)) if achado else 0


def numero_do_resultado(caminho):
    """Numero da rodada para desempatar (E50): o do nome do arquivo; sem ele, o da
    tarefa gravada no resultado (rodada-NNN). Sem numero nenhum, zero."""
    numero = numero_da_rodada(caminho)
    if numero:
        return numero
    try:
        dados = json.loads(ler(caminho))
    except (OSError, ValueError):
        return 0
    if isinstance(dados, dict):
        achado = re.search(r"rodada-(\d+)", str(dados.get("tarefa", "")))
        if achado:
            return int(achado.group(1))
    return 0


def resultado_mais_recente():
    resultados = sorted(
        caminho
        for prefixo in ("resultado-governanta-", "resultado-muse-")
        for caminho in glob.glob("prototipo/rodadas/" + prefixo + "*.json"))
    if not resultados:
        return None
    return max(
        resultados,
        key=lambda caminho: (
            instante_gravado(caminho), numero_do_resultado(caminho), caminho),
    )


def numero_da_interpelacao(estado):
    try:
        dados = json.loads(estado)
    except ValueError:
        return 1
    if not isinstance(dados, dict):
        return 1
    try:
        return int(dados.get("rodadas", 0)) + 1
    except (TypeError, ValueError):
        return 1


def gravar_texto_atomico(destino, conteudo):
    """Grava texto inteiro de uma vez: temporario e depois mover.

    O arquivo de destino nunca fica pela metade: a escrita vai
    para arquivo temporario na mesma pasta e so entao move por
    cima do destino. Falha na escrita apaga o temporario e
    levanta, para quem chamou declarar a ausencia (escape E7).
    """
    conteudo = normalizar_texto(conteudo)
    pasta = os.path.dirname(destino) or "."
    temporario = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=pasta, delete=False
        ) as f:
            temporario = f.name
            f.write(conteudo)
        os.replace(temporario, destino)
    except BaseException:
        if temporario and os.path.exists(temporario):
            os.remove(temporario)
        raise


def gravar_ausencia_declarada(numero, motivo):
    motivo = normalizar_texto(redigir_chave(motivo))
    destino = f"prototipo/rodadas/interpelacao-gemini-{numero:03d}.md"
    conteudo = (
        "# Interpelacao do Gemini\n\n"
        "Ausencia declarada: o Gemini nao interpelou nesta rodada.\n\n"
        f"Motivo: {motivo}\n\n"
        "O Claude deve atacar sem as objecoes do Gemini nesta "
        "rodada e registrar esta ausencia no arquivo da rodada "
        "e no registro de disputas.\n"
    )
    gravar_texto_atomico(destino, conteudo)
    imprimir_seguro(f"ausencia declarada gravada em {destino}: {motivo}")
    return destino


def mensagem_do_erro(corpo):
    try:
        dados = json.loads(corpo)
        if isinstance(dados, dict):
            erro = dados.get("error", {})
            if isinstance(erro, dict):
                mensagem = erro.get("message", "")
                estado = erro.get("status", "")
                if isinstance(mensagem, str) and mensagem:
                    texto_estado = estado if isinstance(estado, str) else ""
                    return redigir_chave(f"{texto_estado} {mensagem}".strip())
    except (ValueError, AttributeError, TypeError):
        pass
    return redigir_chave(corpo.strip()[:300])


def modelo_indisponivel(erro, detalhe):
    """Recusa por modelo indisponivel: passa ao proximo candidato."""
    if erro.code == 404:
        return True
    texto = detalhe.lower()
    return (
        "not_found" in texto
        or "no longer available" in texto
        or "not available" in texto
        or "not found" in texto
    )


def detalhe_do_erro_http(erro):
    """Detalhe do corpo do erro HTTP, sem deixar a leitura escapar.

    Se a leitura do corpo falhar dentro do tratamento do erro,
    devolve o texto do erro sem corpo e a cadeia segue o fluxo
    normal: nenhuma excecao nascida dentro de um tratamento de
    erro pode escapar da cadeia de candidatos (escape E5).
    """
    try:
        corpo = erro.read().decode("utf-8", "replace")
    except Exception as falha:
        return redigir_chave(
            f"corpo do erro nao pode ser lido ({type(falha).__name__}: {falha})"
        )
    return normalizar_texto(mensagem_do_erro(corpo))


def chamar_modelo(chave, modelo, corpo):
    pedido = urllib.request.Request(
        f"{BASE}/models/{modelo}:generateContent",
        data=corpo,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": chave,
        },
        method="POST",
    )
    with urllib.request.urlopen(pedido, timeout=120) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


def bloqueio_do_prompt(dados):
    """Motivo de bloqueio do pedido inteiro, ou None."""
    if not isinstance(dados, dict):
        return None
    retorno = dados.get("promptFeedback")
    if isinstance(retorno, dict):
        motivo = retorno.get("blockReason")
        if isinstance(motivo, str) and motivo:
            return motivo
    return None


def texto_da_resposta(dados):
    """Texto da resposta, com a forma validada antes de cada uso.

    Resposta que nao e objeto, candidates, content ou parts de
    tipo errado e texto que nao e texto levantam ValueError:
    contam como falha daquele candidato (escape E6).
    """
    if not isinstance(dados, dict):
        raise ValueError(
            "resposta com forma invalida: esperado objeto, "
            f"veio {type(dados).__name__}"
        )
    candidatos = dados.get("candidates")
    if candidatos is not None and not isinstance(candidatos, list):
        raise ValueError(
            "resposta com forma invalida: candidates nao e lista, "
            f"veio {type(candidatos).__name__}"
        )
    if not candidatos:
        motivo = bloqueio_do_prompt(dados) or "resposta sem candidatos"
        raise ValueError(f"Gemini nao devolveu texto: {motivo}")
    primeiro = candidatos[0]
    if not isinstance(primeiro, dict):
        raise ValueError(
            "resposta com forma invalida: candidato nao e objeto, "
            f"veio {type(primeiro).__name__}"
        )
    conteudo = primeiro.get("content")
    if not isinstance(conteudo, dict):
        raise ValueError(
            "resposta com forma invalida: content nao e objeto, "
            f"veio {type(conteudo).__name__}"
        )
    partes = conteudo.get("parts")
    if not isinstance(partes, list):
        raise ValueError(
            "resposta com forma invalida: parts nao e lista, "
            f"veio {type(partes).__name__}"
        )
    textos = []
    for parte in partes:
        if not isinstance(parte, dict):
            raise ValueError(
                "resposta com forma invalida: parte nao e objeto, "
                f"veio {type(parte).__name__}"
            )
        texto_parte = parte.get("text", "")
        if not isinstance(texto_parte, str):
            raise ValueError(
                "resposta com forma invalida: text nao e texto, "
                f"veio {type(texto_parte).__name__}"
            )
        textos.append(texto_parte)
    texto = normalizar_texto("".join(textos).strip())
    if not texto.replace("\ufffd", "").strip():
        raise ValueError("Gemini devolveu resposta vazia")
    return texto


def chamar_gemini(chave, prompt):
    """Tenta cada candidato na chamada real, na ordem da lista.

    Modelo recusado (404 ou indisponivel) passa ao proximo.
    Erro passageiro tenta de novo uma vez no mesmo modelo.
    Resposta de forma invalida ou com sucesso mas sem texto
    conta como falha daquele candidato e passa ao proximo;
    bloqueio do pedido inteiro encerra a lista cedo, declarado
    no motivo. Esgotada a lista, levanta FalhaGemini com o
    modelo e o erro de cada tentativa, sem nenhum valor de
    chave. Todo o corpo de cada tratamento de erro e caminho
    de falha: imprimir nunca levanta e, se uma excecao ainda
    nascer dentro de um tratamento, ela conta como falha
    daquele candidato e a cadeia segue para o proximo
    (escape E7).
    """
    corpo = json.dumps(
        {"contents": [{"parts": [{"text": prompt}]}]}
    ).encode("utf-8")
    global MODELO
    tentativas = []
    for modelo in candidatos_modelos(chave):
        imprimir_seguro(f"tentando modelo candidato: {modelo}")
        for tentativa in (1, 2):
            dados = None
            try:
                dados = chamar_modelo(chave, modelo, corpo)
                texto_da_resposta(dados)
                MODELO = modelo
                imprimir_seguro(f"modelo que respondeu: {MODELO}")
                return dados
            except urllib.error.HTTPError as erro:
                try:
                    detalhe = detalhe_do_erro_http(erro)
                    imprimir_seguro(
                        redigir_chave(
                            f"{modelo}, tentativa {tentativa}: erro {erro.code}: {detalhe}",
                            chave,
                        )
                    )
                    if erro.code in CODIGOS_PASSAGEIROS and tentativa == 1:
                        time.sleep(ESPERA_REPETICAO_SEGUNDOS)
                        continue
                    if modelo_indisponivel(erro, detalhe):
                        imprimir_seguro(
                            f"{modelo} indisponivel; passando ao proximo candidato"
                        )
                    tentativas.append(
                        (modelo, f"erro {erro.code}: {detalhe}")
                    )
                except Exception as falha_no_tratamento:
                    tentativas.append(
                        (
                            modelo,
                            "falha no tratamento do erro: "
                            + redigir_chave(str(falha_no_tratamento), chave),
                        )
                    )
                break
            except ValueError as erro:
                try:
                    motivo = redigir_chave(str(erro), chave)
                    imprimir_seguro(
                        f"{modelo}, tentativa {tentativa}: resposta sem texto utilizavel: {motivo}"
                    )
                    bloqueio = bloqueio_do_prompt(dados)
                    if bloqueio:
                        tentativas.append(
                            (modelo, f"pedido bloqueado: {bloqueio}")
                        )
                        raise FalhaGemini(tentativas)
                    tentativas.append((modelo, f"falha: {motivo}"))
                except FalhaGemini:
                    raise
                except Exception as falha_no_tratamento:
                    tentativas.append(
                        (
                            modelo,
                            "falha no tratamento do erro: "
                            + redigir_chave(str(falha_no_tratamento), chave),
                        )
                    )
                break
            except (
                OSError,
                http.client.HTTPException,
                KeyError,
                AttributeError,
                TypeError,
            ) as erro:
                try:
                    motivo = redigir_chave(str(erro), chave)
                    imprimir_seguro(
                        f"{modelo}, tentativa {tentativa}: falha: {motivo}"
                    )
                    if tentativa == 1:
                        time.sleep(ESPERA_REPETICAO_SEGUNDOS)
                        continue
                    tentativas.append((modelo, f"falha: {motivo}"))
                except Exception as falha_no_tratamento:
                    tentativas.append(
                        (
                            modelo,
                            "falha no tratamento do erro: "
                            + redigir_chave(str(falha_no_tratamento), chave),
                        )
                    )
                break
            except Exception as erro:
                motivo = redigir_chave(
                    f"{type(erro).__name__}: {erro}", chave
                )
                imprimir_seguro(
                    f"{modelo}, tentativa {tentativa}: falha nao prevista: {motivo}"
                )
                tentativas.append((modelo, f"falha: {motivo}"))
                break
    raise FalhaGemini(tentativas)


def main():
    chave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not chave:
        imprimir_seguro("parado: GEMINI_API_KEY ausente; nenhuma chamada feita")
        return 2

    caminho_resultado = resultado_mais_recente()
    if not caminho_resultado:
        imprimir_seguro("parado: nenhum resultado da Muse para interpelar")
        return 2
    resultado = ler(caminho_resultado)
    estado = ler("prototipo/rodadas/estado.json")
    desenho = ler("FUSION-DESENHO-OFICIAL.md")[:12000]
    numero = numero_da_interpelacao(estado)

    prompt = (
        "Voce e o Gemini no FUSION, papel de interpelador. "
        "Voce nao aprova, nao constroi e nao funde nada. "
        "Sua tarefa: interpelar a construcao mais recente da Muse "
        "com perguntas duras e objecoes concretas, para o Claude "
        "enfrentar no ataque com reproducao executavel. "
        "Declare invariantes tocadas, aponte onde a prova pode ser "
        "fraca e o que uma reproducao deveria testar. "
        "Toda objecao cita evidencia no formato arquivo::simbolo#impressao "
        "(arquivo:linha aceito durante a migracao); "
        "objecao sem evidencia nao conta. Numere as objecoes. "
        "Esta e a sua analise independente: nao leia ataque de "
        "outro papel antes de gravar a sua. "
        "Responda em portugues brasileiro, direto, sem elogio.\n\n"
        "DESENHO:\n" + desenho + "\n\n"
        "ESTADO:\n" + estado + "\n\n"
        "RESULTADO DA MUSE:\n" + resultado
    )

    try:
        dados = chamar_gemini(chave, prompt)
        texto = texto_da_resposta(dados)
    except FalhaGemini as erro:
        gravar_ausencia_declarada(
            numero, f"chamada ao Gemini falhou: {erro}"
        )
        return 0
    except (
        OSError,
        http.client.HTTPException,
        ValueError,
        RuntimeError,
        KeyError,
        AttributeError,
        TypeError,
    ) as erro:
        gravar_ausencia_declarada(
            numero,
            f"chamada ao Gemini falhou: {type(erro).__name__}: {erro}",
        )
        return 0

    destino = f"prototipo/rodadas/interpelacao-gemini-{numero:03d}.md"
    conteudo = (
        "# Interpelacao do Gemini\n\n"
        f"Modelo: {MODELO} (faixa gratuita). Papel: interpelador.\n\n"
        + texto
        + "\n"
    )
    try:
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location(
            "interpelacao_sem_perda",
            os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "interpelacao_sem_perda.py"))
        _sp = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_sp)
        def _cabeca():
            try:
                return _git_do_arquivo(destino, "rev-parse", "HEAD").strip()
            except Exception:
                return ""
        def _gravar(_interp, _cab):
            gravar_texto_atomico(destino, conteudo)
            return True
        _registro = _sp.gravar_sem_perda(
            {"destino": destino}, _cabeca(), _cabeca, _gravar)
        if not _registro["gravada"]:
            raise OSError("gravacao_nao_concluida_apos_tentativas")
    except (OSError, ValueError) as erro:
        gravar_ausencia_declarada(
            numero,
            "gravacao final da interpelacao falhou: "
            f"{type(erro).__name__}: {erro}",
        )
        return 0
    imprimir_seguro(f"interpelacao gravada em {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
