#!/usr/bin/env python3
"""Interpelacao do Gemini no ciclo FUSION.

Papel do Gemini: interpelador. Ele le o resultado mais recente da
Muse, o estado e o desenho, e grava perguntas e objecoes que o
Claude deve enfrentar no ataque. O Gemini nao aprova nada e nao
constroi: ele interpela.

A chave vem da variavel de ambiente GEMINI_API_KEY, guardada como
segredo do repositorio pelo dono. Sem chave, o script para com
erro declarado e nao chama nada. Modelo da faixa gratuita.
"""
import glob
import json
import os
import sys
import urllib.request

MODELOS_PREFERIDOS = (
    "gemini-2.5-flash",
    "gemini-flash-latest",
    "gemini-2.0-flash",
    "gemini-2.5-flash-lite",
)
BASE = "https://generativelanguage.googleapis.com/v1beta"


def escolher_modelo(chave):
    """Escolhe o primeiro modelo da lista que a chave aceita.

    A lista de modelos da conta manda: modelo fora da lista da
    conta responde nao encontrado, entao o script pergunta antes.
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
        metodos = modelo.get("supportedGenerationMethods", [])
        if "generateContent" in metodos:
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


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def main():
    chave = os.environ.get("GEMINI_API_KEY", "").strip()
    if not chave:
        print("parado: GEMINI_API_KEY ausente; nenhuma chamada feita")
        return 2

    resultados = sorted(glob.glob("prototipo/rodadas/resultado-muse-*.json"))
    if not resultados:
        print("parado: nenhum resultado da Muse para interpelar")
        return 2
    resultado = ler(resultados[-1])
    estado = ler("prototipo/rodadas/estado.json")
    desenho = ler("FUSION-DESENHO-OFICIAL.md")[:12000]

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

    modelo = escolher_modelo(chave)
    print(f"modelo escolhido pela lista da conta: {modelo}")
    corpo = json.dumps(
        {"contents": [{"parts": [{"text": prompt}]}]}
    ).encode("utf-8")
    pedido = urllib.request.Request(
        f"{BASE}/models/{modelo}:generateContent",
        data=corpo,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": chave,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=120) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        detalhe = erro.read().decode("utf-8", "replace")[:500]
        print(f"chamada recusada: HTTP {erro.code}: {detalhe}")
        return 3

    texto = dados["candidates"][0]["content"]["parts"][0]["text"]
    numero = json.loads(estado).get("rodadas", 0) + 1
    destino = f"prototipo/rodadas/interpelacao-gemini-{numero:03d}.md"
    with open(destino, "w", encoding="utf-8") as f:
        f.write("# Interpelacao do Gemini\n\n")
        f.write(f"Modelo: {modelo} (faixa gratuita). Papel: interpelador.\n\n")
        f.write(texto)
        f.write("\n")
    print(f"interpelacao gravada em {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
