#!/usr/bin/env python3
"""
agenda_beleza – Agenda simples para salão de beleza.

Funções públicas:
- carregar_agenda(caminho: str) -> dict
- salvar_agenda(agenda: dict, caminho: str) -> None
- marcar_cliente(agenda: dict, cliente: str, servico: str,
                 data: str, hora: str) -> None
- cancelar_marcacao(agenda: dict, cliente: str,
                    data: str, hora: str) -> None
- ver_agenda_dia(agenda: dict, data: str) -> list[tuple]
- main() -> None
"""

import argparse
import json
import os
import sys
from datetime import datetime

# ----------------------------------------------------------------------
# Utilitários de validação
# ----------------------------------------------------------------------
def _validar_data(data: str) -> str:
    """Valida data no formato YYYY-MM-DD. Retorna a própria string se OK."""
    try:
        if len(data) != 10 or data[4] != '-' or data[7] != '-':
            raise ValueError("Data inválida")
        datetime.strptime(data, "%Y-%m-%d")
        return data
    except Exception:
        raise ValueError("Data inválida")


def _validar_hora(hora: str) -> str:
    """Valida hora no formato HH:MM (24h). Retorna a própria string se OK."""
    try:
        if len(hora) != 5 or hora[2] != ':':
            raise ValueError("Hora inválida")
        datetime.strptime(hora, "%H:%M")
        return hora
    except Exception:
        raise ValueError("Hora inválida")


# ----------------------------------------------------------------------
# Funções de persistência
# ----------------------------------------------------------------------
def carregar_agenda(caminho: str) -> dict:
    """
    Lê o arquivo JSON indicado e devolve o dicionário da agenda;
    cria agenda vazia se o arquivo não existir ou estiver vazio.
    """
    if not os.path.isfile(caminho):
        return {}
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            conteudo = f.read().strip()
            if not conteudo:
                return {}
            return json.loads(conteudo)
    except json.JSONDecodeError:
        return {}
    except Exception as e:
        raise RuntimeError(f"Erro ao ler o arquivo de agenda: {e}")


def salvar_agenda(agenda: dict, caminho: str) -> None:
    """
    Grava o dicionário da agenda no arquivo JSON indicado,
    sobrescrevendo o conteúdo anterior.
    """
    try:
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(agenda, f, ensure_ascii=False, indent=2)
    except Exception as e:
        raise RuntimeError(f"Erro ao salvar a agenda: {e}")


# ----------------------------------------------------------------------
# Operações de negócio
# ----------------------------------------------------------------------
def marcar_cliente(agenda: dict, cliente: str, servico: str,
                   data: str, hora: str) -> None:
    """
    Adiciona uma marcação à agenda, garantindo que não haja outro cliente
    no mesmo dia e hora; levanta ValueError se houver conflito ou formato inválido.
    """
    _validar_data(data)
    _validar_hora(hora)

    dia = agenda.setdefault(data, {})
    if hora in dia:
        raise ValueError("Horário já ocupado")
    dia[hora] = {"cliente": cliente, "servico": servico}


def cancelar_marcacao(agenda: dict, cliente: str,
                      data: str, hora: str) -> None:
    """
    Remove uma marcação existente; levanta KeyError se não houver marcação correspondente.
    """
    _validar_data(data)
    _validar_hora(hora)

    dia = agenda.get(data, {})
    marcacao = dia.get(hora)

    if not marcacao or marcacao.get("cliente") != cliente:
        raise KeyError("Marcação não encontrada")

    del dia[hora]
    if not dia:
        agenda.pop(data)


def ver_agenda_dia(agenda: dict, data: str) -> list[tuple]:
    """
    Retorna lista ordenada de tuplas (hora, cliente, servico) para o dia solicitado;
    devolve lista vazia se não houver marcações.
    """
    _validar_data(data)

    dia = agenda.get(data, {})
    lista = [(hora, info["cliente"], info["servico"]) for hora, info in dia.items()]
    lista.sort(key=lambda x: x[0])
    return lista


# ----------------------------------------------------------------------
# Interface de linha de comando
# ----------------------------------------------------------------------
def _imprimir_erro(mensagem: str) -> None:
    print(f"Erro: {mensagem}", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="agenda_beleza",
        description="Agenda simples para salão de beleza."
    )
    subparsers = parser.add_subparsers(dest="comando", required=True)

    # Subcomando marcar
    p_marcar = subparsers.add_parser(
        "marcar", help="Marca um cliente na agenda."
    )
    p_marcar.add_argument("caminho", help="Arquivo JSON da agenda")
    p_marcar.add_argument("cliente", help="Nome do cliente")
    p_marcar.add_argument("servico", help="Serviço a ser realizado")
    p_marcar.add_argument("data", help="Data da marcação (YYYY-MM-DD)")
    p_marcar.add_argument("hora", help="Hora da marcação (HH:MM)")

    # Subcomando cancelar
    p_cancelar = subparsers.add_parser(
        "cancelar", help="Cancela uma marcação existente."
    )
    p_cancelar.add_argument("caminho", help="Arquivo JSON da agenda")
    p_cancelar.add_argument("cliente", help="Nome do cliente")
    p_cancelar.add_argument("data", help="Data da marcação (YYYY-MM-DD)")
    p_cancelar.add_argument("hora", help="Hora da marcação (HH:MM)")

    # Subcomando ver
    p_ver = subparsers.add_parser(
        "ver", help="Exibe a agenda de um dia."
    )
    p_ver.add_argument("caminho", help="Arquivo JSON da agenda")
    p_ver.add_argument("data", help="Data a ser visualizada (YYYY-MM-DD)")

    args = parser.parse_args()

    try:
        agenda = carregar_agenda(args.caminho)

        if args.comando == "marcar":
            marcar_cliente(
                agenda,
                cliente=args.cliente,
                servico=args.servico,
                data=args.data,
                hora=args.hora,
            )
            salvar_agenda(agenda, args.caminho)
            print("Marcação realizada com sucesso.")

        elif args.comando == "cancelar":
            cancelar_marcacao(
                agenda,
                cliente=args.cliente,
                data=args.data,
                hora=args.hora,
            )
            salvar_agenda(agenda, args.caminho)
            print("Marcação cancelada com sucesso.")

        elif args.comando == "ver":
            lista = ver_agenda_dia(agenda, args.data)
            if not lista:
                print(f"Nenhuma marcação para a data {args.data}.")
            else:
                print(f"Marcações para {args.data}:")
                for hora, cliente, servico in lista:
                    print(f"{hora} - Cliente: {cliente}, Serviço: {servico}")

    except ValueError as ve:
        _imprimir_erro(str(ve))
        sys.exit(1)
    except KeyError as ke:
        _imprimir_erro(str(ke))
        sys.exit(1)
    except RuntimeError as re:
        _imprimir_erro(str(re))
        sys.exit(1)
    except Exception as exc:
        _imprimir_erro(f"Erro inesperado: {exc}")
        sys.exit(1)


if __name__ == "__main__":
    main()
