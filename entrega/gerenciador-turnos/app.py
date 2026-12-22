#!/usr/bin/env python3
"""
gerenciador_turnos
Organiza turnos semanais dos funcionários do restaurante,
evita conflitos e mostra total de horas trabalhadas.
"""

import json
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta
from typing import Dict, List

# ----------------------------------------------------------------------
# Funções auxiliares
# ----------------------------------------------------------------------


def _parse_data(data_str: str) -> datetime:
    """Converte string DD/MM/AAAA para objeto datetime (data apenas)."""
    if not re.match(r'^\d{2}/\d{2}/\d{4}$', data_str):
        raise ValueError(f"Data inválida: '{data_str}'. Use o formato DD/MM/AAAA.")
    try:
        return datetime.strptime(data_str, "%d/%m/%Y")
    except ValueError:
        raise ValueError(f"Data inválida: '{data_str}'. Use o formato DD/MM/AAAA.") from None


def _parse_hora(hora_str: str) -> datetime:
    """Converte string HH:MM para objeto datetime (tempo apenas, data 1900‑01‑01)."""
    if not re.match(r'^\d{2}:\d{2}$', hora_str):
        raise ValueError(f"Horário inválido: '{hora_str}'. Use o formato HH:MM (24h).")
    try:
        return datetime.strptime(hora_str, "%H:%M")
    except ValueError:
        raise ValueError(f"Horário inválido: '{hora_str}'. Use o formato HH:MM (24h).") from None


def _sobrepoe(inicio1: datetime, fim1: datetime, inicio2: datetime, fim2: datetime) -> bool:
    """Retorna True se os intervalos [inicio1, fim1) e [inicio2, fim2) se sobrepõem."""
    return inicio1 < fim2 and fim1 > inicio2


# ----------------------------------------------------------------------
# API pública
# ----------------------------------------------------------------------


def carregar_dados(caminho: str) -> dict:
    """
    Lê o arquivo JSON indicado e devolve o dicionário com turnos;
    se o arquivo não existir, retorna estrutura vazia.
    """
    if not os.path.isfile(caminho):
        return {"turnos": []}
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
        # garante que a chave esperada exista
        if "turnos" not in dados or not isinstance(dados["turnos"], list):
            raise ValueError("Estrutura de dados inválida no arquivo JSON.")
        return dados
    except json.JSONDecodeError as e:
        raise ValueError(f"Arquivo JSON corrompido: {e}") from None


def salvar_dados(dados: dict, caminho: str) -> None:
    """
    Grava o dicionário de dados no arquivo JSON indicado,
    preservando o conteúdo anterior em caso de erro.
    """
    # escreve em arquivo temporário e só então substitui o original
    dir_name = os.path.dirname(os.path.abspath(caminho)) or "."
    fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(dados, tmp_file, ensure_ascii=False, indent=2)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, caminho)
    except Exception as exc:
        # remove o temporário e deixa o original intacto
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise exc


def validar_turno(
    dados: dict, dia: str, inicio: str, fim: str, funcionario: str
) -> bool:
    """
    Verifica se o horário informado está no formato correto,
    se o fim é depois do início e se não há sobreposição com outro turno
    do mesmo funcionário.
    Levanta ValueError para formatos inválidos.
    Retorna True se tudo estiver ok, False se houver conflito.
    """
    # validações de formato
    data_obj = _parse_data(dia)
    inicio_obj = _parse_hora(inicio)
    fim_obj = _parse_hora(fim)

    if fim_obj <= inicio_obj:
        raise ValueError("O horário de fim deve ser posterior ao de início.")

    # verifica conflitos
    for turno in dados.get("turnos", []):
        if turno["funcionario"] != funcionario:
            continue
        if turno["dia"] != dia:
            continue
        # turno existente
        inicio_exist = _parse_hora(turno["inicio"])
        fim_exist = _parse_hora(turno["fim"])
        if _sobrepoe(inicio_obj, fim_obj, inicio_exist, fim_exist):
            return False  # conflito encontrado

    return True


def adicionar_turno(
    dados: dict, dia: str, inicio: str, fim: str, funcionario: str
) -> bool:
    """
    Inclui um novo turno na lista se não houver conflito de horário
    para o mesmo funcionário; devolve True quando inserido.
    """
    try:
        valido = validar_turno(dados, dia, inicio, fim, funcionario)
    except ValueError:
        # Propaga erro de validação de formato ou ordem de horário
        raise

    if not valido:
        return False

    novo = {
        "dia": dia,
        "inicio": inicio,
        "fim": fim,
        "funcionario": funcionario,
    }
    dados.setdefault("turnos", []).append(novo)
    return True


def calcular_horas(dados: dict) -> dict:
    """
    Calcula, para cada funcionário, o total de horas trabalhadas na semana
    presente nos turnos armazenados.
    """
    total: Dict[str, float] = {}
    for turno in dados.get("turnos", []):
        funcionario = turno["funcionario"]
        inicio = _parse_hora(turno["inicio"])
        fim = _parse_hora(turno["fim"])
        duracao: timedelta = fim - inicio
        horas = duracao.total_seconds() / 3600.0
        total[funcionario] = total.get(funcionario, 0.0) + horas
    # arredonda a duas casas decimais para evitar imprecisões de ponto flutuante
    return {k: round(v, 2) for k, v in total.items()}


def listar_turnos(dados: dict) -> str:
    """
    Retorna uma string formatada contendo todos os turnos cadastrados,
    ordenados por data e horário.
    """
    turnos = dados.get("turnos", [])
    # converte para objetos para ordenar
    def chave(t):
        data_obj = _parse_data(t["dia"])
        hora_obj = _parse_hora(t["inicio"])
        return (data_obj, hora_obj)

    turnos_ordenados = sorted(turnos, key=chave)

    linhas: List[str] = []
    for t in turnos_ordenados:
        linha = f"{t['dia']} {t['inicio']}-{t['fim']} – {t['funcionario']}"
        linhas.append(linha)

    return "\n".join(linhas)


# ----------------------------------------------------------------------
# Interface de linha de comando (menu)
# ----------------------------------------------------------------------


def _obter_int(prompt: str, min_val: int, max_val: int) -> int:
    """Lê um inteiro dentro do intervalo especificado, repetindo até ser válido."""
    while True:
        try:
            valor = int(input(prompt).strip())
            if min_val <= valor <= max_val:
                return valor
            else:
                print(f"Opção inválida. Digite um número entre {min_val} e {max_val}.")
        except ValueError:
            print("Entrada inválida. Digite um número inteiro.")


def main() -> None:
    ARQUIVO_PADRAO = os.path.join(os.path.dirname(__file__), "dados_turnos.json")
    try:
        dados = carregar_dados(ARQUIVO_PADRAO)
    except ValueError as e:
        print(f"Erro ao carregar dados: {e}")
        sys.exit(1)

    while True:
        print("\n=== Gerenciador de Turnos ===")
        print("1 – Adicionar turno")
        print("2 – Listar todos os turnos")
        print("3 – Calcular total de horas por funcionário")
        print("4 – Sair")
        opcao = _obter_int("Escolha uma opção: ", 1, 4)

        if opcao == 1:
            # Adicionar turno
            dia = input("Data (DD/MM/AAAA): ").strip()
            inicio = input("Horário de início (HH:MM): ").strip()
            fim = input("Horário de fim (HH:MM): ").strip()
            funcionario = input("Nome do funcionário: ").strip()
            try:
                inserido = adicionar_turno(dados, dia, inicio, fim, funcionario)
                if inserido:
                    salvar_dados(dados, ARQUIVO_PADRAO)
                    print("Turno adicionado com sucesso.")
                else:
                    print("Conflito de horário: o funcionário já possui turno sobreposto neste dia.")
            except ValueError as ve:
                print(f"Erro: {ve}")

        elif opcao == 2:
            # Listar turnos
            lista = listar_turnos(dados)
            if lista:
                print("\nTurnos cadastrados:")
                print(lista)
            else:
                print("\nNenhum turno cadastrado.")

        elif opcao == 3:
            # Calcular horas
            horas = calcular_horas(dados)
            if horas:
                print("\nTotal de horas trabalhadas por funcionário:")
                for func, h in sorted(horas.items()):
                    print(f"{func}: {h} horas")
            else:
                print("\nNenhum turno registrado para cálculo.")

        else:  # opcao == 4
            print("Encerrando o programa. Até logo!")
            break


if __name__ == "__main__":
    main()
