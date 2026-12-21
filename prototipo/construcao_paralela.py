"""
ITEM 1 — Paralelo por arquivo na construção da Governanta.
Biblioteca padrão somente (concurrent.futures.ThreadPoolExecutor).

Garante:
- Divisão de pacote grande em construções menores (lotes por módulo/arquivo).
- Ordenação de modelos: mais forte primeiro em pacotes difíceis, com custo medido decidindo em empate/fácil.
- Reparo guiado por testes com até 3 tentativas por modelo e queda para o próximo saudável.
- Escopo positivo: recusa arquivo fora de `arquivos_permitidos`.
- Gravação exclusivamente pela porta do Porteiro (callback `gravar_porteiro`).
- Ponto de salvamento por tentativa (callback `salvar_ponto`).
- Tempo medido por etapa/arquivo.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Set

try:
    from prototipo.custo_medido import MedidorCustoRodada, TetoExcedidoError
except ImportError:
    try:
        from custo_medido import MedidorCustoRodada, TetoExcedidoError
    except ImportError:
        # Sob "python -I prototipo/governanta_github.py" nem o pacote nem a
        # pasta do script estao no caminho: carrega o irmao pelo arquivo.
        import importlib.util as _ilu
        import sys as _sys
        from pathlib import Path as _Path

        _spec = _ilu.spec_from_file_location(
            "custo_medido", _Path(__file__).resolve().parent / "custo_medido.py"
        )
        _mod = _ilu.module_from_spec(_spec)
        _sys.modules.setdefault("custo_medido", _mod)
        _spec.loader.exec_module(_mod)
        MedidorCustoRodada = _mod.MedidorCustoRodada
        TetoExcedidoError = _mod.TetoExcedidoError


@dataclass(frozen=True)
class ModeloCandidato:
    nome: str
    forca: int  # maior = mais forte
    custo_estimado_usd: float
    saudavel: bool = True


def ordenar_modelos(
    modelos: Sequence[ModeloCandidato],
    *,
    dificuldade: str = "normal",
) -> List[ModeloCandidato]:
    """
    Filtra apenas modelos saudáveis e ordena:
    - dificuldade == 'dificil': mais forte primeiro, depois menor custo estimado.
    - demais casos: menor custo estimado primeiro, depois mais forte.
    """
    saudaveis = [m for m in modelos if m.saudavel]
    if str(dificuldade).strip().lower() in {"dificil", "difícil", "alta"}:
        return sorted(saudaveis, key=lambda m: (-m.forca, m.custo_estimado_usd, m.nome))
    return sorted(saudaveis, key=lambda m: (m.custo_estimado_usd, -m.forca, m.nome))


def dividir_pacote_em_lotes(arquivos: Sequence[str], tamanho_max_lote: int = 3) -> List[List[str]]:
    """Divide pacotes grandes em construções menores, mantendo ordem determinística."""
    if tamanho_max_lote <= 0:
        raise ValueError(f"tamanho_max_lote deve ser > 0, recebido {tamanho_max_lote!r}")
    limpos = [str(a).strip() for a in arquivos if str(a).strip()]
    return [limpos[i : i + tamanho_max_lote] for i in range(0, len(limpos), tamanho_max_lote)]


def _construir_um_arquivo(
    arquivo: str,
    modelos_ordenados: Sequence[ModeloCandidato],
    *,
    chamar_modelo: Callable[[ModeloCandidato, str, int, Optional[str]], Dict[str, Any]],
    testar_arquivo: Callable[[str, str], tuple[bool, str]],
    salvar_ponto: Callable[[Dict[str, Any]], None],
    medidor: MedidorCustoRodada,
    tentativas_por_modelo: int = 3,
) -> Dict[str, Any]:
    """
    Executa até `tentativas_por_modelo` (padrão 3) com reparo guiado por testes.
    Se falhar nas 3 tentativas de um modelo, cai para o próximo saudável.
    Grava ponto de salvamento a cada tentativa e mede custo e tempo.
    """
    t0 = time.perf_counter()
    erro_anterior: Optional[str] = None
    tentativas_log: List[Dict[str, Any]] = []

    for modelo in modelos_ordenados:
        for tentativa in range(1, tentativas_por_modelo + 1):
            t_chamada = time.perf_counter()
            resposta = chamar_modelo(modelo, arquivo, tentativa, erro_anterior)
            elapsed_ms = int((time.perf_counter() - t_chamada) * 1000)

            conteudo = str(resposta.get("conteudo") or "")
            medidor.registrar_chamada(
                etapa=f"construcao:{arquivo}",
                modelo=modelo.nome,
                arquivo=arquivo,
                fichas_entrada=resposta.get("fichas_entrada"),
                fichas_saida=resposta.get("fichas_saida"),
                custo_usd=resposta.get("custo_usd"),
            )

            if not conteudo.strip():
                passou, diagnostico = False, "resposta_vazia"
            else:
                passou, diagnostico = testar_arquivo(arquivo, conteudo)

            ponto = {
                "arquivo": arquivo,
                "modelo": modelo.nome,
                "tentativa": tentativa,
                "passou": bool(passou),
                "diagnostico": str(diagnostico or ""),
                "elapsed_ms": elapsed_ms,
            }
            salvar_ponto(ponto)
            tentativas_log.append(ponto)

            if passou:
                return {
                    "arquivo": arquivo,
                    "ok": True,
                    "modelo": modelo.nome,
                    "conteudo": conteudo,
                    "tentativas": tentativas_log,
                    "elapsed_ms": int((time.perf_counter() - t0) * 1000),
                }

            erro_anterior = diagnostico or "teste_falhou"
            # Se a resposta veio vazia, cai logo para o próximo modelo saudável
            if diagnostico == "resposta_vazia":
                break

    return {
        "arquivo": arquivo,
        "ok": False,
        "modelo": None,
        "conteudo": None,
        "tentativas": tentativas_log,
        "elapsed_ms": int((time.perf_counter() - t0) * 1000),
    }


def executar_construcao_paralela(
    *,
    arquivos_alvo: Sequence[str],
    arquivos_permitidos: Set[str],
    modelos: Sequence[ModeloCandidato],
    chamar_modelo: Callable[[ModeloCandidato, str, int, Optional[str]], Dict[str, Any]],
    testar_arquivo: Callable[[str, str], tuple[bool, str]],
    gravar_porteiro: Callable[[Dict[str, str]], Any],
    salvar_ponto: Callable[[Dict[str, Any]], None],
    medidor: MedidorCustoRodada,
    dificuldade: str = "normal",
    max_workers: int = 4,
    tentativas_por_modelo: int = 3,
) -> Dict[str, Any]:
    """
    Executa a construção em paralelo por arquivo e só grava pela porta do Porteiro
    depois que todos os arquivos passarem e a junção for conferida.
    """
    t0 = time.perf_counter()
    permitidos = {str(a).strip() for a in arquivos_permitidos if str(a).strip()}
    alvo = [str(a).strip() for a in arquivos_alvo if str(a).strip()]

    if not alvo:
        raise ValueError("Lista de arquivos_alvo não pode ser vazia.")

    fora_escopo = sorted(set(alvo) - permitidos)
    if fora_escopo:
        raise PermissionError(
            f"Escopo positivo violado — arquivo(s) fora de arquivos_permitidos: {', '.join(fora_escopo)}"
        )

    modelos_ordenados = ordenar_modelos(modelos, dificuldade=dificuldade)
    if not modelos_ordenados:
        raise RuntimeError("Nenhum modelo saudável disponível para construção.")

    resultados: Dict[str, Dict[str, Any]] = {}
    teto_estourado: Optional[str] = None

    with ThreadPoolExecutor(max_workers=max(1, min(max_workers, len(alvo)))) as pool:
        futuros = {
            pool.submit(
                _construir_um_arquivo,
                arq,
                modelos_ordenados,
                chamar_modelo=chamar_modelo,
                testar_arquivo=testar_arquivo,
                salvar_ponto=salvar_ponto,
                medidor=medidor,
                tentativas_por_modelo=tentativas_por_modelo,
            ): arq
            for arq in alvo
        }
        for fut in as_completed(futuros):
            arq = futuros[fut]
            try:
                resultados[arq] = fut.result()
            except TetoExcedidoError as exc:
                teto_estourado = str(exc)
                resultados[arq] = {
                    "arquivo": arq,
                    "ok": False,
                    "modelo": None,
                    "conteudo": None,
                    "tentativas": [],
                    "erro": teto_estourado,
                    "elapsed_ms": 0,
                }

    ordenados = {k: resultados[k] for k in sorted(resultados.keys())}
    todos_ok = (teto_estourado is None) and all(r.get("ok") is True for r in ordenados.values())

    gravado = False
    if todos_ok:
        pacote_escrita = {arq: str(r["conteudo"]) for arq, r in ordenados.items()}
        gravar_porteiro(pacote_escrita)
        gravado = True

    return {
        "ok": todos_ok,
        "gravado_pelo_porteiro": gravado,
        "teto_excedido": teto_estourado,
        "elapsed_ms_total": int((time.perf_counter() - t0) * 1000),
        "arquivos": ordenados,
        "custo": medidor.resumo(),
    }
