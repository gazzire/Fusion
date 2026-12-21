"""
Fechamento do gargalo — Pacote rodada-022 (FUSION).
Biblioteca padrão somente. Nenhuma peça nova além das seis.

Invariantes:
- Divisão em lotes por arquivo e chamadas em paralelo com modelo mais forte primeiro nos difíceis.
- Reparo guiado por testes com até 3 tentativas por modelo.
- Junção conferida antes de qualquer escrita.
- Toda escrita de código/artefato passa exclusivamente pela porta do Porteiro.
- Estado com dono único: só o juiz grava o estado oficial (aqui apenas disparamos o evento).
- Ponto de salvamento por tentativa com retomada real.
- Teto de 50 minutos (3000s) da etapa com parada declarada e motivo (nunca perda silenciosa).
- Disparo automático do julgamento por evento ao fechar a construção, sem espera humana.
"""
from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

TETO_PADRAO_SEGUNDOS = 50 * 60  # 50 minutos


@dataclass(frozen=True)
class Modelo022:
    nome: str
    forca: int
    custo_estimado_usd: float
    saudavel: bool = True


@dataclass
class _AcumuladorCusto:
    rodada_id: str
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)
    total_fichas: int = 0
    total_custo_usd: float = 0.0
    alertas: List[Dict[str, Any]] = field(default_factory=list)
    chamadas: List[Dict[str, Any]] = field(default_factory=list)

    def registrar(
        self,
        *,
        etapa: str,
        modelo: str,
        arquivo: str,
        fichas_entrada: Any,
        fichas_saida: Any,
        custo_usd: Any,
        elapsed_ms: int,
    ) -> None:
        fe = fichas_entrada if isinstance(fichas_entrada, (int, float)) and not isinstance(fichas_entrada, bool) else None
        fs = fichas_saida if isinstance(fichas_saida, (int, float)) and not isinstance(fichas_saida, bool) else None
        cu = custo_usd if isinstance(custo_usd, (int, float)) and not isinstance(custo_usd, bool) else None

        with self._lock:
            faltando = []
            if fe is None:
                faltando.append("fichas_entrada")
            if fs is None:
                faltando.append("fichas_saida")
            if cu is None:
                faltando.append("custo_usd")

            if faltando:
                self.alertas.append(
                    {
                        "alerta": "MEDICAO_AUSENTE",
                        "etapa": etapa,
                        "modelo": modelo,
                        "arquivo": arquivo,
                        "campos_ausentes": faltando,
                    }
                )
            else:
                self.total_fichas += int(fe) + int(fs)
                self.total_custo_usd = round(self.total_custo_usd + float(cu), 8)

            self.chamadas.append(
                {
                    "etapa": etapa,
                    "modelo": modelo,
                    "arquivo": arquivo,
                    "fichas_entrada": int(fe) if fe is not None else None,
                    "fichas_saida": int(fs) if fs is not None else None,
                    "custo_usd": float(cu) if cu is not None else None,
                    "elapsed_ms": elapsed_ms,
                }
            )

    def resumo(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "rodada_id": self.rodada_id,
                "total_chamadas": len(self.chamadas),
                "total_fichas": self.total_fichas,
                "total_custo_usd": self.total_custo_usd,
                "medicao_completa": len(self.alertas) == 0,
                "alertas": list(self.alertas),
                "chamadas": list(self.chamadas),
            }


def ordenar_modelos_por_dificuldade(
    modelos: Sequence[Modelo022],
    dificuldade: str,
) -> List[Modelo022]:
    saudaveis = [m for m in modelos if m.saudavel]
    if str(dificuldade).strip().lower() in {"dificil", "alta", "hard"}:
        return sorted(saudaveis, key=lambda m: (-m.forca, m.custo_estimado_usd, m.nome))
    return sorted(saudaveis, key=lambda m: (m.custo_estimado_usd, -m.forca, m.nome))


def dividir_em_lotes(arquivos: Sequence[str], tamanho_max_lote: int = 3) -> List[List[str]]:
    if tamanho_max_lote <= 0:
        raise ValueError("tamanho_max_lote deve ser >= 1.")
    lista = list(arquivos)
    return [lista[i : i + tamanho_max_lote] for i in range(0, len(lista), tamanho_max_lote)]


def executar_construcao_022(
    *,
    rodada_id: str,
    arquivos_alvo: Sequence[str],
    arquivos_permitidos: Set[str],
    modelos: Sequence[Modelo022],
    chamar_modelo: Callable[[Modelo022, str, int, str], Dict[str, Any]],
    testar_arquivo: Callable[[str, str], Tuple[bool, str]],
    gravar_porteiro: Callable[[Dict[str, str]], Any],
    salvar_ponto: Callable[[Dict[str, Any]], Any],
    disparar_julgamento_evento: Callable[[Dict[str, Any]], Any],
    dificuldades_por_arquivo: Optional[Dict[str, str]] = None,
    ponto_retomada: Optional[Dict[str, str]] = None,
    tamanho_max_lote: int = 3,
    max_workers: int = 4,
    tentativas_por_modelo: int = 3,
    teto_segundos: float = TETO_PADRAO_SEGUNDOS,
) -> Dict[str, Any]:
    """
    Executa a construção completa do pacote rodada-022.
    - Retoma arquivos já validados em `ponto_retomada` (mapa arquivo -> conteudo).
    - Só grava no repositório através de `gravar_porteiro`.
    - Nunca grava estado oficial diretamente: apenas emite o evento em `disparar_julgamento_evento`.
    - Para de forma declarada com ponto salvo se atingir `teto_segundos`.
    """
    if not callable(gravar_porteiro):
        raise PermissionError("Gravação exige a porta do Porteiro.")
    if not callable(disparar_julgamento_evento):
        raise ValueError("disparar_julgamento_evento obrigatório para fechar o ciclo sem espera humana.")

    alvo_lista = [str(a).strip() for a in arquivos_alvo if str(a).strip()]
    fora = sorted(set(alvo_lista) - set(arquivos_permitidos))
    if fora:
        raise PermissionError(f"Escopo positivo violado: {', '.join(fora)}")

    t_inicio = time.perf_counter()
    custo = _AcumuladorCusto(rodada_id=rodada_id)
    dificuldades = dificuldades_por_arquivo or {}
    aprovados: Dict[str, str] = dict(ponto_retomada or {})
    tempos_etapa_ms: Dict[str, int] = {}
    parada_teto = False
    motivo_parada = ""
    lock_ponto = threading.Lock()

    def _estourou_teto() -> bool:
        return (time.perf_counter() - t_inicio) >= teto_segundos

    def _construir_um_arquivo(arq: str) -> Tuple[str, Optional[str], str]:
        if arq in aprovados:
            return arq, aprovados[arq], "retomado_do_ponto"

        t_arq = time.perf_counter()
        dif = dificuldades.get(arq, "normal")
        fila_modelos = ordenar_modelos_por_dificuldade(modelos, dif)
        erro_anterior = ""

        for modelo in fila_modelos:
            for tentativa in range(1, tentativas_por_modelo + 1):
                if _estourou_teto():
                    return arq, None, f"teto_excedido:{teto_segundos}s"

                t_call = time.perf_counter()
                resp = chamar_modelo(modelo, arq, tentativa, erro_anterior) or {}
                call_ms = int((time.perf_counter() - t_call) * 1000)

                custo.registrar(
                    etapa=f"construcao:{arq}",
                    modelo=modelo.nome,
                    arquivo=arq,
                    fichas_entrada=resp.get("fichas_entrada"),
                    fichas_saida=resp.get("fichas_saida"),
                    custo_usd=resp.get("custo_usd"),
                    elapsed_ms=call_ms,
                )

                conteudo = str(resp.get("conteudo") or "")
                passou, diag = testar_arquivo(arq, conteudo)

                with lock_ponto:
                    salvar_ponto(
                        {
                            "rodada_id": rodada_id,
                            "arquivo": arq,
                            "modelo": modelo.nome,
                            "tentativa": tentativa,
                            "passou": bool(passou),
                            "diagnostico": diag,
                            "elapsed_ms": call_ms,
                            "conteudo_aprovado": conteudo if passou else None,
                        }
                    )

                if passou:
                    tempos_etapa_ms[f"arquivo:{arq}"] = int((time.perf_counter() - t_arq) * 1000)
                    return arq, conteudo, f"aprovado:{modelo.nome}:t{tentativa}"

                erro_anterior = diag or "falha_de_teste"

        tempos_etapa_ms[f"arquivo:{arq}"] = int((time.perf_counter() - t_arq) * 1000)
        return arq, None, "modelos_esgotados"

    lotes = dividir_em_lotes(alvo_lista, tamanho_max_lote=tamanho_max_lote)
    detalhes_arquivos: Dict[str, str] = {}

    for idx_lote, lote in enumerate(lotes, start=1):
        if _estourou_teto():
            parada_teto = True
            motivo_parada = f"Teto de {teto_segundos}s atingido antes do lote {idx_lote}."
            break

        t_lote = time.perf_counter()
        with ThreadPoolExecutor(max_workers=max(1, min(max_workers, len(lote)))) as pool:
            futs = {pool.submit(_construir_um_arquivo, arq): arq for arq in lote}
            for fut in as_completed(futs):
                arq, conteudo, status = fut.result()
                detalhes_arquivos[arq] = status
                if conteudo is not None:
                    aprovados[arq] = conteudo
                elif status.startswith("teto_excedido"):
                    parada_teto = True
                    motivo_parada = f"Teto de {teto_segundos}s atingido durante {arq}."
        tempos_etapa_ms[f"lote:{idx_lote}"] = int((time.perf_counter() - t_lote) * 1000)
        if parada_teto:
            break

    # Junção conferida: todos os arquivos alvo precisam estar em `aprovados`
    faltando = [a for a in alvo_lista if a not in aprovados]
    juncao_ok = (not parada_teto) and (len(faltando) == 0)

    gravado_pelo_porteiro = False
    if juncao_ok:
        t_juncao = time.perf_counter()
        pacote_final = {a: aprovados[a] for a in alvo_lista}
        gravar_porteiro(pacote_final)
        gravado_pelo_porteiro = True
        tempos_etapa_ms["gravacao_porteiro"] = int((time.perf_counter() - t_juncao) * 1000)

    elapsed_total_ms = int((time.perf_counter() - t_inicio) * 1000)
    tempos_etapa_ms["total"] = elapsed_total_ms

    estado = "CONSTRUIDO" if gravado_pelo_porteiro else ("PARADA_DECLARADA_TETO" if parada_teto else "FALHA_PARCIAL")
    evento_julgamento = {
        "evento": "construcao_022_encerrada",
        "rodada_id": rodada_id,
        "estado": estado,
        "motivo_parada": motivo_parada,
        "gravado_pelo_porteiro": gravado_pelo_porteiro,
        "arquivos_aprovados": sorted(aprovados.keys()),
        "arquivos_faltando": faltando,
        "elapsed_ms_total": elapsed_total_ms,
        "custo": custo.resumo(),
    }
    disparar_julgamento_evento(evento_julgamento)

    return {
        "ok": gravado_pelo_porteiro,
        "estado": estado,
        "motivo_parada": motivo_parada,
        "gravado_pelo_porteiro": gravado_pelo_porteiro,
        "julgamento_disparado": True,
        "arquivos_aprovados": aprovados,
        "arquivos_faltando": faltando,
        "detalhes_arquivos": detalhes_arquivos,
        "tempos_etapa_ms": tempos_etapa_ms,
        "custo": custo.resumo(),
    }
