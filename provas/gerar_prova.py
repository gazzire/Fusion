#!/usr/bin/env python3
"""Gera a prova semanal do FUSION: roda as suites de testes do ramo
principal e do ramo de construcao, prova o juiz Sentinela fixado, le o
estado das rodadas e escreve o resultado datado em Markdown.

Uso: python3 provas/gerar_prova.py

Sai com codigo 0 somente se tudo o que rodou passou. Se algo falhar, a
prova diz FALHOU e o codigo de saida e 1: a prova nunca declara sucesso
sem execucao. Os ataques completos das rodadas rodam no juiz do ciclo,
nao nesta prova; o alcance dela esta declarado no texto gerado.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BRASILIA = timezone(timedelta(hours=-3))
ORIGEM = os.environ.get("PROVA_ORIGEM", "execucao local da conversa GitHub")


def rodar(comando, cwd):
    r = subprocess.run(comando, cwd=cwd, capture_output=True, text=True)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def git(args, cwd=RAIZ):
    codigo, saida = rodar(["git"] + args, cwd)
    return codigo, saida.strip()


def suite_testes(pasta):
    codigo, saida = rodar(
        [sys.executable, "-m", "unittest", "discover", "-s", "testes"], pasta)
    m = re.search(r"Ran (\d+) tests", saida)
    total = m.group(1) if m else "nao encontrado"
    ok = codigo == 0 and "\nOK" in saida and total.isdigit() and int(total) > 0
    pulados = re.search(r"skipped=(\d+)", saida)
    detalhe = f"{total} testes"
    if pulados:
        detalhe += f", {pulados.group(1)} pulado"
    return detalhe, ok


def prova_juiz(pasta_prototipo):
    codigo, saida = rodar([sys.executable, "-c", """
import sys
sys.path.insert(0, "prototipo")
import juiz
ok = juiz.julgar({"pergunta": "o que voce vai fazer?", "texto": "Vou rodar os testes e te conto o resultado."})
assert ok["estado"] == "OK", ok
barrado = juiz.julgar({"pergunta": "quantos faltam?", "texto": "Restam 69 arquivos."})
assert barrado["estado"] == "RETRY", barrado
print("juiz de pe")
"""], pasta_prototipo)
    return codigo == 0 and "juiz de pe" in saida


def cabeca(ref):
    codigo, saida = git(["log", "-1", "--format=%H|%cI|%s", ref])
    if codigo != 0 or "|" not in saida:
        return None
    sha, data, assunto = saida.split("|", 2)
    return {"sha": sha, "data": data, "assunto": assunto}


def dias_desde(data_iso, agora):
    momento = datetime.fromisoformat(data_iso)
    return (agora - momento).days


def gerar():
    agora = datetime.now(timezone.utc)
    data = agora.astimezone(BRASILIA).strftime("%Y-%m-%d")
    hora_br = agora.astimezone(BRASILIA).strftime("%H:%M")

    linhas = []
    tudo_ok = True

    detalhe, ok = suite_testes(RAIZ)
    tudo_ok = tudo_ok and ok
    linhas.append(("Testes do ramo principal", detalhe, ok))

    principal = cabeca("HEAD")
    construcao = cabeca("origin/semente-001")
    pasta_construcao = None
    temporario = None
    if construcao:
        temporario = tempfile.mkdtemp(prefix="prova-fusion-")
        codigo, _saida = git(
            ["worktree", "add", "--detach", temporario, "origin/semente-001"])
        if codigo == 0:
            pasta_construcao = Path(temporario)
            detalhe, ok = suite_testes(pasta_construcao)
            tudo_ok = tudo_ok and ok
            linhas.append(("Testes do ramo de construcao semente-001",
                           detalhe, ok))
        else:
            tudo_ok = False
            linhas.append(("Testes do ramo de construcao semente-001",
                           "nao rodou: copia do ramo falhou", False))

    pasta_juiz = pasta_construcao if pasta_construcao else RAIZ
    ok = prova_juiz(pasta_juiz)
    tudo_ok = tudo_ok and ok
    linhas.append(("Juiz Sentinela fixado dentro do FUSION",
                   "de pe: aceita o certo e barra o errado" if ok else "falhou",
                   ok))

    estado_linhas = []
    if pasta_construcao:
        caminho_estado = pasta_construcao / "prototipo" / "rodadas" / "estado.json"
        try:
            estado = json.loads(caminho_estado.read_text(encoding="utf-8"))
            ultima = estado.get("ultima_rodada", {})
            estado_linhas = [
                f"- Estado das rodadas: {estado.get('estado', 'nao lido')}",
                f"- Rodadas fechadas: {estado.get('rodadas', 'nao lido')}",
                f"- Rodadas limpas seguidas: {estado.get('rodadas_limpas_seguidas', 'nao lido')} (pronto exige 2, com o conjunto escondido limpo)",
                f"- Ultima rodada: numero {ultima.get('numero', 'nao lido')}, juiz {ultima.get('juiz', 'nao lido')}, escapes {ultima.get('escapes', 'nao lido')}, limpa: {'sim' if ultima.get('limpa') else 'nao'}, conjunto escondido: {ultima.get('conjunto_escondido', 'nao lido')}",
            ]
        except Exception as erro:
            tudo_ok = False
            estado_linhas = [f"- Estado das rodadas: nao lido ({erro})"]

    movimento = []
    if principal:
        movimento.append(
            f"- Ramo principal: commit {principal['sha'][:7]} em {principal['data']}, {dias_desde(principal['data'], agora)} dia(s) antes desta prova")
    if construcao:
        movimento.append(
            f"- Ramo de construcao semente-001: commit {construcao['sha'][:7]} em {construcao['data']}, {dias_desde(construcao['data'], agora)} dia(s) antes desta prova")
    else:
        movimento.append(
            "- Ramo de construcao semente-001: nao encontrado nesta prova (fundido ou removido); a prova cobriu o ramo principal")

    if temporario and pasta_construcao:
        git(["worktree", "remove", "--force", temporario])

    veredito = "FUNCIONANDO" if tudo_ok else "FALHOU"
    corpo = [f"# Prova semanal do FUSION: {veredito}",
             "",
             f"Data: {data}, {hora_br} (horario de Brasilia).",
             f"Origem desta execucao: {ORIGEM}.",
             "",
             "| Verificacao | Resultado |",
             "| --- | --- |"]
    for nome, valor, _ok in linhas:
        corpo.append(f"| {nome} | {valor} |")
    corpo += ["", "## Estado real das rodadas", ""]
    corpo += estado_linhas if estado_linhas else ["- Sem ramo de construcao para ler."]
    corpo += ["", "## Movimento", ""]
    corpo += movimento
    corpo += ["",
              "Alcance desta prova: suites de testes e juiz Sentinela fixado,",
              "rodados contra o codigo real nesta data, com leitura do estado",
              "das rodadas. Os ataques completos de cada rodada rodam no juiz",
              "do ciclo, nao aqui. Se algo falhar, esta pagina diz FALHOU e a",
              "execucao fica vermelha. Nenhum numero aqui e escrito a mao.",
              ""]
    texto = "\n".join(corpo)

    destino = RAIZ / "provas"
    destino.mkdir(exist_ok=True)
    (destino / f"{data}.md").write_text(texto, encoding="utf-8")
    (destino / "ULTIMA.md").write_text(texto, encoding="utf-8")
    print(texto)
    return 0 if tudo_ok else 1


def main():
    try:
        return gerar()
    except Exception as erro:
        agora = datetime.now(timezone.utc).astimezone(BRASILIA)
        data = agora.strftime("%Y-%m-%d")
        hora_br = agora.strftime("%H:%M")
        texto = "\n".join([
            "# Prova semanal do FUSION: FALHOU",
            "",
            f"Data: {data}, {hora_br} (horario de Brasilia).",
            f"Origem desta execucao: {ORIGEM}.",
            "",
            f"O gerador da prova nao concluiu: {type(erro).__name__}: {erro}",
            "",
            "A prova foi escrita como FALHOU para a pagina nao continuar",
            "mostrando um veredito antigo. A execucao fica vermelha.",
            ""])
        destino = RAIZ / "provas"
        destino.mkdir(exist_ok=True)
        (destino / f"{data}.md").write_text(texto, encoding="utf-8")
        (destino / "ULTIMA.md").write_text(texto, encoding="utf-8")
        print(texto)
        return 1


if __name__ == "__main__":
    sys.exit(main())
