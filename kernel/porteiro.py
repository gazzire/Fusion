"""Porteiro: porta unica de escrita do FUSION.

Quarta peca da fundacao, ao lado do Cao de Guarda (tempo), da Sentinela
(verdade) e da biblioteca (conhecimento). O Porteiro cuida da escrita:
nenhuma gravacao entra no repositorio pela porta errada.

Regras que este modulo executa:

1. Origem provada, nao declarada. Variavel de ambiente sozinha e
   falsificavel: qualquer processo fora do GitHub pode declara-la. A
   origem so vale quando a interface de programacao do GitHub confirma
   que a execucao existe, esta em andamento, pertence ao repositorio
   esperado e que a cabeca confere com a cabeca em execucao.

2. Registro sem circularidade. A entrada do registro nao contem a
   impressao da propria gravacao que a criou, porque essa impressao
   ainda nao existe quando a entrada nasce. O registro grava ator,
   arquivos, execucao e a cabeca base; a impressao do commit resultante
   e conferida depois pelo juiz lendo o historico.

3. Prova de zero cartao no fechamento. Toda gravacao da janela da
   rodada tem entrada no registro com origem provada, todo commit da
   janela nasceu do robo do repositorio e nenhuma execucao da janela
   caiu em espera por aprovacao humana. Falhou uma condicao, a rodada
   nao fecha como limpa: fecha declarando a interrupcao.

4. Trava de configuracao. A politica de aprovacao de execucoes do
   repositorio e lida a cada conferencia; se a trava que segura
   execucao de robo esperando mantenedor voltar, ela e declarada na
   hora. Leitura impossivel declara nao verificado, nunca aprova em
   silencio.

Somente biblioteca padrao. Nenhuma escrita fora do registro indicado.

Dividas declaradas, segunda passada fora deste escopo (dono,
20/12/2026): trava entre processos no arquivo de registro com
criacao exclusiva; nova tentativa com espera curta para erro
passageiro da interface de programacao; casamento da lista de
arquivos da entrada com os arquivos alterados no commit dentro da
conferencia no historico.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API_PADRAO = "https://api.github.com"
ORIGEM_GITHUB = "github_actions"
AUTOR_ROBO = "github-actions[bot]"
# Autores que nascem dentro do GitHub com credencial do repositório:
# o robô dos fluxos e o robô da ação do Claude. Os dois escrevem pela
# porta única e registram a escrita.
AUTORES_DO_REPOSITORIO = ("github-actions[bot]", "claude[bot]")
ESTADOS_ESPERA_HUMANA = ("waiting", "action_required")


class ErroPorteiro(Exception):
    """Recusa do Porteiro, sempre com o ponto exato da recusa."""


def _abrir_padrao(url, cabecalhos):
    pedido = urllib.request.Request(url, headers=cabecalhos)
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        return resposta.status, resposta.read().decode("utf-8")


def _consultar(abrir, url, token):
    cabecalhos = {"Accept": "application/vnd.github+json",
                  "User-Agent": "fusion-porteiro"}
    if token:
        cabecalhos["Authorization"] = "Bearer " + token
    try:
        estado, texto = abrir(url, cabecalhos)
    except urllib.error.HTTPError as erro:
        return erro.code, ""
    except OSError:
        return 0, ""
    return estado, texto


def validar_origem(repositorio, cabeca_esperada, ambiente=None,
                   abrir=None, api=API_PADRAO):
    """Prova que a escrita nasce dentro do GitHub, na execucao atual.

    Levanta ErroPorteiro com o ponto exato quando qualquer conferencia
    falha. Devolve o dicionario da execucao confirmada.
    """
    ambiente = os.environ if ambiente is None else ambiente
    abrir = _abrir_padrao if abrir is None else abrir

    if ambiente.get("GITHUB_ACTIONS") != "true":
        raise ErroPorteiro(
            "origem recusada: fora do ambiente de execucao do GitHub")
    run_id = ambiente.get("GITHUB_RUN_ID", "")
    if not run_id:
        raise ErroPorteiro("origem recusada: execucao sem identificador")
    token = ambiente.get("GITHUB_TOKEN", "")
    if not token:
        raise ErroPorteiro(
            "origem recusada: sem a credencial efemera do repositorio")

    url = "%s/repos/%s/actions/runs/%s" % (api, repositorio, run_id)
    estado, texto = _consultar(abrir, url, token)
    if estado != 200:
        raise ErroPorteiro(
            "origem recusada: execucao %s nao confirmada na interface "
            "de programacao (resposta %s)" % (run_id, estado))
    try:
        execucao = json.loads(texto)
    except ValueError:
        raise ErroPorteiro(
            "origem recusada: resposta da interface de programacao "
            "ilegivel para a execucao %s" % run_id)

    repo_lido = (execucao.get("repository") or {}).get("full_name", "")
    if repo_lido != repositorio:
        raise ErroPorteiro(
            "origem recusada: execucao pertence a %s, esperado %s"
            % (repo_lido or "repositorio desconhecido", repositorio))
    if execucao.get("status") != "in_progress":
        raise ErroPorteiro(
            "origem recusada: execucao %s esta em estado %s, "
            "esperado em andamento"
            % (run_id, execucao.get("status", "desconhecido")))
    if not cabeca_esperada:
        raise ErroPorteiro(
            "origem recusada: cabeca esperada vazia, conferencia de "
            "cabeca obrigatoria")
    if execucao.get("head_sha") != cabeca_esperada:
        raise ErroPorteiro(
            "origem recusada: cabeca da execucao %s nao confere com "
            "a cabeca em execucao %s"
            % (execucao.get("head_sha", "desconhecida"), cabeca_esperada))
    return execucao


def registrar_escrita(caminho_registro, repositorio, ator, arquivos,
                      cabeca_base, ambiente=None, abrir=None,
                      api=API_PADRAO, cabeca_validacao=None):
    """Valida a origem e grava a entrada do registro de escrita.

    A entrada nao contem a impressao do commit resultante: ela ainda
    nao existe. O juiz confere a impressao depois, no historico.
    cabeca_validacao e a cabeca da execucao conferida na interface
    de programacao; sem ela, vale a cabeca base. Trabalho que
    registra escrita ja gravada por outro passo da mesma execucao
    valida contra a cabeca da execucao e registra a base real.
    """
    ambiente = os.environ if ambiente is None else ambiente
    if not ator or not str(ator).strip():
        raise ErroPorteiro("registro recusado: ator vazio")
    if not arquivos:
        raise ErroPorteiro("registro recusado: lista de arquivos vazia")
    validar_origem(repositorio, cabeca_validacao or cabeca_base,
                   ambiente=ambiente, abrir=abrir, api=api)
    entrada = {
        "ator": ator,
        "arquivos": sorted(arquivos),
        "run_id": ambiente.get("GITHUB_RUN_ID", ""),
        "run_attempt": ambiente.get("GITHUB_RUN_ATTEMPT", ""),
        "head_sha_base": cabeca_base,
        "instante_utc": datetime.now(timezone.utc).isoformat(),
        "origem": ORIGEM_GITHUB,
    }
    caminho = Path(caminho_registro)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(entrada, ensure_ascii=False) + "\n")
        arquivo.flush()
        os.fsync(arquivo.fileno())
    return entrada


def ler_registro(caminho_registro):
    caminho = Path(caminho_registro)
    if not caminho.exists():
        return []
    entradas = []
    linhas = caminho.read_text(encoding="utf-8").splitlines()
    for numero, linha in enumerate(linhas, start=1):
        linha = linha.strip()
        if not linha:
            continue
        try:
            entradas.append(json.loads(linha))
        except ValueError:
            raise ErroPorteiro(
                "registro ilegivel na linha %d de %s"
                % (numero, caminho.name))
    return entradas


def prova_zero_cartao(entradas, commits_da_janela, execucoes_da_janela,
                      autores_esperados=AUTORES_DO_REPOSITORIO):
    """Fecha a prova de zero cartao da janela da rodada.

    commits_da_janela: lista de dicionarios com sha e autor, na ordem
    do historico. execucoes_da_janela: lista de dicionarios com id e
    status. Devolve (aprovado, motivos). Motivo nomeia o ponto exato.
    """
    motivos = []

    for entrada in entradas:
        if entrada.get("origem") != ORIGEM_GITHUB:
            motivos.append(
                "entrada de escrita sem origem provada: ator %s, "
                "execucao %s" % (entrada.get("ator", "?"),
                                 entrada.get("run_id", "?")))
        if not entrada.get("run_id"):
            motivos.append("entrada de escrita sem execucao registrada")

    if len(commits_da_janela) != len(entradas):
        motivos.append(
            "gravacoes da janela sem registro correspondente: %d "
            "commits para %d entradas"
            % (len(commits_da_janela), len(entradas)))

    for commit in commits_da_janela:
        if commit.get("autor") not in autores_esperados:
            motivos.append(
                "commit %s nasceu fora da porta unica: autor %s"
                % (commit.get("sha", "?"), commit.get("autor", "?")))

    for execucao in execucoes_da_janela:
        if execucao.get("status") in ESTADOS_ESPERA_HUMANA:
            motivos.append(
                "execucao %s esperou aprovacao humana (estado %s)"
                % (execucao.get("id", "?"), execucao.get("status")))

    return (not motivos), motivos


def conferir_registro_no_historico(entradas, historico):
    """Confere cada entrada contra o historico real de commits.

    historico: lista de dicionarios com sha, pai e autor, na ordem do
    historico. A entrada vale quando existe o commit filho da cabeca
    base dela, nascido do robo do repositorio. E aqui que a impressao
    do commit resultante entra: depois, lida do historico, nunca
    declarada pela propria entrada.
    """
    motivos = []
    filhos = {}
    for commit in historico:
        filhos.setdefault(commit.get("pai"), []).append(commit)
    # Correspondencia um a um: cada commit resultante cobre no
    # maximo uma entrada. Um filho so nao cobre duas entradas.
    disponiveis = {base: [c for c in lista
                          if c.get("autor") in AUTORES_DO_REPOSITORIO]
                   for base, lista in filhos.items()}
    for entrada in entradas:
        base = entrada.get("head_sha_base")
        candidatos = disponiveis.get(base, [])
        if not candidatos:
            motivos.append(
                "entrada da execucao %s sem commit resultante no "
                "historico (cabeca base %s)"
                % (entrada.get("run_id", "?"), base))
        else:
            candidatos.pop(0)
    return (not motivos), motivos


POLITICAS_COM_TRAVA = ("first_time_contributors",
                       "first_time_contributors_new_to_github",
                       "all_external_contributors")


def checar_configuracao(repositorio, ambiente=None, abrir=None,
                        api=API_PADRAO):
    """Le a politica de aprovacao de execucoes do repositorio.

    Devolve dicionario com verificado, politica e trava_ativa.
    Leitura impossivel devolve verificado falso com o motivo: nao
    verificado nunca vira aprovado em silencio. Politica
    desconhecida declara trava ativa: na duvida, a trava conta.
    """
    ambiente = os.environ if ambiente is None else ambiente
    abrir = _abrir_padrao if abrir is None else abrir
    token = ambiente.get("GITHUB_TOKEN", "")
    url = ("%s/repos/%s/actions/permissions/fork-pr-contributor-approval"
           % (api, repositorio))
    estado, texto = _consultar(abrir, url, token)
    if estado != 200:
        return {"verificado": False, "politica": None,
                "trava_ativa": None,
                "motivo": "politica de aprovacao nao lida "
                          "(resposta %s)" % estado}
    try:
        dados = json.loads(texto)
    except ValueError:
        return {"verificado": False, "politica": None,
                "trava_ativa": None,
                "motivo": "resposta da politica de aprovacao ilegivel"}
    politica = dados.get("approval_policy")
    if politica in POLITICAS_COM_TRAVA:
        return {"verificado": True, "politica": politica,
                "trava_ativa": True,
                "motivo": "politica %s exige aprovacao humana: "
                          "trava ativa" % politica}
    return {"verificado": True, "politica": politica,
            "trava_ativa": True,
            "motivo": "politica desconhecida %s: trava declarada "
                      "ativa por seguranca" % politica}
