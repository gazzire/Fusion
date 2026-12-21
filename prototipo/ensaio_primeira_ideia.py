"""
Ensaio da primeira ideia real de ponta a ponta — FUSION (biblioteca padrão somente).
Nenhuma peça nova além das seis do FUSION; toda escrita pelo Porteiro;
estado com dono único; a palavra proibida para o dono não aparece em nenhum texto.

Fluxo:
  1. Descoberta
  2. Especificação aprovada
  3. Plantio
  4. Acompanhamento (construção rápida com gravação incremental pelo Porteiro)
  5. Veredito com os dois portões
  6. Entrega com instruções de uso, custo medido e relatório final gravado pelo Porteiro
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

def _carregar_irmao(nome):
    import importlib
    try:
        return importlib.import_module(f"prototipo.{nome}")
    except ImportError:
        try:
            return importlib.import_module(nome)
        except ImportError:
            import importlib.util as _ilu
            import sys as _sys
            from pathlib import Path as _Path
            _spec = _ilu.spec_from_file_location(nome, _Path(__file__).resolve().parent / f"{nome}.py")
            _mod = _ilu.module_from_spec(_spec)
            _sys.modules.setdefault(nome, _mod)
            _spec.loader.exec_module(_mod)
            return _mod


_rapida = _carregar_irmao("governanta_rodada_rapida")
OrcamentoEtapa = _rapida.OrcamentoEtapa
executar_construcao_governanta = _rapida.executar_construcao_governanta
PorteiroIncremental = _carregar_irmao("porteiro_incremental").PorteiroIncremental


def _exemplo_app_simples() -> Dict[str, str]:
    """Aplicativo simples de exemplo: lista de tarefas local em biblioteca padrão."""
    return {
        "app_tarefas.py": (
            '"""Aplicativo simples de lista de tarefas (biblioteca padrão somente)."""\n'
            'from __future__ import annotations\n\n'
            'def adicionar_tarefa(lista: list[str], titulo: str) -> list[str]:\n'
            '    limpo = titulo.strip()\n'
            '    if not limpo:\n'
            '        raise ValueError("Titulo vazio")\n'
            '    return [*lista, limpo]\n\n'
            'def listar_tarefas(lista: list[str]) -> str:\n'
            '    if not lista:\n'
            '        return "Nenhuma tarefa cadastrada."\n'
            '    return "\n".join(f"{i}. {t}" for i, t in enumerate(lista, 1))\n'
        ),
        "test_app_tarefas.py": (
            'import unittest\n'
            'from app_tarefas import adicionar_tarefa, listar_tarefas\n\n'
            'class TestAppTarefas(unittest.TestCase):\n'
            '    def test_fluxo(self):\n'
            '        itens = adicionar_tarefa([], "Revisar entrega")\n'
            '        self.assertEqual(listar_tarefas(itens), "1. Revisar entrega")\n\n'
            'if __name__ == "__main__":\n'
            '    unittest.main()\n'
        ),
    }


def executar_ensaio_primeira_ideia(
    raiz_pacote: Path,
    rodada_id: str = "ensaio-ideia-001",
    modelos: Optional[List[str]] = None,
    invocar_fn: Optional[Callable[[str, str], str]] = None,
    julgar_fn: Optional[Callable[[str, Dict[str, Any]], Dict[str, Any]]] = None,
    medir_custo_fn: Optional[Callable[[Dict[str, Any]], float]] = None,
    orcamento: Optional[OrcamentoEtapa] = None,
) -> Dict[str, Any]:
    """
    Executa as 6 etapas da primeira ideia real e grava o relatório final pelo Porteiro.
    """
    t0 = time.monotonic()
    arquivos_app = _exemplo_app_simples()
    lista_modelos = modelos or ["modelo-local-01", "modelo-local-02"]
    invocar = invocar_fn or (lambda _m, prompt: prompt)
    julgar = julgar_fn or (
        lambda _rid, _recibo: {
            "veredito": "aprovado",
            "portao_1_ok": True,
            "portao_2_ok": True,
            "falhas": [],
        }
    )
    medir_custo = medir_custo_fn or (lambda res: round(0.0012 * len(res.get("gravados_agora", [])), 6))
    orc = orcamento or OrcamentoEtapa(chamada_modelo_s=5.0, construcao_arquivo_s=10.0, rodada_total_s=60.0)

    etapas: List[Dict[str, Any]] = []

    # 1. Descoberta
    descoberta = {
        "ideia": "Aplicativo simples de lista de tarefas em Python sem dependências externas",
        "problema": "Anotar e listar tarefas diárias pelo terminal de forma direta",
        "restricao": "biblioteca padrão somente",
    }
    etapas.append({"etapa": "1_descoberta", "status": "concluida", "dados": descoberta})

    # 2. Especificação aprovada
    especificacao = {
        "aprovada": True,
        "arquivos": list(arquivos_app.keys()),
        "criterio_aceitacao": "Adicionar tarefa valida e listar numerado com zero falha nos testes",
    }
    etapas.append({"etapa": "2_especificacao_aprovada", "status": "concluida", "dados": especificacao})

    # 3. Plantio (Porteiro como dono único do estado)
    arquivos_esperados = [*arquivos_app.keys(), "INSTRUCOES_DE_USO.md", "RELATORIO_ENTREGA.json"]
    porteiro = PorteiroIncremental(raiz_pacote, rodada_id, arquivos_esperados)
    porteiro.marcar_etapa("plantio")
    etapas.append({"etapa": "3_plantio", "status": "concluida", "arquivos_esperados": arquivos_esperados})

    # 4. Acompanhamento (construção rápida dos arquivos do aplicativo)
    res_construcao = executar_construcao_governanta(
        porteiro=porteiro,
        tarefas_arquivos=arquivos_app,
        modelos=lista_modelos,
        invocar_fn=invocar,
        orcamento=orc,
        max_arquivos_paralelos=2,
    )
    custo_usd = float(medir_custo(res_construcao))
    etapas.append({
        "etapa": "4_acompanhamento",
        "status": "concluida" if not res_construcao["falhas"] else "falhou",
        "duracao_s": res_construcao["duracao_s"],
        "gravados": res_construcao["gravados_agora"],
        "custo_usd": custo_usd,
    })

    # 5. Veredito com os dois portões
    recibo_parcial = porteiro.estado_snapshot()
    veredito = julgar(rodada_id, recibo_parcial)
    portoes_ok = bool(veredito.get("portao_1_ok") and veredito.get("portao_2_ok"))
    porteiro.marcar_etapa("veredito_dois_portoes")
    etapas.append({
        "etapa": "5_veredito_dois_portoes",
        "status": "aprovado" if portoes_ok else "reprovado",
        "portao_1_ok": bool(veredito.get("portao_1_ok")),
        "portao_2_ok": bool(veredito.get("portao_2_ok")),
        "falhas": list(veredito.get("falhas") or []),
    })

    # 6. Entrega com instruções de uso e relatório final gravado pelo Porteiro
    instrucoes = (
        "# Aplicativo de Lista de Tarefas — Instruções de Uso\n\n"
        "Requisitos: Python 3.10+ (biblioteca padrão somente).\n\n"
        "1. Importe `adicionar_tarefa` e `listar_tarefas` de `app_tarefas.py`.\n"
        "2. Rode os testes: `python -m unittest test_app_tarefas.py -v`.\n"
    )
    porteiro.gravar_arquivo("INSTRUCOES_DE_USO.md", instrucoes, "operador-fusion", 0.0)
    etapas.append({
        "etapa": "6_entrega",
        "status": "concluida" if (portoes_ok and not res_construcao["falhas"]) else "incompleta",
        "arquivos_entrega": ["INSTRUCOES_DE_USO.md", "RELATORIO_ENTREGA.json"],
    })

    duracao_total_s = round(time.monotonic() - t0, 4)
    relatorio_final: Dict[str, Any] = {
        "rodada_id": rodada_id,
        "entregue": bool(portoes_ok and not res_construcao["falhas"]),
        "duracao_total_s": duracao_total_s,
        "custo_usd": custo_usd,
        "veredito": veredito,
        "etapas": etapas,
    }
    porteiro.gravar_arquivo(
        "RELATORIO_ENTREGA.json",
        json.dumps(relatorio_final, indent=2, ensure_ascii=False),
        "operador-fusion",
        duracao_total_s,
    )
    porteiro.marcar_etapa("entrega_concluida")
    return relatorio_final
