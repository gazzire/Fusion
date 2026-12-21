"""
Governanta — corrida paralela de modelos (primeiro saudável vence),
orçamento de tempo por etapa com corte e retomada pelo ponto de salvamento,
e gravação incremental delegada ao Porteiro.
Biblioteca padrão somente. Nenhuma peça nova além das seis do FUSION.
"""
from __future__ import annotations

import concurrent.futures
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from prototipo.porteiro_incremental import PorteiroIncremental
except ImportError:
    try:
        from porteiro_incremental import PorteiroIncremental
    except ImportError:
        # Sob "python -I prototipo/governanta_github.py" nem o pacote nem a
        # pasta do script estao no caminho: carrega o irmao pelo arquivo.
        import importlib.util as _ilu
        import sys as _sys
        from pathlib import Path as _Path

        _spec = _ilu.spec_from_file_location(
            "porteiro_incremental",
            _Path(__file__).resolve().parent / "porteiro_incremental.py")
        _mod = _ilu.module_from_spec(_spec)
        _sys.modules.setdefault("porteiro_incremental", _mod)
        _spec.loader.exec_module(_mod)
        PorteiroIncremental = _mod.PorteiroIncremental


@dataclass(frozen=True)
class OrcamentoEtapa:
    """Orçamento de tempo em segundos para cada etapa."""
    chamada_modelo_s: float = 12.0
    construcao_arquivo_s: float = 20.0
    rodada_total_s: float = 3000.0  # teto de 50 minutos


@dataclass(frozen=True)
class ResultadoChamada:
    modelo: str
    conteudo: str
    duracao_s: float


def chamar_primeiro_saudavel(
    modelos: List[str],
    invocar_fn: Callable[[str, str], str],
    prompt: str,
    timeout_s: float,
    saudavel_fn: Optional[Callable[[str], bool]] = None,
) -> ResultadoChamada:
    """
    Dispara todos os modelos em paralelo e retorna o PRIMEIRO resultado saudável.
    Cancela imediatamente os pendentes assim que o primeiro saudável vence.
    """
    if not modelos:
        raise ValueError("Lista de modelos vazia.")

    saudavel = saudavel_fn or (lambda resp: bool(resp and str(resp).strip()))
    inicio = time.monotonic()
    erros: List[str] = []

    executor = concurrent.futures.ThreadPoolExecutor(max_workers=len(modelos))
    try:
        futuros = {
            executor.submit(invocar_fn, modelo, prompt): modelo
            for modelo in modelos
        }
        for fut in concurrent.futures.as_completed(futuros, timeout=timeout_s):
            modelo = futuros[fut]
            try:
                resp = fut.result()
                if saudavel(resp):
                    dur = time.monotonic() - inicio
                    for pendente in futuros:
                        if not pendente.done():
                            pendente.cancel()
                    return ResultadoChamada(modelo=modelo, conteudo=resp, duracao_s=dur)
                erros.append(f"{modelo}: resposta vazia/nao saudavel")
            except Exception as exc:
                erros.append(f"{modelo}: {exc}")
    except concurrent.futures.TimeoutError:
        erros.append(f"timeout apos {timeout_s:.2f}s")
    finally:
        executor.shutdown(wait=False, cancel_futures=True)

    raise RuntimeError("Nenhum modelo saudavel respondeu: " + "; ".join(erros))


def executar_construcao_governanta(
    porteiro: PorteiroIncremental,
    tarefas_arquivos: Dict[str, str],
    modelos: List[str],
    invocar_fn: Callable[[str, str], str],
    orcamento: Optional[OrcamentoEtapa] = None,
    max_arquivos_paralelos: int = 4,
) -> Dict[str, Any]:
    """
    Executa a construção paralela por arquivo:
    - Pula arquivos já gravados no ponto de salvamento (retomada instantânea).
    - Em cada arquivo, chama os modelos em paralelo (primeiro saudável vence).
    - Grava cada arquivo no Porteiro imediatamente ao ficar pronto.
    - Respeita o orçamento por etapa e o teto total da rodada.
    """
    orc = orcamento or OrcamentoEtapa()
    t0 = time.monotonic()
    deadline_rodada = t0 + orc.rodada_total_s

    pendentes = porteiro.pendentes()
    pulados_por_checkpoint = [a for a in tarefas_arquivos if a not in pendentes]

    gravados_agora: Dict[str, Dict[str, Any]] = {}
    falhas: Dict[str, str] = {}
    corte_por_orcamento = False

    def _construir_e_gravar(nome_arquivo: str, prompt: str) -> Tuple[str, Dict[str, Any]]:
        restante = deadline_rodada - time.monotonic()
        if restante <= 0:
            raise TimeoutError("Orcamento total da rodada esgotado antes de iniciar arquivo.")
        timeout_arq = min(orc.chamada_modelo_s, orc.construcao_arquivo_s, restante)
        res = chamar_primeiro_saudavel(
            modelos=modelos,
            invocar_fn=invocar_fn,
            prompt=prompt,
            timeout_s=timeout_arq,
        )
        registro = porteiro.gravar_arquivo(
            nome_relativo=nome_arquivo,
            conteudo=res.conteudo,
            modelo_usado=res.modelo,
            duracao_s=res.duracao_s,
        )
        return nome_arquivo, registro

    if pendentes:
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=max(1, min(max_arquivos_paralelos, len(pendentes)))
        ) as ex:
            futuros = {
                ex.submit(_construir_e_gravar, arq, tarefas_arquivos[arq]): arq
                for arq in pendentes
                if arq in tarefas_arquivos
            }
            restante_global = max(0.01, deadline_rodada - time.monotonic())
            try:
                for fut in concurrent.futures.as_completed(futuros, timeout=restante_global):
                    arq = futuros[fut]
                    try:
                        nome, reg = fut.result()
                        gravados_agora[nome] = reg
                    except Exception as exc:
                        falhas[arq] = str(exc)
            except concurrent.futures.TimeoutError:
                corte_por_orcamento = True
                for fut, arq in futuros.items():
                    if not fut.done():
                        fut.cancel()
                        falhas[arq] = "corte_por_orcamento_de_tempo"

    porteiro.marcar_etapa("construcao_governanta")
    duracao_total = time.monotonic() - t0
    snapshot = porteiro.estado_snapshot()

    return {
        "rodada_id": porteiro.rodada_id,
        "duracao_s": round(duracao_total, 4),
        "pulados_por_checkpoint": pulados_por_checkpoint,
        "gravados_agora": list(gravados_agora.keys()),
        "falhas": falhas,
        "corte_por_orcamento": corte_por_orcamento,
        "fechada": bool(snapshot.get("fechada")),
        "pendentes_apos_execucao": porteiro.pendentes(),
    }


def executar_sequencial_legado(
    modelos: List[str],
    tarefas_arquivos: Dict[str, str],
    invocar_fn: Callable[[str, str], str],
    espera_entre_etapas_s: float = 0.0,
) -> float:
    """Simula o fluxo antigo (fila sequencial de 12 modelos um atrás do outro) para medição antes/depois."""
    inicio = time.monotonic()
    for _arq, prompt in tarefas_arquivos.items():
        for modelo in modelos:
            try:
                resp = invocar_fn(modelo, prompt)
                if resp and str(resp).strip():
                    break
            except Exception:
                continue
        if espera_entre_etapas_s > 0:
            time.sleep(espera_entre_etapas_s)
    return time.monotonic() - inicio
