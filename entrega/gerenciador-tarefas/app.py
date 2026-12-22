import json
import sys
from datetime import date, datetime
from typing import List, Dict, Any


def carregar_arquivo(caminho: str) -> List[Dict[str, Any]]:
    """
    Lê o arquivo JSON indicado e devolve a lista de tarefas;
    se o arquivo não existir ou o conteúdo não for JSON válido, retorna lista vazia.
    """
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
            if isinstance(dados, list):
                return dados
            return []
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def salvar_arquivo(tarefas: List[Dict[str, Any]], caminho: str) -> None:
    """
    Grava a lista de tarefas no arquivo JSON indicado usando indent=2.
    """
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(tarefas, f, indent=2, ensure_ascii=False)


def _validar_prazo(prazo: str) -> None:
    """
    Valida se o prazo está no formato ISO YYYY-MM-DD.
    Levanta ValueError para formatos inválidos ou tipos não‑string.
    """
    if not isinstance(prazo, str):
        raise ValueError("Prazo deve ser uma string no formato YYYY-MM-DD.")
    try:
        # date.fromisoformat valida estritamente o formato ISO YYYY-MM-DD
        date.fromisoformat(prazo)
    except ValueError:
        raise ValueError("Prazo deve estar no formato YYYY-MM-DD.")


def _validar_prioridade(prioridade: str) -> str:
    """
    Valida e normaliza a prioridade.
    Aceita apenas 'baixa', 'media' ou 'alta' (case‑insensitive).
    Levanta ValueError para valores diferentes.
    """
    if not isinstance(prioridade, str):
        raise ValueError("Prioridade deve ser uma string.")
    p = prioridade.lower()
    if p not in ("baixa", "media", "alta"):
        raise ValueError("Prioridade deve ser 'baixa', 'media' ou 'alta'.")
    return p


def adicionar_tarefa(
    tarefas: List[Dict[str, Any]],
    descricao: str,
    responsavel: str,
    prazo: str,
    prioridade: str,
) -> None:
    """
    Valida os parâmetros e acrescenta uma nova tarefa (concluida=False) à lista.
    """
    _validar_prazo(prazo)
    prioridade_norm = _validar_prioridade(prioridade)

    tarefa = {
        "descricao": descricao,
        "responsavel": responsavel,
        "prazo": prazo,
        "prioridade": prioridade_norm,
        "concluida": False,
    }
    tarefas.append(tarefa)


def marcar_concluida(tarefas: List[Dict[str, Any]], indice: int) -> None:
    """
    Marca a tarefa de posição *indice* como concluída.
    Levanta IndexError se o índice for inválido.
    """
    if not isinstance(indice, int):
        raise IndexError("Índice deve ser inteiro.")
    if indice < 0 or indice >= len(tarefas):
        raise IndexError("Índice de tarefa inválido.")
    tarefas[indice]["concluida"] = True


def listar_atrasadas(tarefas: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Retorna as tarefas não concluídas cujo prazo é anterior à data atual.
    """
    hoje = date.today()
    atrasadas: List[Dict[str, Any]] = []
    for t in tarefas:
        if not t.get("concluida", False):
            try:
                prazo_date = date.fromisoformat(t["prazo"])
                if prazo_date < hoje:
                    atrasadas.append(t)
            except (KeyError, ValueError, TypeError):
                # Ignora tarefas com prazo ausente ou formato inválido
                continue
    return atrasadas


def relatorio_conclusoes(tarefas: List[Dict[str, Any]]) -> Dict[str, int]:
    """
    Conta quantas tarefas cada responsável concluiu e devolve um dicionário
    {responsavel: quantidade}.
    """
    contagem: Dict[str, int] = {}
    for t in tarefas:
        if t.get("concluida", False):
            resp = t.get("responsavel", "")
            if resp:
                contagem[resp] = contagem.get(resp, 0) + 1
    return contagem


def _imprimir_tarefas(tarefas: List[Dict[str, Any]]) -> None:
    """
    Imprime tarefas com índice para referência.
    """
    if not tarefas:
        print("Nenhuma tarefa encontrada.")
        return
    for i, t in enumerate(tarefas):
        status = "✓" if t.get("concluida", False) else "✗"
        print(
            f"[{i}] {status} {t.get('descricao', '')} | "
            f"Responsável: {t.get('responsavel', '')} | "
            f"Prazo: {t.get('prazo', '')} | "
            f"Prioridade: {t.get('prioridade', '')}"
        )


def main() -> None:
    """
    Interface de linha de comando conforme especificado em "uso".
    """
    if len(sys.argv) < 3:
        print(
            "Uso: python app.py <arquivo.json> <comando> [argumentos...]\n"
            "Comandos:\n"
            '  add "Descrição" "Responsável" YYYY-MM-DD prioridade\n'
            "  done <índice>\n"
            "  overdue\n"
            "  report\n"
            "  list"
        )
        return

    caminho = sys.argv[1]
    comando = sys.argv[2].lower()

    tarefas = carregar_arquivo(caminho)

    try:
        if comando == "add":
            if len(sys.argv) != 7:
                print('Uso: python app.py <arquivo> add "Descrição" "Responsável" YYYY-MM-DD prioridade')
                return
            _, _, descricao, responsavel, prazo, prioridade = sys.argv
            adicionar_tarefa(tarefas, descricao, responsavel, prazo, prioridade)
            salvar_arquivo(tarefas, caminho)
            print("Tarefa adicionada com sucesso.")

        elif comando == "done":
            if len(sys.argv) != 4:
                print("Uso: python app.py <arquivo> done <índice>")
                return
            indice = int(sys.argv[3])
            marcar_concluida(tarefas, indice)
            salvar_arquivo(tarefas, caminho)
            print("Tarefa marcada como concluída.")

        elif comando == "overdue":
            atrasadas = listar_atrasadas(tarefas)
            if not atrasadas:
                print("Nenhuma tarefa atrasada.")
            else:
                print("Tarefas atrasadas:")
                _imprimir_tarefas(atrasadas)

        elif comando == "report":
            relatorio = relatorio_conclusoes(tarefas)
            if not relatorio:
                print("Nenhuma tarefa concluída registrada.")
            else:
                print("Relatório de conclusões por responsável:")
                for resp, qtd in sorted(relatorio.items()):
                    print(f"  {resp}: {qtd}")

        elif comando == "list":
            print("Todas as tarefas:")
            _imprimir_tarefas(tarefas)

        else:
            print(f"Comando desconhecido: {comando}")
            print("Comandos válidos: add, done, overdue, report, list")

    except ValueError as e:
        print(f"Erro de valor: {e}")
    except IndexError as e:
        print(f"Erro de índice: {e}")
    except Exception as e:
        print(f"Erro inesperado: {e}")


if __name__ == "__main__":
    main()
