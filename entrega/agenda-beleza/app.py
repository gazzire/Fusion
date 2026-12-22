import json
import os
import re
from datetime import datetime

# ----------------------------------------------------------------------
# Funções de manipulação da agenda
# ----------------------------------------------------------------------


def carregar_agenda(caminho: str) -> dict:
    """
    Lê o arquivo JSON de agenda e devolve o dicionário interno.
    Levanta ValueError se o arquivo existir mas estiver corrompido.
    Se o arquivo não existir, retorna agenda vazia.
    """
    if not os.path.exists(caminho):
        return {}
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        raise ValueError("Arquivo de agenda corrompido")
    except OSError:
        # Propaga erros de I/O (ex.: permissão)
        raise


def salvar_agenda(caminho: str, agenda: dict) -> None:
    """
    Grava o dicionário de agenda no arquivo JSON indicado,
    sobrescrevendo o conteúdo anterior.
    """
    # O modo 'w' já cria o arquivo se ele não existir.
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(agenda, f, ensure_ascii=False, indent=2)


def validar_data_hora(data: str, hora: str) -> None:
    """
    Verifica se a data está no formato DD/MM/AAAA e a hora no formato HH:MM 24h.
    Levanta ValueError com mensagem explicativa se houver erro.
    """
    # Valida formato da data: exatamente DD/MM/AAAA
    if not re.match(r'^\d{2}/\d{2}/\d{4}$', data):
        raise ValueError("Data no formato DD/MM/AAAA")
    try:
        datetime.strptime(data, "%d/%m/%Y")
    except ValueError:
        raise ValueError("Data no formato DD/MM/AAAA")

    # Valida formato da hora: exatamente HH:MM (00-23)
    if not re.match(r'^\d{2}:\d{2}$', hora):
        raise ValueError("Hora no formato HH:MM (00-23)")
    try:
        datetime.strptime(hora, "%H:%M")
    except ValueError:
        raise ValueError("Hora no formato HH:MM (00-23)")


def marcar_servico(
    caminho: str, cliente: str, servico: str, data: str, hora: str
) -> None:
    """
    Adiciona um novo compromisso à agenda, validando formato de data/hora
    e verificando conflito de horário; levanta ValueError nas falhas.
    """
    validar_data_hora(data, hora)

    agenda = carregar_agenda(caminho)

    # Garante que a data exista na agenda
    compromissos = agenda.setdefault(data, [])

    # Verifica conflito de horário
    for c in compromissos:
        if c["hora"] == hora:
            raise ValueError("Horário já ocupado")

    # Adiciona o novo compromisso
    compromissos.append(
        {"hora": hora, "cliente": cliente, "servico": servico}
    )
    salvar_agenda(caminho, agenda)


def cancelar_servico(caminho: str, data: str, hora: str) -> None:
    """
    Remove o compromisso existente na data e hora informadas;
    levanta ValueError se não houver compromisso ou se o formato for inválido.
    """
    validar_data_hora(data, hora)

    agenda = carregar_agenda(caminho)

    compromissos = agenda.get(data, [])
    for i, c in enumerate(compromissos):
        if c["hora"] == hora:
            # Remove o compromisso encontrado
            compromissos.pop(i)
            # Se a lista ficar vazia, remove a data da agenda
            if not compromissos:
                agenda.pop(data)
            salvar_agenda(caminho, agenda)
            return

    raise ValueError("Nenhum compromisso encontrado")


def agenda_do_dia(caminho: str, data: str) -> list[tuple[str, str, str]]:
    """
    Retorna lista de tuplas (hora, cliente, servico) ordenadas cronologicamente
    para a data solicitada; devolve lista vazia se não houver compromissos.
    """
    agenda = carregar_agenda(caminho)
    compromissos = agenda.get(data, [])
    # Ordena por hora (formato HH:MM ordena corretamente como string)
    compromissos_ordenados = sorted(compromissos, key=lambda x: x["hora"])
    return [
        (c["hora"], c["cliente"], c["servico"])
        for c in compromissos_ordenados
    ]


# ----------------------------------------------------------------------
# Interface de linha de comando (menu)
# ----------------------------------------------------------------------


def _input_data_hora(prompt_data: str = "Data (DD/MM/AAAA): ", prompt_hora: str = "Hora (HH:MM): "):
    """Auxiliar para ler data e hora com strip."""
    data = input(prompt_data).strip()
    hora = input(prompt_hora).strip()
    return data, hora


def main() -> None:
    caminho = "agenda.json"
    while True:
        print("\n=== Agenda de Beleza ===")
        print("1 - Marcar serviço")
        print("2 - Cancelar serviço")
        print("3 - Ver agenda do dia")
        print("4 - Sair")
        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            try:
                cliente = input("Nome do cliente: ").strip()
                servico = input("Serviço: ").strip()
                data, hora = _input_data_hora()
                marcar_servico(caminho, cliente, servico, data, hora)
                print("Serviço marcado com sucesso.")
            except ValueError as ve:
                print(f"Erro: {ve}")

        elif opcao == "2":
            try:
                data, hora = _input_data_hora()
                cancelar_servico(caminho, data, hora)
                print("Compromisso cancelado com sucesso.")
            except ValueError as ve:
                print(f"Erro: {ve}")

        elif opcao == "3":
            data = input("Data (DD/MM/AAAA): ").strip()
            try:
                validar_data_hora(data, "00:00")  # só valida a data
                lista = agenda_do_dia(caminho, data)
                if not lista:
                    print("Nenhum compromisso para esta data.")
                else:
                    print(f"Compromissos para {data}:")
                    for hora, cliente, servico in lista:
                        print(f"{hora} - {cliente} ({servico})")
            except ValueError as ve:
                print(f"Erro: {ve}")

        elif opcao == "4":
            print("Encerrando o programa. Até logo!")
            break
        else:
            print("Opção inválida. Por favor, escolha entre 1 e 4.")


if __name__ == "__main__":
    main()
