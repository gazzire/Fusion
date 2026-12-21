"""Item 3: cota antes da chamada.

Saude e cota do modelo conferidas antes de gastar a chamada. Modelo
esgotado nem entra na fila. A fila ordena por cota restante. A reserva
paga so entra com prova de esgotamento do caminho gratuito: o registro
de esgotamento nomeia cada modelo gratuito recusado e o motivo.

Encaixe: prototipo/governanta_github.py, em chamar_modelo(), filtra a
cadeia por filtrar_por_cota() antes da primeira chamada; cada resposta
registra o consumo em registrar_consumo().
"""
from __future__ import annotations

LIMITES_PADRAO = {
    "groq": {"por_minuto": 30, "por_dia": 14400},
    "mistral": {"por_minuto": 30, "por_dia": 1000},
    "openrouter": {"por_minuto": 20, "por_dia": 1000},
}


class LivroDeCota:
    """Contagem de chamadas por provedor, em janelas de minuto e dia."""

    def __init__(self, limites=None):
        self.limites = dict(limites or LIMITES_PADRAO)
        self._chamadas = []

    def registrar_consumo(self, provedor, instante):
        self._chamadas.append((provedor, instante))

    def _contar(self, provedor, instante, janela_segundos):
        return sum(
            1 for p, t in self._chamadas
            if p == provedor and instante - t < janela_segundos
        )

    def permite(self, provedor, instante):
        """(permitido, motivo). Motivo nomeado quando recusado."""
        limite = self.limites.get(provedor)
        if limite is None:
            return False, f"provedor_sem_limite_declarado:{provedor}"
        if self._contar(provedor, instante, 60) >= limite["por_minuto"]:
            return False, f"cota_por_minuto_esgotada:{provedor}"
        if self._contar(provedor, instante, 86400) >= limite["por_dia"]:
            return False, f"cota_por_dia_esgotada:{provedor}"
        return True, "cota_disponivel"

    def restante(self, provedor, instante):
        limite = self.limites.get(provedor)
        if limite is None:
            return 0
        return limite["por_dia"] - self._contar(provedor, instante, 86400)


def filtrar_por_cota(cadeia, livro, instante):
    """Devolve (permitidos ordenados por cota restante, recusados com motivo).

    Modelos pagos (marcados com pago=True) so entram se todos os
    gratuitos foram recusados; nesse caso o registro de esgotamento
    acompanha a decisao como prova.
    """
    permitidos, recusados = [], []
    gratuitos_recusados = []
    for modelo in cadeia:
        provedor = modelo["provedor"]
        ok, motivo = livro.permite(provedor, instante)
        if modelo.get("pago"):
            recusados.append((modelo, "reserva_paga_aguardando_prova"))
            continue
        if ok:
            permitidos.append(modelo)
        else:
            recusados.append((modelo, motivo))
            gratuitos_recusados.append((modelo, motivo))
    permitidos.sort(key=lambda m: -livro.restante(m["provedor"], instante))
    pagos = [m for m in cadeia if m.get("pago")]
    if not permitidos and pagos and gratuitos_recusados:
        prova = [
            {"modelo": m.get("nome", m["provedor"]), "motivo": motivo}
            for m, motivo in gratuitos_recusados
        ]
        return pagos, recusados, {"esgotamento_gratuito": prova}
    return permitidos, recusados, None
