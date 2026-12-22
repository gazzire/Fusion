#!/usr/bin/env python3
"""
Gerenciador de tarefas da equipe.

Funções públicas:
- carregar_dados(caminho: str) -> list[dict]
- salvar_dados(caminho: str, dados: list[dict]) -> None
- adicionar_tarefa(caminho: str, descricao: str, responsavel: str,
                  prazo: str, prioridade: int) -> int
- marcar_concluida(caminho: str, id_tarefa: int) -> None
- listar_atrasadas(caminho: str, data_atual: str) -> list[dict]
- contar_concluidas_por_pessoa(caminho: str) -> dict[str, int]

Uso:
    python app.py
"""

import json
import os
import re
import shutil
import tempfile
from datetime import datetime
from typing import List, Dict


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _verificar_tipo(nome: str, valor, tipo_esperado):
    if not isinstance(valor, tipo_esperado):
        raise TypeError(f"Parâmetro '{nome}' deve ser do tipo {tipo_esperado.__name__}.")


def _validar_data(data_str: str) -> datetime:
    """Valida e converte data no formato DD/MM/AAAA."""
    # Exige exatamente dois dígitos para dia, dois para mês, quatro para ano, separados por '/'
    if not re.match(r'^\d{2}/\d{2}/\d{4}$', data_str):
        raise ValueError("Data deve estar no formato DD/MM/AAAA.")
    try:
        return datetime.strptime(data_str, "%d/%m/%Y")
    except Exception:
        raise ValueError("Data deve estar no formato DD/MM/AAAA.")


def _validar_prioridade(prioridade: int):
    if not (1 <= prioridade <= 5):
        raise ValueError("Prioridade deve ser inteiro entre 1 e 5.")


def _carregar_json(caminho: str) -> List[dict]:
    """Carrega o conteúdo JSON do arquivo, já validado como lista de dicionários."""
    if not os.path.exists(caminho):
        return []

    try:
        with open(caminho, "r", encoding="utf-8") as f:
            conteudo = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Arquivo JSON inválido: {e}") from e
    except Exception as e:
        raise ValueError(f"Erro ao ler o arquivo: {e}") from e

    if not isinstance(conteudo, list):
        raise ValueError("O conteúdo do arquivo deve ser uma lista.")
    for i, item in enumerate(conteudo):
        if not isinstance(item, dict):
            raise ValueError(f"Item na posição {i} não é um dicionário.")
    return conteudo


# ----------------------------------------------------------------------
# API pública
# ----------------------------------------------------------------------
def carregar_dados(caminho: str) -> List[dict]:
    """Lê o arquivo JSON de tarefas e devolve a lista de dicionários."""
    _verificar_tipo("caminho", caminho, str)
    return _carregar_json(caminho)


def salvar_dados(caminho: str, dados: List[dict]) -> None:
    """Grava a lista de tarefas no arquivo JSON indicado, usando indentação legível."""
    _verificar_tipo("caminho", caminho, str)
    if not isinstance(dados, list):
        raise TypeError("Parâmetro 'dados' deve ser do tipo list.")
    for i, item in enumerate(dados):
        if not isinstance(item, dict):
            raise TypeError(f"Item na posição {i} da lista 'dados' não é um dicionário.")

    # Escrita segura: primeiro em arquivo temporário, depois substitui.
    dir_name = os.path.dirname(os.path.abspath(caminho)) or "."
    fd, tmp_path = tempfile.mkstemp(dir=dir_name, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(dados, tmp_file, ensure_ascii=False, indent=4)
        shutil.move(tmp_path, caminho)
    except Exception as e:
        # Se algo falhar, garante que o arquivo original não seja corrompido.
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise e


def adicionar_tarefa(
    caminho: str,
    descricao: str,
    responsavel: str,
    prazo: str,
    prioridade: int,
) -> int:
    """Valida os parâmetros, cria um novo registro com id único e o salva; devolve o id da tarefa criada."""
    _verificar_tipo("caminho", caminho, str)
    _verificar_tipo("descricao", descricao, str)
    _verificar_tipo("responsavel", responsavel, str)
    _verificar_tipo("prazo", prazo, str)
    _verificar_tipo("prioridade", prioridade, int)

    # validações de conteúdo
    _validar_data(prazo)
    _validar_prioridade(prioridade)

    tarefas = carregar_dados(caminho)

    # calcula próximo id
    proximo_id = 1
    if tarefas:
        maiores_ids = [t.get("id", 0) for t in tarefas if isinstance(t.get("id", None), int)]
        proximo_id = max(maiores_ids, default=0) + 1

    nova_tarefa = {
        "id": proximo_id,
        "descricao": descricao,
        "responsavel": responsavel,
        "prazo": prazo,
        "prioridade": prioridade,
        "concluida": False,
    }

    tarefas.append(nova_tarefa)
    salvar_dados(caminho, tarefas)
    return proximo_id


def marcar_concluida(caminho: str, id_tarefa: int) -> None:
    """Marca a tarefa com o id informado como concluída e salva o arquivo."""
    _verificar_tipo("caminho", caminho, str)
    _verificar_tipo("id_tarefa", id_tarefa, int)

    tarefas = carregar_dados(caminho)
    for tarefa in tarefas:
        if tarefa.get("id") == id_tarefa:
            tarefa["concluida"] = True
            salvar_dados(caminho, tarefas)
            return
    raise KeyError(f"Tarefa com id {id_tarefa} não encontrada.")


def listar_atrasadas(caminho: str, data_atual: str) -> List[dict]:
    """Retorna as tarefas não concluídas cujo prazo é anterior à data_atual fornecida."""
    _verificar_tipo("caminho", caminho, str)
    _verificar_tipo("data_atual", data_atual, str)

    data_ref = _validar_data(data_atual)

    tarefas = carregar_dados(caminho)
    atrasadas = []
    for tarefa in tarefas:
        if tarefa.get("concluida") is True:
            continue
        prazo_str = tarefa.get("prazo")
        try:
            prazo_dt = _validar_data(prazo_str)
        except ValueError:
            # Se a data da tarefa estiver mal formatada, ignoramos a tarefa.
            continue
        if prazo_dt < data_ref:
            atrasadas.append(tarefa.copy())
    return atrasadas


def contar_concluidas_por_pessoa(caminho: str) -> Dict[str, int]:
    """Calcula quantas tarefas concluídas cada responsável tem e devolve um dicionário nome → quantidade."""
    _verificar_tipo("caminho", caminho, str)

    tarefas = carregar_dados(caminho)
    contagem: Dict[str, int] = {}
    # Primeiro, coleta todos os responsáveis existentes
    for tarefa in tarefas:
        resp = tarefa.get("responsavel")
        if isinstance(resp, str):
            contagem.setdefault(resp, 0)

    # Depois, soma as concluídas
    for tarefa in tarefas:
        if tarefa.get("concluida") is True:
            resp = tarefa.get("responsavel")
            if isinstance(resp, str):
                contagem[resp] = contagem.get(resp, 0) + 1
    return contagem


# ----------------------------------------------------------------------
# Interface de linha de comando (menu)
# ----------------------------------------------------------------------
def _input_data(prompt: str) -> str:
    """Lê uma data e garante o formato correto."""
    while True:
        data = input(prompt).strip()
        try:
            _validar_data(data)
            return data
        except ValueError as e:
            print(f"Erro: {e}")


def _input_int(prompt: str, min_val: int = None, max_val: int = None) -> int:
    """Lê um inteiro dentro de limites opcionais."""
    while True:
        valor = input(prompt).strip()
        try:
            num = int(valor)
            if (min_val is not None and num < min_val) or (
                max_val is not None and num > max_val
            ):
                raise ValueError
            return num
        except ValueError:
            limites = ""
            if min_val is not None and max_val is not None:
                limites = f"entre {min_val} e {max_val}"
            elif min_val is not None:
                limites = f"maior ou igual a {min_val}"
            elif max_val is not None:
                limites = f"menor ou igual a {max_val}"
            print(f"Entrada inválida. Digite um número inteiro {limites}.")


def main():
    ARQUIVO_PADRAO = "tarefas.json"

    while True:
        print("\n=== Gerenciador de Tarefas ===")
        print("1) Adicionar tarefa")
        print("2) Marcar tarefa como concluída")
        print("3) Listar tarefas atrasadas")
        print("4) Mostrar quantidade de tarefas concluídas por pessoa")
        print("5) Sair")
        opcao = input("Escolha uma opção (1-5): ").strip()

        if opcao == "1":
            try:
                descricao = input("Descrição da tarefa: ").strip()
                responsavel = input("Responsável: ").strip()
                prazo = _input_data("Prazo (DD/MM/AAAA): ")
                prioridade = _input_int("Prioridade (1-5): ", 1, 5)
                novo_id = adicionar_tarefa(
                    ARQUIVO_PADRAO, descricao, responsavel, prazo, prioridade
                )
                print(f"Tarefa adicionada com id {novo_id}.")
            except (TypeError, ValueError) as e:
                print(f"Erro ao adicionar tarefa: {e}")

        elif opcao == "2":
            try:
                id_tarefa = _input_int("ID da tarefa a marcar como concluída: ", 1)
                marcar_concluida(ARQUIVO_PADRAO, id_tarefa)
                print("Tarefa marcada como concluída.")
            except (TypeError, ValueError, KeyError) as e:
                print(f"Erro ao marcar tarefa: {e}")

        elif opcao == "3":
            try:
                data_atual = _input_data("Data atual (DD/MM/AAAA): ")
                atrasadas = listar_atrasadas(ARQUIVO_PADRAO, data_atual)
                if not atrasadas:
                    print("Nenhuma tarefa atrasada.")
                else:
                    print("\nTarefas atrasadas:")
                    for t in atrasadas:
                        print(
                            f"ID {t['id']}: {t['descricao']} (Responsável: {t['responsavel']}, "
                            f"Prazo: {t['prazo']}, Prioridade: {t['prioridade']})"
                        )
            except (TypeError, ValueError) as e:
                print(f"Erro ao listar tarefas atrasadas: {e}")

        elif opcao == "4":
            try:
                contagem = contar_concluidas_por_pessoa(ARQUIVO_PADRAO)
                if not contagem:
                    print("Nenhuma tarefa cadastrada.")
                else:
                    print("\nQuantidade de tarefas concluídas por pessoa:")
                    for pessoa, qtd in contagem.items():
                        print(f"{pessoa}: {qtd}")
            except (TypeError, ValueError) as e:
                print(f"Erro ao contar tarefas concluídas: {e}")

        elif opcao == "5":
            print("Encerrando o programa. Até logo!")
            break
        else:
            print("Opção inválida. Por favor, escolha entre 1 e 5.")


if __name__ == "__main__":
    main()
