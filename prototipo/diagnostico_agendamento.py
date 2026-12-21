"""Diagnóstico do agendamento de fluxos do GitHub Actions. Somente leitura, biblioteca padrão, sem rede.

Lê arquivos de fluxo já existentes (nunca grava), confere a expressão de cron campo a campo e nomeia
as divergências entre o arquivo do ramo principal e o do ramo de trabalho.
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

INTERVALO_MINIMO_MIN = 5
CAMPOS = (("minuto", 0, 59), ("hora", 0, 23), ("dia_do_mes", 1, 31), ("mes", 1, 12), ("dia_da_semana", 0, 6))
_MESES = {m: i for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split(), 1)}
_DIAS = {d: i for i, d in enumerate("SUN MON TUE WED THU FRI SAT".split())}


class DiagnosticoErro(Exception):
    pass


class ArquivoAusente(DiagnosticoErro):
    pass


class ArquivoIlegivel(DiagnosticoErro):
    pass


class ExpressaoInvalida(DiagnosticoErro):
    def __init__(self, campo: str, motivo: str) -> None:
        self.campo, self.motivo = campo, motivo
        super().__init__(f"expressão inválida no campo {campo}: {motivo}")


def _numero(txt: str, campo: str, minimo: int, maximo: int) -> int:
    up = txt.upper()
    valor = _MESES.get(up) if campo == "mes" and up in _MESES else _DIAS.get(up) if campo == "dia_da_semana" and up in _DIAS \
        else int(txt) if txt.isdigit() else None
    if valor is None:
        raise ExpressaoInvalida(campo, f"valor não numérico {txt!r}")
    if campo == "dia_da_semana" and valor == 7:
        valor = 0
    if not minimo <= valor <= maximo:
        raise ExpressaoInvalida(campo, f"{valor} fora do intervalo {minimo}-{maximo}")
    return valor


def conferir_expressao(expressao: Any) -> dict:
    """Confere cinco campos de cron. Devolve {campo: [valores]}; campo fora do intervalo recusa com nome."""
    if not isinstance(expressao, str) or len(expressao.split()) != 5:
        raise ExpressaoInvalida("expressao", "esperados cinco campos separados por espaço")
    saida = {}
    for txt, (campo, minimo, maximo) in zip(expressao.split(), CAMPOS):
        valores: set[int] = set()
        for parte in txt.split(","):
            base, _, passo = parte.partition("/")
            if _ and not passo.isdigit() or passo == "0":
                raise ExpressaoInvalida(campo, f"passo inválido em {parte!r}")
            n = int(passo) if passo else 1
            if base == "*":
                ini, fim = minimo, maximo
            elif "-" in base:
                a, b = base.split("-", 1)
                ini, fim = _numero(a, campo, minimo, maximo), _numero(b, campo, minimo, maximo)
                if ini > fim:
                    raise ExpressaoInvalida(campo, f"intervalo invertido {base!r}")
            else:
                ini = _numero(base, campo, minimo, maximo)
                fim = maximo if passo else ini
            valores.update(range(ini, fim + 1, n))
        saida[campo] = sorted(valores)
    return saida


def intervalo_minimo_em_minutos(expressao: str) -> int | None:
    """Menor distância entre disparos no mesmo dia; None se a expressão dispara no máximo uma vez por hora."""
    minutos = conferir_expressao(expressao)["minuto"]
    if len(minutos) < 2:
        return None
    return min(b - a for a, b in zip(minutos, minutos[1:]))


def _ler(caminho: Any) -> str:
    if not isinstance(caminho, (str, Path)) or not str(caminho).strip():
        raise ArquivoAusente("caminho do fluxo não declarado")
    p = Path(caminho)
    if not p.is_file():
        raise ArquivoAusente(f"arquivo de fluxo ausente: {p.name}")
    try:
        return p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ArquivoIlegivel(f"arquivo de fluxo ilegível: {p.name}") from exc


def minutos_de_pico(expressao: str) -> list[int]:
    """Minutos do disparo alinhados ao relógio redondo (múltiplos de 5, onde a fila agendada da
    plataforma se acumula e pode atrasar ou descartar). Lista vazia = fora do pico."""
    return [m for m in conferir_expressao(expressao)["minuto"] if m % 5 == 0]


def analisar_fluxo(caminho: Any) -> dict:
    texto = _ler(caminho)
    linhas = texto.splitlines()
    gatilhos, crons, em_on, em_schedule = [], [], False, False
    for linha in linhas:
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        if re.match(r"^(on|'on'|\"on\"):\s*$", linha):
            em_on, em_schedule = True, False
            continue
        if em_on and re.match(r"^\S", linha):
            em_on = False
        if not em_on:
            continue
        m = re.match(r"^  ([A-Za-z_]+):", linha)
        if m:
            gatilhos.append(m.group(1))
            em_schedule = m.group(1) == "schedule"
            continue
        c = re.match(r"^\s+-\s*cron:\s*['\"]([^'\"]*)['\"]", linha) if em_schedule else None
        if c:
            crons.append(c.group(1))
    agendamentos = []
    for expr in crons:
        try:
            campos = conferir_expressao(expr)
            intervalo = intervalo_minimo_em_minutos(expr)
            agendamentos.append({"expressao": expr, "valida": True, "campos": campos, "intervalo_min": intervalo,
                                 "abaixo_do_minimo": intervalo is not None and intervalo < INTERVALO_MINIMO_MIN,
                                 "minutos_de_pico": minutos_de_pico(expr)})
        except ExpressaoInvalida as exc:
            agendamentos.append({"expressao": expr, "valida": False, "erro": {"campo": exc.campo, "motivo": exc.motivo}})
    return {"arquivo": Path(caminho).name, "gatilhos": sorted(set(gatilhos)), "tem_agendamento": bool(crons),
            "agendamentos": agendamentos, "impressao": hashlib.sha256(texto.encode("utf-8")).hexdigest()}


def diagnosticar(fluxo_principal: Any, fluxo_trabalho: Any = None) -> dict:
    """Relatório estruturado. O ramo principal é o único em que o agendamento vale; o do trabalho só serve à comparação."""
    principal = analisar_fluxo(fluxo_principal)
    relatorio = {"principal": principal, "trabalho": None, "divergencias": [], "nao_fechadas": [
        "firmeza da plataforma sobre atraso ou descarte de execuções agendadas sob carga",
        "se o fluxo está ativo e se houve atividade no repositório: só a plataforma informa"]}
    if fluxo_trabalho is not None:
        trabalho = analisar_fluxo(fluxo_trabalho)
        relatorio["trabalho"] = trabalho
        if principal["impressao"] != trabalho["impressao"]:
            relatorio["divergencias"].append("conteudo_diferente_entre_ramos")
        if principal["gatilhos"] != trabalho["gatilhos"]:
            relatorio["divergencias"].append("gatilhos_diferentes_entre_ramos")
        if [a["expressao"] for a in principal["agendamentos"]] != [a["expressao"] for a in trabalho["agendamentos"]]:
            relatorio["divergencias"].append("agendamento_diferente_entre_ramos")
    if not principal["tem_agendamento"]:
        relatorio["divergencias"].append("fluxo_principal_sem_agendamento")
    return relatorio
