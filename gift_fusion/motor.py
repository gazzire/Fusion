"""Motor local do ciclo Gift FUSION.

Biblioteca padrão apenas e nenhuma chamada de rede: construtor e julgador
entram como funções recebidas. O motor escreve somente na pasta da ideia.
Usa os módulos já confrontados (escopo positivo, porteira do vazio, orçamento,
segurança e ponte da biblioteca) sem duplicar a regra de nenhum deles.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Callable

from . import biblioteca_ponte as ponte
from . import conjunto_escondido as conjunto_mod
from . import custo_guardrail as custo
from . import escopo_positivo as escopo_mod
from . import porteira_vazio as porteira
from . import seguranca_enxuta as seguranca

ARQUIVO_ESTADO = "estado.json"
PASTA_CONSTRUCAO = "construcao"
CAMPOS_ESTADO = ("versao", "ideia", "ponto", "rodadas", "limpas_seguidas")
LIMITE_FICHAS = 3

APROVADO, REPROVADO, SEM_PROVA = "aprovado", "reprovado", "sem_prova"


class MotorErro(Exception):
    """Base das recusas do motor."""


class IdeiaVazia(MotorErro):
    pass


class ForaDoLugarDeclarado(MotorErro):
    pass


class PastaJaTemEstado(MotorErro):
    pass


class PastaSemEstado(MotorErro):
    pass


class EstadoIlegivel(MotorErro):
    pass


class EscopoNaoDeclarado(MotorErro):
    pass


class FuncaoInvalida(MotorErro):
    pass


class EscritaForaDoEscopo(MotorErro):
    def __init__(self, arquivos: list[str]) -> None:
        self.arquivos = arquivos
        super().__init__(f"escrita fora do escopo declarado, nada foi gravado: {', '.join(arquivos)}")


ERROS_CONHECIDOS = (MotorErro, escopo_mod.EscopoErro, porteira.PorteiraErro, seguranca.SegurancaErro,
                    custo.CustoErro, ponte.PonteErro, conjunto_mod.ConjuntoErro)


def _gravar_estado(pasta: Path, estado: dict) -> None:
    destino = pasta / ARQUIVO_ESTADO
    temporario = pasta / (ARQUIVO_ESTADO + ".tmp")
    temporario.write_text(json.dumps(estado, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    os.replace(temporario, destino)


def criar_ideia(pasta: Any, ideia: Any, raiz: Any = None) -> dict:
    """Cria a pasta da ideia com o estado inicial. A pasta tem de ficar dentro da raiz declarada (padrão: pasta atual)."""
    if not isinstance(ideia, str) or not ideia.strip():
        raise IdeiaVazia("a ideia está vazia")
    if not isinstance(pasta, (str, Path)) or not str(pasta).strip():
        raise ForaDoLugarDeclarado("pasta não declarada")
    base = Path(raiz if raiz is not None else Path.cwd()).resolve()
    alvo = Path(pasta)
    alvo = (alvo if alvo.is_absolute() else base / alvo).resolve()
    try:
        alvo.relative_to(base)
    except ValueError as exc:
        raise ForaDoLugarDeclarado("a pasta da ideia fica fora do lugar declarado") from exc
    if (alvo / ARQUIVO_ESTADO).exists():
        raise PastaJaTemEstado("essa pasta já tem uma ideia em andamento")
    (alvo / PASTA_CONSTRUCAO).mkdir(parents=True, exist_ok=True)
    estado = {"versao": 1, "ideia": ideia.strip(), "ponto": "nova", "rodadas": [], "limpas_seguidas": 0,
              "biblioteca": None, "corte_proximo": False}
    _gravar_estado(alvo, estado)
    return estado


def ler_estado(pasta: Any) -> dict:
    caminho = Path(pasta) / ARQUIVO_ESTADO
    if not caminho.is_file():
        raise PastaSemEstado("essa pasta não tem uma ideia (falta o estado)")
    try:
        estado = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise EstadoIlegivel("o estado da ideia está ilegível") from exc
    if (not isinstance(estado, dict) or any(c not in estado for c in CAMPOS_ESTADO)
            or not isinstance(estado["rodadas"], list) or not isinstance(estado["limpas_seguidas"], int)
            or isinstance(estado["limpas_seguidas"], bool)):
        raise EstadoIlegivel("o estado da ideia está incompleto ou com tipo errado")
    return estado


def _porteiro_gravar(pasta: Path, arquivos: dict) -> dict:
    """Único ponto de escrita da construção: grava dentro de pasta/construcao e devolve as impressões."""
    raiz = pasta / PASTA_CONSTRUCAO
    impressoes = {}
    for caminho in sorted(arquivos):
        conteudo = arquivos[caminho]
        dados = conteudo.encode("utf-8") if isinstance(conteudo, str) else bytes(conteudo)
        destino = raiz / caminho
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(dados)
        impressoes[caminho] = hashlib.sha256(dados).hexdigest()
    return impressoes


def _fechar(pasta: Path, estado: dict, registro: dict) -> dict:
    estado["rodadas"].append(registro)
    if registro["veredito"] == APROVADO:
        estado["limpas_seguidas"] += 1
    elif registro["veredito"] == REPROVADO:
        estado["limpas_seguidas"] = 0
    # sem_prova: nem rodada limpa nem falha de código; a contagem fica como estava
    estado["ponto"] = "em_rodadas"
    _gravar_estado(pasta, estado)
    return registro


def _devolver_fichas(estado: dict, emprestadas: list[str], numero: int, veredito: str) -> None:
    for ficha in emprestadas:
        ponte.devolver(estado["biblioteca"], ficha, "funcionou" if veredito == APROVADO else "falhou",
                       f"rodada {numero} fechou como {veredito}")


def executar_rodada(pasta: Any, construtor: Callable, julgador: Callable, *, escopo: Any = None,
                    indice_fichas: Any = None, teto_palavras: Any = None, teto_custo_usd: Any = None,
                    conjunto: Any = None, impressao_conjunto: Any = None) -> dict:
    """Uma rodada completa, na ordem fechada: escopo, construção, escopo da escrita, segurança, julgamento,
    porteira do vazio, conjunto escondido, registro da escrita pelo Porteiro e veredito gravado com a prova.

    conjunto: caminho do conjunto escondido (fora da pasta da ideia). Declarado, o motor o lê com a impressão
    digital conferida, entrega os casos só ao julgador (nunca ao construtor), julga julgamento["resultados"]
    (identificador -> booleano) depois da porteira do vazio e grava só total, aprovados e falhas por identificador.
    Sem conjunto declarado a rodada fecha sem_prova com o motivo conjunto_ausente, antes de construir."""
    pasta = Path(pasta)
    estado = ler_estado(pasta)
    if not callable(construtor) or not callable(julgador):
        raise FuncaoInvalida("construtor e julgador devem ser funções")
    if escopo is None:
        raise EscopoNaoDeclarado("declare o escopo positivo antes da construção")
    escopo_valido = escopo_mod.validar_escopo(escopo)  # antes de construir
    numero = len(estado["rodadas"]) + 1
    emprestadas: list[str] = []
    fichas: list[dict] = []
    if indice_fichas is not None:
        if estado.get("biblioteca") is None:
            estado["biblioteca"] = ponte.criar_registro(indice_fichas)
        fichas = [c["ficha"] for c in ponte.buscar_por_problema(indice_fichas, estado["ideia"], LIMITE_FICHAS)]
        for ficha in fichas:
            try:
                ponte.emprestar(estado["biblioteca"], ficha["id"], f"rodada-{numero}")
                emprestadas.append(ficha["id"])
            except ponte.FichaJaEmprestada:
                pass
    registro = {"numero": numero, "veredito": None, "limpa": False, "motivos": [], "prova": {},
                "fichas": [f["id"] for f in fichas]}
    casos_conjunto = None
    erro_conjunto = None
    if conjunto is not None:
        try:
            casos_conjunto = conjunto_mod.ler_conjunto(conjunto, impressao_conjunto)
        except conjunto_mod.ConjuntoErro as exc:  # só o tipo do erro vai para o estado, nunca o conteúdo
            erro_conjunto = type(exc).__name__
    inicio = time.monotonic()

    def encerrar(veredito: str, motivos: list, prova: dict | None = None) -> dict:
        registro.update(veredito=veredito, limpa=veredito == APROVADO, motivos=motivos)
        if prova:
            registro["prova"].update(prova)
        _devolver_fichas(estado, emprestadas, numero, veredito)
        return _fechar(pasta, estado, registro)

    if conjunto is None:
        registro["conjunto_escondido"] = {"veredito": SEM_PROVA, "motivo": "conjunto_ausente"}
        return encerrar(SEM_PROVA, [{"motivo": "conjunto_ausente", "detalhe": "rodada sem conjunto escondido declarado"}])
    if erro_conjunto is not None:
        registro["conjunto_escondido"] = {"veredito": SEM_PROVA, "motivo": erro_conjunto}
        return encerrar(SEM_PROVA, [{"motivo": "conjunto_escondido_inutilizavel", "erro": erro_conjunto}])
    contexto = {"ideia": estado["ideia"], "rodada": numero, "escopo": dict(escopo_valido), "fichas": fichas}
    try:
        resultado = construtor(contexto)
    except Exception as exc:  # o construtor é código de fora: só o tipo do erro vai para o estado
        return encerrar(SEM_PROVA, [{"motivo": "construtor_falhou", "detalhe": type(exc).__name__}])
    if not isinstance(resultado, dict) or not isinstance(resultado.get("arquivos"), dict):
        return encerrar(SEM_PROVA, [{"motivo": "construcao_nao_interpretavel"}])
    arquivos = resultado["arquivos"]
    try:
        porteira.conferir_construcao(arquivos)
    except (porteira.ConstrucaoVazia, porteira.ArquivoVazio) as exc:
        return encerrar(REPROVADO, [{"motivo": "reprovada_na_porteira", "erro": type(exc).__name__}])
    except porteira.PorteiraErro as exc:
        return encerrar(SEM_PROVA, [{"motivo": "construcao_nao_interpretavel", "erro": type(exc).__name__}])
    fora = escopo_mod.conferir_escrita(list(arquivos), escopo_valido, raiz=pasta / PASTA_CONSTRUCAO)
    if fora:
        _devolver_fichas(estado, emprestadas, numero, REPROVADO)
        _gravar_estado(pasta, estado)
        raise EscritaForaDoEscopo(fora)
    try:
        seguranca.conferir_escrita_segura(arquivos)
    except seguranca.SegredoEncontrado:
        _devolver_fichas(estado, emprestadas, numero, REPROVADO)
        _gravar_estado(pasta, estado)
        raise
    try:
        entrada = {"arquivos": dict(arquivos)}
        if casos_conjunto is not None:
            entrada["casos"] = [dict(c) for c in casos_conjunto]  # só o julgador vê os casos
        julgamento = julgador(entrada)
    except Exception as exc:
        return encerrar(SEM_PROVA, [{"motivo": "julgador_falhou", "detalhe": type(exc).__name__}])
    if not isinstance(julgamento, dict):
        return encerrar(SEM_PROVA, [{"motivo": "julgamento_nao_interpretavel"}])
    falhas = julgamento.get("falhas") or []
    if not isinstance(falhas, list) or not all(isinstance(f, str) and f.strip() for f in falhas):
        return encerrar(SEM_PROVA, [{"motivo": "julgamento_nao_interpretavel", "detalhe": "falhas"}])
    medicao = {"tempo_ms": int((time.monotonic() - inicio) * 1000), "origem": "governanta"}
    casos_da_porteira = casos_conjunto if casos_conjunto is not None else julgamento.get("conjunto_escondido")
    veredito_porteira = porteira.veredito_da_porteira(arquivos, casos_da_porteira, medicao)
    motivos = [{"motivo": m["erro"], "lado": m["lado"]} for m in veredito_porteira["motivos"]]
    if veredito_porteira["estado"] != porteira.APROVADO:
        estado_final = SEM_PROVA if veredito_porteira["estado"] == porteira.SEM_PROVA else REPROVADO
        return encerrar(estado_final, motivos, {"medicao": medicao})
    if casos_conjunto is not None:
        resultados = julgamento.get("resultados")
        if not isinstance(resultados, dict):
            registro["conjunto_escondido"] = {"veredito": SEM_PROVA, "motivo": "resultados_nao_interpretaveis"}
            return encerrar(SEM_PROVA, [{"motivo": "julgamento_nao_interpretavel", "detalhe": "resultados"}], {"medicao": medicao})
        julgado = conjunto_mod.julgar_com_conjunto(casos_conjunto, resultados)
        registro["conjunto_escondido"] = {"veredito": julgado["veredito"], "total": julgado["total"],
                                          "aprovados": julgado["aprovados"],
                                          "falhas": [{"id": f["id"], "motivo": f["motivo"]} for f in julgado["falhas"]]}
        if julgado["veredito"] != conjunto_mod.APROVADO:
            return encerrar(REPROVADO, [{"motivo": "conjunto_escondido_reprovado", "detalhe": f"{len(julgado['falhas'])} falha(s)"}],
                            {"medicao": medicao})
    else:
        raise AssertionError("conjunto ausente já encerrou a rodada")
    impressoes = _porteiro_gravar(pasta, arquivos)
    prova = {"arquivos": impressoes, "casos": [c["id"] for c in (casos_conjunto if casos_conjunto is not None
                                                                 else julgamento["conjunto_escondido"])],
             "medicao": medicao, "falhas": list(falhas)}
    declaracoes = resultado.get("declaracoes")
    if declaracoes is not None:
        fechamento = custo.fechar_rodada(declaracoes)
        registro["orcamento"] = {"fechamento": fechamento}
        if teto_palavras is not None:
            decisao = custo.conferir_teto(fechamento, teto_palavras, teto_custo_usd)
            registro["orcamento"]["decisao"] = decisao
            if decisao["decisao"] == custo.CORTE:
                estado["corte_proximo"] = True
    if falhas:
        return encerrar(REPROVADO, [{"motivo": "falha_confirmada", "detalhe": f} for f in falhas], prova)
    return encerrar(APROVADO, [], prova)


def resumo(pasta: Any) -> dict:
    """Resumo em linguagem simples: ponto atual, rodadas fechadas, limpas seguidas e próximo passo."""
    estado = ler_estado(pasta)
    rodadas = estado["rodadas"]
    ponto = "ideia criada, nenhuma rodada ainda" if not rodadas else f"em rodadas, a última foi a {len(rodadas)}"
    if estado.get("corte_proximo"):
        passo = "O orçamento estourou: o próximo disparo está cortado até alguém liberar."
    elif not rodadas:
        passo = "Rode a primeira rodada com: fusion rodada"
    else:
        ultima = rodadas[-1]
        if ultima["veredito"] == SEM_PROVA:
            passo = "A última rodada ficou sem prova (não conta como limpa nem como falha). Rode de novo com construção, conjunto escondido e medição completos."
        elif ultima["veredito"] == REPROVADO:
            passo = "A última rodada reprovou. Corrija a construção e rode de novo."
        else:
            passo = "A última rodada fechou limpa. Continue rodando até completar as passagens limpas."
    texto = (f"Ideia: {estado['ideia']}\nPonto: {ponto}\nRodadas fechadas: {len(rodadas)}\n"
             f"Rodadas limpas seguidas: {estado['limpas_seguidas']}\nPróximo passo: {passo}")
    return {"ponto": ponto, "rodadas_fechadas": len(rodadas), "limpas_seguidas": estado["limpas_seguidas"],
            "proximo_passo": passo, "texto": texto}
