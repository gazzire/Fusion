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
"""
import glob
import http.client
import json
import os
import re
import sys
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


def redigir_chave(texto, chave=None):
    """Troca o valor da chave por [chave-omitida] em texto de erro.

    Vale para o valor conhecido da chave (argumento ou variavel
    de ambiente) e para qualquer trecho de chave em endereco,
    no formato de parametro de consulta ou de cabecalho.
    """
    resultado = str(texto)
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


def instante_gravado(caminho):
    """Instante de gravacao como data e hora com fuso.

    Sem instante valido, devolve o menor instante possivel,
    para o desempate cair no numero da rodada. Arquivo com
    forma que nao e objeto conta como sem instante valido.
    """
    menor = datetime.min.replace(tzinfo=timezone.utc)
    try:
        dados = json.loads(ler(caminho))
    except (OSError, ValueError):
        return menor
    if not isinstance(dados, dict):
        return menor
    for campo in ("gravado_em", "registrado_em", "recorded_at"):
        valor = dados.get(campo)
        if isinstance(valor, str) and valor:
            try:
                instante = datetime.fromisoformat(
                    valor.replace("Z", "+00:00")
                )
            except ValueError:
                return menor
            if instante.tzinfo is None:
                instante = instante.replace(tzinfo=timezone.utc)
            return instante
    return menor


def numero_da_rodada(caminho):
    achado = re.search(r"rodada-(\d+)", caminho)
    return int(achado.group(1)) if achado else 0


def resultado_mais_recente():
    resultados = sorted(glob.glob("prototipo/rodadas/resultado-muse-*.json"))
    if not resultados:
        return None
    return max(
        resultados,
        key=lambda caminho: (instante_gravado(caminho), numero_da_rodada(caminho)),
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


def gravar_ausencia_declarada(numero, motivo):
    motivo = redigir_chave(motivo)
    destino = f"prototipo/rodadas/interpelacao-gemini-{numero:03d}.md"
    with open(destino, "w", encoding="utf-8") as f:
        f.write("# Interpelacao do Gemini\n\n")
        f.write("Ausencia declarada: o Gemini nao interpelou nesta rodada.\n\n")
        f.write(f"Motivo: {motivo}\n\n")
        f.write(
            "O Claude deve atacar sem as objecoes do Gemini nesta "
            "rodada e registrar esta ausencia no arquivo da rodada "
            "e no registro de disputas.\n"
        )
    print(f"ausencia declarada gravada em {destino}: {motivo}")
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
    except (OSError, http.client.HTTPException, ValueError) as falha:
        return redigir_chave(
            f"corpo do erro nao pode ser lido ({type(falha).__name__}: {falha})"
        )
    return mensagem_do_erro(corpo)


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
    texto = "".join(textos).strip()
    if not texto:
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
    chave.
    """
    corpo = json.dumps(
        {"contents": [{"parts": [{"text": prompt}]}]}
    ).encode("utf-8")
    global MODELO
    tentativas = []
    for modelo in candidatos_modelos(chave):
        print(f"tentando modelo candidato: {modelo}")
        for tentativa in (1, 2):
            dados = None
            try:
                dados = chamar_modelo(chave, modelo, corpo)
                texto_da_resposta(dados)
                MODELO = modelo
                print(f"modelo que respondeu: {MODELO}")
                return dados
            except urllib.error.HTTPError as erro:
                detalhe = detalhe_do_erro_http(erro)
                print(
                    redigir_chave(
                        f"{modelo}, tentativa {tentativa}: erro {erro.code}: {detalhe}",
                        chave,
                    )
                )
                if erro.code in CODIGOS_PASSAGEIROS and tentativa == 1:
                    time.sleep(ESPERA_REPETICAO_SEGUNDOS)
                    continue
                if modelo_indisponivel(erro, detalhe):
                    print(f"{modelo} indisponivel; passando ao proximo candidato")
                tentativas.append(
                    (modelo, f"erro {erro.code}: {detalhe}")
                )
                break
            except ValueError as erro:
                motivo = redigir_chave(str(erro), chave)
                print(
                    f"{modelo}, tentativa {tentativa}: resposta sem texto utilizavel: {motivo}"
                )
                bloqueio = bloqueio_do_prompt(dados)
                if bloqueio:
                    tentativas.append(
                        (modelo, f"pedido bloqueado: {bloqueio}")
                    )
                    raise FalhaGemini(tentativas)
                tentativas.append((modelo, f"falha: {motivo}"))
                break
            except (
                OSError,
                http.client.HTTPException,
                KeyError,
                AttributeError,
                TypeError,
            ) as erro:
                motivo = redigir_chave(str(erro), chave)
                print(f"{modelo}, tentativa {tentativa}: falha: {motivo}")
                if tentativa == 1:
                    time.sleep(ESPERA_REPETICAO_SEGUNDOS)
                    continue
                tentativas.append((modelo, f"falha: {motivo}"))
                break
    raise FalhaGemini(tentativas)


def main():
    chave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not chave:
        print("parado: GEMINI_API_KEY ausente; nenhuma chamada feita")
        return 2

    caminho_resultado = resultado_mais_recente()
    if not caminho_resultado:
        print("parado: nenhum resultado da Muse para interpelar")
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
        "Toda objecao cita evidencia no formato arquivo:linha; "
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
    with open(destino, "w", encoding="utf-8") as f:
        f.write("# Interpelacao do Gemini\n\n")
        f.write(f"Modelo: {MODELO} (faixa gratuita). Papel: interpelador.\n\n")
        f.write(texto)
        f.write("\n")
    print(f"interpelacao gravada em {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
