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


class FalhaGemini(Exception):
    """Lista de candidatos esgotada: guarda modelo e erro de cada um."""

    def __init__(self, tentativas):
        self.tentativas = tentativas
        detalhes = "; ".join(
            f"{modelo}: {erro}" for modelo, erro in tentativas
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
    disponiveis = {}
    for modelo in dados.get("models", []):
        nome = modelo.get("name", "").replace("models/", "")
        if "generateContent" in modelo.get("supportedGenerationMethods", []):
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
    para o desempate cair no numero da rodada.
    """
    menor = datetime.min.replace(tzinfo=timezone.utc)
    try:
        dados = json.loads(ler(caminho))
    except (OSError, ValueError):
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
        return int(json.loads(estado).get("rodadas", 0)) + 1
    except ValueError:
        return 1


def gravar_ausencia_declarada(numero, motivo):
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
        erro = dados.get("error", {})
        mensagem = erro.get("message", "")
        estado = erro.get("status", "")
        if mensagem:
            return f"{estado} {mensagem}".strip()
    except ValueError:
        pass
    return corpo.strip()[:300]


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


def chamar_gemini(chave, prompt):
    """Tenta cada candidato na chamada real, na ordem da lista.

    Modelo recusado (404 ou indisponivel) passa ao proximo.
    Erro passageiro tenta de novo uma vez no mesmo modelo.
    Esgotada a lista, levanta FalhaGemini com o modelo e o
    erro de cada tentativa, sem nenhum valor de chave.
    """
    corpo = json.dumps(
        {"contents": [{"parts": [{"text": prompt}]}]}
    ).encode("utf-8")
    global MODELO
    tentativas = []
    for modelo in candidatos_modelos(chave):
        print(f"tentando modelo candidato: {modelo}")
        for tentativa in (1, 2):
            try:
                dados = chamar_modelo(chave, modelo, corpo)
                MODELO = modelo
                print(f"modelo que respondeu: {MODELO}")
                return dados
            except urllib.error.HTTPError as erro:
                detalhe = mensagem_do_erro(
                    erro.read().decode("utf-8", "replace")
                )
                print(f"{modelo}, tentativa {tentativa}: erro {erro.code}: {detalhe}")
                if erro.code in CODIGOS_PASSAGEIROS and tentativa == 1:
                    time.sleep(ESPERA_REPETICAO_SEGUNDOS)
                    continue
                if modelo_indisponivel(erro, detalhe):
                    print(f"{modelo} indisponivel; passando ao proximo candidato")
                tentativas.append(
                    (modelo, f"erro {erro.code}: {detalhe}")
                )
                break
            except (
                OSError,
                http.client.HTTPException,
                ValueError,
                KeyError,
            ) as erro:
                print(f"{modelo}, tentativa {tentativa}: falha: {erro}")
                if tentativa == 1:
                    time.sleep(ESPERA_REPETICAO_SEGUNDOS)
                    continue
                tentativas.append((modelo, f"falha: {erro}"))
                break
    raise FalhaGemini(tentativas)


def texto_da_resposta(dados):
    candidatos = dados.get("candidates") or []
    if not candidatos:
        retorno = dados.get("promptFeedback", {})
        motivo = retorno.get("blockReason", "resposta sem candidatos")
        raise ValueError(f"Gemini nao devolveu texto: {motivo}")
    partes = candidatos[0].get("content", {}).get("parts", [])
    textos = [parte.get("text", "") for parte in partes]
    texto = "".join(textos).strip()
    if not texto:
        raise ValueError("Gemini devolveu resposta vazia")
    return texto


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
    ) as erro:
        gravar_ausencia_declarada(
            numero, f"chamada ao Gemini falhou: {erro}"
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
