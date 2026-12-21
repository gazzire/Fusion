"""
Prova de tempo: ensaio serial vs. paralelo em pacote do tamanho do rodada-022.
Biblioteca padrão somente.
"""
from __future__ import annotations

import time
from typing import Any, Dict, List

from fechamento_022 import Modelo022, executar_construcao_022


def executar_prova_tempo(
    *,
    num_arquivos: int = 6,
    latencia_chamada_s: float = 0.03,
    teto_segundos: float = 10.0,
) -> Dict[str, Any]:
    arquivos = [f"prototipo/mod_{i:02d}.py" for i in range(num_arquivos)]
    permitidos = set(arquivos)
    modelos = [Modelo022("modelo_forte", forca=10, custo_estimado_usd=0.05, saudavel=True)]

    def fake_chamar(modelo: Modelo022, arq: str, tentativa: int, erro: str) -> Dict[str, Any]:
        time.sleep(latencia_chamada_s)
        return {
            "conteudo": f"# {arq}\nOK = True\n",
            "fichas_entrada": 100,
            "fichas_saida": 50,
            "custo_usd": 0.01,
        }

    def _rodar(max_workers: int) -> Dict[str, Any]:
        eventos: List[Dict[str, Any]] = []
        pontos: List[Dict[str, Any]] = []
        return executar_construcao_022(
            rodada_id=f"prova-tempo-w{max_workers}",
            arquivos_alvo=arquivos,
            arquivos_permitidos=permitidos,
            modelos=modelos,
            chamar_modelo=fake_chamar,
            testar_arquivo=lambda a, c: (True, ""),
            gravar_porteiro=lambda p: None,
            salvar_ponto=pontos.append,
            disparar_julgamento_evento=eventos.append,
            tamanho_max_lote=num_arquivos,
            max_workers=max_workers,
            teto_segundos=teto_segundos,
        )

    serial = _rodar(max_workers=1)
    paralelo = _rodar(max_workers=min(6, num_arquivos))

    ms_serial = serial["tempos_etapa_ms"]["total"]
    ms_paralelo = paralelo["tempos_etapa_ms"]["total"]
    criterio_ok = (
        (serial["ok"] or serial["estado"] == "PARADA_DECLARADA_TETO")
        and (paralelo["ok"] or paralelo["estado"] == "PARADA_DECLARADA_TETO")
        and ms_paralelo < ms_serial
    )
    return {
        "criterio_aprovado": criterio_ok,
        "criterio_escrito": "Construção gravada dentro do teto ou parada declarada com ponto salvo, nunca perda silenciosa; paralelo mais rápido que serial.",
        "num_arquivos": num_arquivos,
        "latencia_chamada_s": latencia_chamada_s,
        "serial_ms": ms_serial,
        "paralelo_ms": ms_paralelo,
        "ganho_fator": round(ms_serial / max(1, ms_paralelo), 2),
        "estado_serial": serial["estado"],
        "estado_paralelo": paralelo["estado"],
    }


if __name__ == "__main__":
    print(executar_prova_tempo())
