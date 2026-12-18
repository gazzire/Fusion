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
"""
import glob
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

MODELOS_PREFERIDOS = (
    "gemini-2.5-flash",
    "gemini-flash-latest",
    "gemini-2.0-flash",
    "gemini-2.5-flash-lite",
)
BASE = "https://generativelanguage.googleapis.com/v1beta"
MODELO = MODELOS_PREFERIDOS[0]


def escolher_modelo(chave):
    """Escolhe o primeiro modelo da lista que a conta aceita.

    Nome fixo fora da lista da conta responde nao encontrado,
    entao o script pergunta a lista antes de chamar.
    """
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
    for preferido in MODELOS_PREFERIDOS:
        if preferido in disponiveis:
            return preferido
    for nome in sorted(disponiveis):
        if "flash" in nome:
            return nome
    raise RuntimeError(
        "nenhum modelo com generateContent na conta; "
        f"disponiveis: {sorted(disponiveis)[:10]}"
    )
ESPERA_REPETICAO_SEGUNDOS = 20


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def instante_gravado(caminho):
    try:
        dados = json.loads(ler(caminho))
    except (OSError, ValueError):
        return ""
    for campo in ("gravado_em", "registrado_em", "recorded_at"):
        valor = dados.get(campo)
        if isinstance(valor, str) and valor:
            return valor
    return ""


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


def chamar_gemini(chave, prompt):
    corpo = json.dumps(
        {"contents": [{"parts": [{"text": prompt}]}]}
    ).encode("utf-8")
    global MODELO
    MODELO = escolher_modelo(chave)
    print(f"modelo escolhido pela lista da conta: {MODELO}")
    pedido = urllib.request.Request(
        f"{BASE}/models/{MODELO}:generateContent",
        data=corpo,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": chave,
        },
        method="POST",
    )
    with urllib.request.urlopen(pedido, timeout=120) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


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

    dados = None
    for tentativa in (1, 2):
        try:
            dados = chamar_gemini(chave, prompt)
            break
        except urllib.error.HTTPError as erro:
            corpo = erro.read().decode("utf-8", "replace")
            detalhe = mensagem_do_erro(corpo)
            print(f"tentativa {tentativa}: erro {erro.code}: {detalhe}")
            if erro.code in (429, 500, 503) and tentativa == 1:
                time.sleep(ESPERA_REPETICAO_SEGUNDOS)
                continue
            gravar_ausencia_declarada(
                numero, f"chamada ao Gemini falhou com erro {erro.code}: {detalhe}"
            )
            return 0
        except (urllib.error.URLError, TimeoutError) as erro:
            print(f"tentativa {tentativa}: falha de rede: {erro}")
            if tentativa == 1:
                time.sleep(ESPERA_REPETICAO_SEGUNDOS)
                continue
            gravar_ausencia_declarada(
                numero, f"chamada ao Gemini falhou por rede: {erro}"
            )
            return 0

    try:
        texto = texto_da_resposta(dados)
    except ValueError as erro:
        gravar_ausencia_declarada(numero, str(erro))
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
