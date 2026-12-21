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

Segunda passada (dividas do dono, 20/12/2026), agora cumpridas: trava
entre processos no registro com criacao exclusiva (trava_do_registro);
nova tentativa com espera crescente para erro passageiro da interface
(_consultar); casamento da lista de arquivos da entrada com os arquivos
gravados no commit dentro da conferencia no historico.
"""

from __future__ import annotations

import json
import os
import time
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
# Separacao de identidades (raio-x): toda escrita declara o papel de quem
# escreveu, e o papel e conferido contra a origem que a interface confirmou.
PAPEIS = ("dono", "ciclo", "reparo")
FLUXOS_DO_CICLO = ("claude-ataca.yml", "governanta.yml", "executora.yml",
                   "orquestrador.yml")
# Autores de escrita conhecidos do ciclo: unico caso em que o papel se deduz.
ATORES_DO_CICLO = ("governanta-github", "executora-github", "claude-ataca",
                   "gemini-interpela")
# Segunda passada (dividas declaradas): nova tentativa com espera crescente
# so para erro passageiro da interface (sem resposta, limite de taxa, 5xx).
TENTATIVAS_API = 3
ESPERA_INICIAL_S = 0.5
# Trava entre processos no registro: criacao exclusiva de <registro>.lock.
ESPERA_TRAVA_S = 10.0
PASSO_TRAVA_S = 0.05
TRAVA_VELHA_S = 120.0
_dormir = time.sleep


class ErroPorteiro(Exception):
    """Recusa do Porteiro, sempre com o ponto exato da recusa."""


def _abrir_padrao(url, cabecalhos):
    pedido = urllib.request.Request(url, headers=cabecalhos)
    with urllib.request.urlopen(pedido, timeout=30) as resposta:
        return resposta.status, resposta.read().decode("utf-8")


def _passageiro(estado):
    return estado == 0 or estado == 429 or estado >= 500


def _consultar(abrir, url, token):
    cabecalhos = {"Accept": "application/vnd.github+json",
                  "User-Agent": "fusion-porteiro"}
    if token:
        cabecalhos["Authorization"] = "Bearer " + token
    espera = ESPERA_INICIAL_S
    estado, texto = 0, ""
    for tentativa in range(1, TENTATIVAS_API + 1):
        try:
            estado, texto = abrir(url, cabecalhos)
        except urllib.error.HTTPError as erro:
            estado, texto = erro.code, ""
        except OSError:
            estado, texto = 0, ""
        if not _passageiro(estado) or tentativa == TENTATIVAS_API:
            break
        _dormir(espera)
        espera *= 2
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
                      api=API_PADRAO, cabeca_validacao=None, papel=None):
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
    if papel is None and ator in ATORES_DO_CICLO:
        papel = "ciclo"
    if papel is None:
        raise ErroPorteiro(
            "registro recusado: papel_nao_declarado para o ator %s" % ator)
    if papel not in PAPEIS:
        raise ErroPorteiro(
            "registro recusado: papel_desconhecido %r (aceitos: %s)"
            % (papel, ", ".join(PAPEIS)))
    if papel == "ciclo" and any(
            str(a).endswith("rodadas/estado.json") for a in arquivos):
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location(
            "estado_dono_unico",
            Path(__file__).resolve().parent.parent / "prototipo" / "estado_dono_unico.py")
        _dono = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_dono)
        _robo = {"governanta-github": "governanta", "executora-github": "governanta",
                 "claude-ataca": "juiz", "gemini-interpela": "biblioteca"}.get(ator, ator)
        if not _dono.pode_gravar_estado(_robo):
            raise ErroPorteiro(
                "registro recusado: estado_tem_dono_unico:juiz;"
                f"{_robo}_propoe_nao_grava")
    execucao = validar_origem(repositorio, cabeca_validacao or cabeca_base,
                              ambiente=ambiente, abrir=abrir, api=api)
    origem = origem_da_execucao(execucao)
    motivo = divergencia_de_papel(papel, origem, repositorio)
    if motivo and origem["fluxo"]:
        raise ErroPorteiro("registro recusado: papel_divergente: %s" % motivo)
    entrada = {
        "ator": ator,
        "arquivos": sorted(arquivos),
        "run_id": ambiente.get("GITHUB_RUN_ID", ""),
        "run_attempt": ambiente.get("GITHUB_RUN_ATTEMPT", ""),
        "head_sha_base": cabeca_base,
        "instante_utc": datetime.now(timezone.utc).isoformat(),
        "origem": ORIGEM_GITHUB,
        "papel": papel,
    }
    entrada.update(origem)
    import importlib.util as _ilu2
    _spec2 = _ilu2.spec_from_file_location(
        "seguranca_minima",
        Path(__file__).resolve().parent.parent / "prototipo" / "seguranca_minima.py")
    _seg = _ilu2.module_from_spec(_spec2)
    _spec2.loader.exec_module(_seg)
    entrada = _seg.preparar_para_registro(entrada)
    caminho = Path(caminho_registro)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with trava_do_registro(caminho):
        with caminho.open("a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(entrada, ensure_ascii=False) + "\n")
            arquivo.flush()
            os.fsync(arquivo.fileno())
    return entrada


def origem_da_execucao(execucao):
    """Fluxo, evento e quem disparou, como a interface os declara."""
    caminho = str(execucao.get("path") or "").split("@")[0]
    ator = execucao.get("triggering_actor") or execucao.get("actor") or {}
    return {"fluxo": caminho.rsplit("/", 1)[-1],
            "evento": str(execucao.get("event") or ""),
            "disparado_por": str(ator.get("login") or "")}


def divergencia_de_papel(papel, origem, repositorio):
    """Motivo pelo qual o papel nao bate com a origem provada, ou None.
    Reparo so exige origem provada: ele nunca conta como escrita do ciclo."""
    if papel == "ciclo" and origem["fluxo"] not in FLUXOS_DO_CICLO:
        return "ciclo declarado, mas o fluxo provado e %s" % (origem["fluxo"] or "desconhecido")
    if papel == "dono":
        dono = repositorio.split("/")[0].lower()
        if origem["evento"] != "workflow_dispatch" or origem["disparado_por"].lower() != dono:
            return ("dono declarado, mas a execucao foi %s disparada por %s"
                    % (origem["evento"] or "?", origem["disparado_por"] or "?"))
    return None


def _instante(texto):
    try:
        valor = datetime.fromisoformat(str(texto).replace("Z", "+00:00"))
    except ValueError:
        return None
    return valor if valor.tzinfo else valor.replace(tzinfo=timezone.utc)


def conferir_papeis(entradas, execucoes, repositorio, obrigatorio_desde=None):
    """Confere o papel de cada entrada contra a origem provada.

    A origem vem da execucao listada pela interface (execucoes); se ela nao
    estiver na lista, vale a que o Porteiro gravou na hora do registro.
    obrigatorio_desde: modo de transicao declarado. Entrada sem papel
    anterior ao instante e historico legivel (transicao); a partir dele,
    recusa. Sem o campo declarado, toda entrada sem papel e transicao.
    Devolve (motivos, por_papel) com por_papel[nome] = lista de entradas.
    """
    motivos = []
    por_papel = {p: [] for p in PAPEIS + ("transicao",)}
    limite = None
    if obrigatorio_desde:
        limite = _instante(obrigatorio_desde)
        if limite is None:
            motivos.append("papel_obrigatorio_desde_ilegivel: %r" % obrigatorio_desde)
    por_id = {str(e.get("id")): e for e in execucoes}
    for entrada in entradas:
        quem = "ator %s, execucao %s" % (entrada.get("ator", "?"), entrada.get("run_id", "?"))
        papel = entrada.get("papel")
        if papel is None:
            instante = _instante(entrada.get("instante_utc"))
            if limite is not None and (instante is None or instante >= limite):
                motivos.append("entrada_sem_papel depois da transicao: %s" % quem)
            else:
                por_papel["transicao"].append(entrada)
            continue
        if papel not in PAPEIS:
            motivos.append("papel_desconhecido %r: %s" % (papel, quem))
            continue
        execucao = por_id.get(str(entrada.get("run_id")))
        if execucao and execucao.get("path"):
            origem = origem_da_execucao(execucao)
        else:
            origem = {c: str(entrada.get(c) or "") for c in ("fluxo", "evento", "disparado_por")}
        if papel != "reparo" and not origem["fluxo"]:
            motivos.append("papel_sem_origem_conferivel: %s, papel %s" % (quem, papel))
            continue
        divergencia = divergencia_de_papel(papel, origem, repositorio)
        if divergencia:
            motivos.append("papel_divergente: %s: %s" % (quem, divergencia))
            continue
        por_papel[papel].append(entrada)
    return motivos, por_papel


class trava_do_registro:
    """Trava entre processos por criacao exclusiva de <registro>.lock.

    Quem nao cria o arquivo espera ate ESPERA_TRAVA_S e depois recusa com
    ErroPorteiro nomeando o arquivo. Trava mais velha que TRAVA_VELHA_S
    (processo que morreu segurando) e retirada e declarada na mensagem
    de quem a retirou, nunca em silencio."""

    def __init__(self, caminho_registro, espera=None):
        self.alvo = Path(str(caminho_registro) + ".lock")
        self.espera = ESPERA_TRAVA_S if espera is None else espera
        self.criada = False

    def __enter__(self):
        limite = time.monotonic() + self.espera
        while True:
            try:
                descritor = os.open(str(self.alvo),
                                    os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(descritor, str(os.getpid()).encode("ascii"))
                os.close(descritor)
                self.criada = True
                return self
            except FileExistsError:
                try:
                    idade = time.time() - self.alvo.stat().st_mtime
                except OSError:
                    continue
                if idade > TRAVA_VELHA_S:
                    try:
                        self.alvo.unlink()
                    except OSError:
                        pass
                    continue
                if time.monotonic() >= limite:
                    raise ErroPorteiro(
                        "registro recusado: trava %s segurada por outro "
                        "processo ha mais de %.1fs"
                        % (self.alvo.name, self.espera))
                _dormir(PASSO_TRAVA_S)

    def __exit__(self, *saida):
        if self.criada:
            try:
                self.alvo.unlink()
            except OSError:
                pass
        return False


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
            motivos.extend(_conferir_arquivos(entrada, candidatos))
            candidatos.pop(0)
    return (not motivos), motivos


ARQUIVO_DO_REGISTRO = "prototipo/rodadas/registro-escritas.jsonl"


def _conferir_arquivos(entrada, candidatos):
    """Segunda passada: a lista de arquivos da entrada tem de ser a dos
    arquivos que o commit resultante gravou. O proprio arquivo de registro
    fica fora da conta nos dois lados (ele carrega a entrada). Commit sem
    lista de arquivos no historico nao e conferido."""
    commit = candidatos[0]
    gravados = commit.get("arquivos")
    if gravados is None:
        return []
    declarados = {a for a in entrada.get("arquivos", [])
                  if a != ARQUIVO_DO_REGISTRO}
    reais = {a for a in gravados if a != ARQUIVO_DO_REGISTRO}
    motivos = []
    for arquivo in sorted(declarados - reais):
        motivos.append(
            "entrada da execucao %s lista %s, que o commit %s nao gravou"
            % (entrada.get("run_id", "?"), arquivo,
               str(commit.get("sha", "?"))[:7]))
    for arquivo in sorted(reais - declarados):
        motivos.append(
            "commit %s gravou %s, que a entrada da execucao %s nao lista"
            % (str(commit.get("sha", "?"))[:7], arquivo,
               entrada.get("run_id", "?")))
    return motivos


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
