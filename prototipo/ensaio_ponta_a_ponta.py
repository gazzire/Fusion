"""Ensaio local de ponta a ponta do ciclo da FUSION, com construtor e julgador FALSOS.

Biblioteca padrão apenas, sem rede e sem chave. Junta motor, plano de
Engenharia, escopo positivo, porteira do vazio, orçamento, segurança, ponte da
biblioteca e conjunto escondido sobre uma ideia de ensaio. O construtor e o
julgador usados aqui são FALSOS e declarados como tais. O ensaio escreve somente
na pasta de ensaio declarada. O resultado esperado é conhecido antes de rodar.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from gift_fusion import biblioteca_ponte as ponte  # noqa: E402
from gift_fusion import conjunto_escondido as conjunto_mod  # noqa: E402
from gift_fusion import custo_guardrail as custo  # noqa: E402
from gift_fusion import motor  # noqa: E402
from gift_fusion import porteira_vazio, seguranca_enxuta  # noqa: E402,F401


def _carregar(nome: str):
    spec = importlib.util.spec_from_file_location(f"_ensaio_{nome}", Path(__file__).with_name(f"{nome}.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


plano_mod = _carregar("engenharia_plano")

FALSOS = ("construtor_falso_limpo", "construtor_falso_vazio", "construtor_falso_nao_interpretavel", "julgador_falso")
MARCA_CASOS = "ENTRADA-ESCONDIDA-DO-ENSAIO"
PACOTE = {
    "id": "ensaio-1", "tipo": "correcao", "problema": "a porteira do vazio deixa construcao vazia passar como limpa",
    "tarefas": [
        {"id": "t1", "descricao": "recusar construcao vazia na porteira", "arquivos": ["gift_fusion/porteira_vazio.py"],
         "simbolos": ["gift_fusion/porteira_vazio.py::conferir_construcao"], "fichas": ["FE-1"]},
        {"id": "t2", "descricao": "ligar a recusa no motor", "arquivos": ["gift_fusion/motor.py"],
         "simbolos": ["gift_fusion/motor.py::executar_rodada"], "depende_de": ["t1"]}],
    "fugas": [{"id": "fuga1", "descricao": "construcao vazia passa como limpa"},
              {"id": "fuga2", "descricao": "arquivo so com espacos passa como limpo"}],
    "invariantes": ["vazio nunca aprova", "sem_prova nao e rodada limpa"], "limites": ["nao mexer fora dos arquivos do plano"]}
INDICE = [
    {"id": "FE-1", "problema": "a porteira do vazio deixa construcao vazia passar como limpa", "licenca": "livre", "usos_provados": 1},
    {"id": "FE-2", "problema": "cache de preparacao compartilhada do juiz", "licenca": "mit"},
    {"id": "FE-3", "problema": "construcao vazia e arquivo so com espacos", "licenca": "proprietaria"}]
CASOS = [
    {"id": "ce1", "criterio_aprovacao": "construcao vazia reprova", "entrada": MARCA_CASOS, "esperado": "reprovado"},
    {"id": "ce2", "criterio_aprovacao": "construcao cheia aprova", "entrada": "x", "esperado": "aprovado"}]
ESPERADO = {
    "vereditos": ["aprovado", "reprovado", "sem_prova"], "limpas": [True, False, False],
    "motivos": ["", "reprovada_na_porteira", "construcao_nao_interpretavel"], "limpas_seguidas": 0,
    "pronto": {"pronto": False, "motivo": "ultima_rodada_nao_limpa"}}


class EnsaioErro(Exception):
    """Base das recusas do ensaio."""


class EnsaioInvalido(EnsaioErro):
    pass


class EnsaioNaoMontado(EnsaioErro):
    pass


class EnsaioJaRodado(EnsaioErro):
    pass


class PlanoDoEnsaioReprovado(EnsaioErro):
    pass


class RelatorioInvalido(EnsaioErro):
    pass


def _pasta(pasta: Any) -> Path:
    if not isinstance(pasta, (str, Path)) or not str(pasta).strip():
        raise EnsaioInvalido("pasta de ensaio não declarada")
    return Path(pasta)


def _escrever_json(caminho: Path, dados: Any) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def montar_ensaio(pasta: Any) -> dict:
    """Cria a ideia de ensaio, o pacote de correção, o índice de fichas e o conjunto escondido fora da pasta da ideia."""
    pasta = _pasta(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    ideia = pasta / "ideia"
    motor.criar_ideia(ideia, "ideia de ensaio: porteira do vazio", raiz=pasta)
    _escrever_json(pasta / "pacote" / "pacote.json", PACOTE)
    _escrever_json(pasta / "biblioteca" / "indice.json", INDICE)
    impressao = conjunto_mod.criar_conjunto(pasta / "guarda" / "conjunto.json", CASOS, pasta_ideia=ideia)
    _escrever_json(pasta / "ensaio.json", {"versao": 1, "impressao_conjunto": impressao})
    return {"ideia": "ideia", "pacote": "pacote/pacote.json", "indice": "biblioteca/indice.json",
            "conjunto": "guarda/conjunto.json", "impressao_conjunto": impressao}


def _simbolos_reais() -> list[str]:
    reais = []
    for nome in ("porteira_vazio", "escopo_positivo", "seguranca_enxuta", "custo_guardrail", "biblioteca_ponte", "motor"):
        modulo = sys.modules[f"gift_fusion.{nome}"] if f"gift_fusion.{nome}" in sys.modules else __import__(f"gift_fusion.{nome}", fromlist=["x"])
        for atributo in dir(modulo):
            valor = getattr(modulo, atributo)
            if callable(valor) and not atributo.startswith("_") and getattr(valor, "__module__", None) == modulo.__name__:
                reais.append(f"gift_fusion/{nome}.py::{atributo}")
    return sorted(reais)


def construtor_falso_limpo(arquivos_do_plano: list[str], vistos: list):
    """FALSO: devolve arquivos de ensaio dentro do escopo, mais uma declaração de medição."""
    def construir(contexto):
        vistos.append(json.dumps(contexto, sort_keys=True))
        return {"arquivos": {a: "# arquivo de ensaio gerado pelo construtor FALSO\n" for a in arquivos_do_plano},
                "declaracoes": [custo.declarar_medicao("governanta", 120, 40, 1, 0.5, None, "assinatura")]}
    return construir


def construtor_falso_vazio(vistos: list):
    """FALSO: devolve uma construção vazia."""
    def construir(contexto):
        vistos.append(json.dumps(contexto, sort_keys=True))
        return {"arquivos": {}}
    return construir


def construtor_falso_nao_interpretavel(vistos: list):
    """FALSO: devolve algo que não é uma construção."""
    def construir(contexto):
        vistos.append(json.dumps(contexto, sort_keys=True))
        return None
    return construir


def julgador_falso():
    """FALSO: recebe os casos do motor e aprova todos, sem julgar de verdade."""
    def julgar(entrada):
        return {"resultados": {c["id"]: True for c in entrada.get("casos", [])}, "falhas": []}
    return julgar


def rodar_ensaio(pasta: Any) -> dict:
    """Executa as três rodadas declaradas com construtor e julgador falsos e devolve o relatório."""
    pasta = _pasta(pasta)
    if not (pasta / "ensaio.json").is_file() or not (pasta / "ideia" / motor.ARQUIVO_ESTADO).is_file():
        raise EnsaioNaoMontado("monte o ensaio antes de rodar")
    ideia = pasta / "ideia"
    if motor.ler_estado(ideia)["rodadas"]:
        raise EnsaioJaRodado("esta pasta de ensaio já foi rodada; monte uma nova")
    meta = json.loads((pasta / "ensaio.json").read_text(encoding="utf-8"))
    casos = conjunto_mod.ler_conjunto(pasta / "guarda" / "conjunto.json", meta["impressao_conjunto"])
    indice = ponte.carregar_indice(pasta / "biblioteca" / "indice.json")
    pacote = json.loads((pasta / "pacote" / "pacote.json").read_text(encoding="utf-8"))
    fichas = [c["ficha"] for c in ponte.buscar_por_problema(indice, pacote["problema"], 3)]
    plano = plano_mod.montar_plano(pacote, fichas, _simbolos_reais())
    recusas = plano_mod.conferir_plano(plano, fichas, _simbolos_reais())
    if recusas:
        raise PlanoDoEnsaioReprovado(f"o plano do ensaio foi recusado: {[r['recusa'] for r in recusas]}")
    escopo = plano_mod.escopo_do_plano(plano)
    vistos: list[str] = []
    rodadas_def = [construtor_falso_limpo(plano["arquivos"], vistos), construtor_falso_vazio(vistos),
                   construtor_falso_nao_interpretavel(vistos)]
    for construtor in rodadas_def:
        motor.executar_rodada(ideia, construtor, julgador_falso(), escopo=escopo, indice_fichas=indice,
                              teto_palavras=1000, teto_custo_usd=None, conjunto=pasta / "guarda" / "conjunto.json",
                              impressao_conjunto=meta["impressao_conjunto"])
    estado = motor.ler_estado(ideia)
    historico = estado["biblioteca"]["historico"]
    dentro = False
    try:
        (pasta / "guarda" / "conjunto.json").resolve().relative_to(ideia.resolve())
        dentro = True
    except ValueError:
        pass
    return {
        "falsos": list(FALSOS),
        "plano": {"recusas": recusas, "arquivos": plano["arquivos"], "lacunas": plano_mod.lacunas_do_plano(plano),
                  "fichas": plano["fichas"]},
        "rodadas": [{"numero": r["numero"], "veredito": r["veredito"], "limpa": r["limpa"],
                     "motivos": [m.get("motivo") for m in r["motivos"]], "fichas": r["fichas"],
                     "prova": r["prova"], "conjunto": (r.get("conjunto_escondido") or {}).get("veredito"),
                     "orcamento": (r.get("orcamento", {}).get("decisao", {}) or {}).get("decisao")}
                    for r in estado["rodadas"]],
        "limpas_seguidas": estado["limpas_seguidas"],
        "pronto": conjunto_mod.avaliar_pronto(estado),
        "construtor_viu_conjunto": any(MARCA_CASOS in v for v in vistos),
        "conjunto": {"casos": len(casos), "fora_da_ideia": not dentro},
        "emprestimos": {"total": len(historico), "abertos": sum(1 for e in historico if e["estado"] == "aberto")},
    }


def conferir_ensaio(relatorio: Any) -> list[dict]:
    """Confere o relatório contra o esperado declarado. Lista vazia é o único caso de ensaio aprovado."""
    if not isinstance(relatorio, dict) or not isinstance(relatorio.get("rodadas"), list):
        raise RelatorioInvalido("relatório inválido: faltam as rodadas")
    divergencias: list[dict] = []

    def comparar(campo: str, esperado: Any, obtido: Any) -> None:
        if esperado != obtido:
            divergencias.append({"campo": campo, "esperado": esperado, "obtido": obtido})

    rodadas = relatorio["rodadas"]
    comparar("vereditos", ESPERADO["vereditos"], [r.get("veredito") for r in rodadas if isinstance(r, dict)])
    comparar("limpas", ESPERADO["limpas"], [r.get("limpa") for r in rodadas if isinstance(r, dict)])
    comparar("motivos", ESPERADO["motivos"], [(r.get("motivos") or [""])[0] for r in rodadas if isinstance(r, dict)])
    comparar("limpas_seguidas", ESPERADO["limpas_seguidas"], relatorio.get("limpas_seguidas"))
    comparar("pronto", ESPERADO["pronto"], relatorio.get("pronto"))
    comparar("plano.recusas", [], (relatorio.get("plano") or {}).get("recusas"))
    comparar("construtor_viu_conjunto", False, relatorio.get("construtor_viu_conjunto"))
    comparar("conjunto.fora_da_ideia", True, (relatorio.get("conjunto") or {}).get("fora_da_ideia"))
    comparar("emprestimos.abertos", 0, (relatorio.get("emprestimos") or {}).get("abertos"))
    if rodadas and isinstance(rodadas[0], dict):
        r1 = rodadas[0]
        arquivos = (r1.get("prova") or {}).get("arquivos")
        ok = isinstance(arquivos, dict) and bool(arquivos) and all(isinstance(h, str) and re.fullmatch(r"[0-9a-f]{64}", h) for h in arquivos.values())
        comparar("rodada1.prova_arquivos_com_impressao", True, ok)
        comparar("rodada1.conjunto", "aprovado", r1.get("conjunto"))
        comparar("rodada1.orcamento", "aprovado", r1.get("orcamento"))
    comparar("falsos_declarados", list(FALSOS), relatorio.get("falsos"))
    return divergencias


def ensaio_aprovado(relatorio: Any) -> bool:
    return conferir_ensaio(relatorio) == []


def texto_relatorio(relatorio: dict, divergencias: list[dict]) -> str:
    """Texto do relatório: o que passou, o que reprovou, o que ficou sem prova, e a leitura do que o ensaio prova."""
    nomes = {"aprovado": "passou (rodada limpa)", "reprovado": "reprovou", "sem_prova": "ficou sem prova"}
    linhas = ["# Relatório do ensaio de ponta a ponta", "",
              "Construtor e julgador **falsos**, declarados no código: " + ", ".join(relatorio["falsos"]) + ".",
              "Sem rede e sem chave. Resultado esperado conhecido antes de rodar: uma rodada limpa, uma reprovada por construção vazia, uma sem_prova por construção não interpretável.", "",
              "## Desfecho de cada rodada"]
    for r in relatorio["rodadas"]:
        extra = f" — motivo: {r['motivos'][0]}" if r["motivos"] else ""
        linhas.append(f"- Rodada {r['numero']}: {nomes[r['veredito']]}{extra}.")
    linhas += ["", f"Rodadas limpas seguidas no fim: {relatorio['limpas_seguidas']}.",
               f"Declarar pronto: {relatorio['pronto']['pronto']} (motivo: {relatorio['pronto']['motivo']}).",
               f"Plano de Engenharia: {len(relatorio['plano']['recusas'])} recusa(s), fichas citadas {relatorio['plano']['fichas']}, lacunas {len(relatorio['plano']['lacunas'])}.",
               f"Conjunto escondido: {relatorio['conjunto']['casos']} casos, fora da pasta da ideia: {relatorio['conjunto']['fora_da_ideia']}; o construtor viu os casos: {relatorio['construtor_viu_conjunto']}.",
               f"Empréstimos da biblioteca: {relatorio['emprestimos']['total']}, abertos no fim: {relatorio['emprestimos']['abertos']}.", "",
               "## Conferência contra o esperado",
               "Nenhuma divergência: ensaio conferido." if not divergencias else
               "Divergências: " + "; ".join(f"{d['campo']} (esperado {d['esperado']!r}, obtido {d['obtido']!r})" for d in divergencias), "",
               "## O que o ensaio prova",
               "- Que motor, plano de Engenharia, escopo positivo, porteira do vazio, orçamento, segurança, ponte da biblioteca e conjunto escondido conversam entre si na ordem fechada, num ciclo local.",
               "- Que construção vazia reprova, construção não interpretável fica sem_prova e sem_prova não conta como rodada limpa nem como falha.",
               "- Que o conjunto escondido fica fora da pasta da ideia, o construtor não o recebe e o motor grava o veredito do conjunto na rodada.", "",
               "## O que o ensaio não prova",
               "- Nada sobre construtor ou julgador reais: os usados aqui são falsos e aprovam o que foi desenhado para aprovar.",
               "- Que a Governanta, a Sentinela ou o Porteiro do repositório (com rede e token) se comportam assim; o Porteiro aqui é a gravação local do motor.",
               "- Que o produto está pronto: duas rodadas limpas seguidas reais ainda são necessárias.", ""]
    return "\n".join(linhas)


if __name__ == "__main__":
    import tempfile

    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    with tempfile.TemporaryDirectory() as tmp:
        montar_ensaio(tmp)
        rel = rodar_ensaio(tmp)
    texto = texto_relatorio(rel, conferir_ensaio(rel))
    if destino:
        destino.write_text(texto, encoding="utf-8", newline="\n")
    print(texto)
