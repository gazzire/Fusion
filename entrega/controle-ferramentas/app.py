import json
import os
import re
from datetime import datetime
from typing import List, Dict, Any


_DATE_REGEX = re.compile(r"^\d{2}/\d{2}/\d{4}$")


def _validar_data(data_str: str) -> datetime:
    """
    Valida e converte string no formato DD/MM/AAAA para ``datetime``.
    O formato deve ser exatamente dois dígitos para dia, dois para mês
    e quatro para o ano (ex.: 01/09/2023). Qualquer desvio levanta
    ``ValueError``.
    """
    if not _DATE_REGEX.match(data_str):
        raise ValueError("Data inválida. Use o formato DD/MM/AAAA.")
    try:
        return datetime.strptime(data_str, "%d/%m/%Y")
    except ValueError as exc:
        # Data fora do calendário (ex.: 31/02/2023)
        raise ValueError("Data inválida. Use o formato DD/MM/AAAA.") from exc


def _calcular_dias(data_inicio: str, data_fim: str) -> int:
    """Calcula diferença em dias entre duas datas no formato DD/MM/AAAA."""
    inicio = _validar_data(data_inicio)
    fim = _validar_data(data_fim)
    return (fim - inicio).days


def carregar_dados(caminho: str) -> List[Dict[str, Any]]:
    """
    Lê o arquivo JSON e devolve a lista de empréstimos;
    levanta ``ValueError`` se o arquivo estiver corrompido.
    """
    if not os.path.exists(caminho):
        return []
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            conteudo = f.read().strip()
            if not conteudo:
                return []
            dados = json.loads(conteudo)
            if not isinstance(dados, list):
                raise ValueError("Arquivo corrompido: raiz não é uma lista.")
            return dados
    except json.JSONDecodeError as e:
        raise ValueError(f"Arquivo corrompido: JSON inválido ({e}).") from e


def salvar_dados(caminho: str, dados: List[Dict[str, Any]]) -> None:
    """
    Grava a lista completa de empréstimos no arquivo JSON;
    se falhar, não altera o arquivo existente.
    """
    temp_caminho = caminho + ".tmp"
    try:
        with open(temp_caminho, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        os.replace(temp_caminho, caminho)
    except Exception:
        # Remove o arquivo temporário caso algo dê errado
        if os.path.exists(temp_caminho):
            try:
                os.remove(temp_caminho)
            except Exception:
                pass
        raise


def registrar_emprestimo(
    caminho: str, ferramenta: str, pessoa: str, data_emprestimo: str
) -> None:
    """
    Adiciona um novo empréstimo ativo ao arquivo;
    levanta ``ValueError`` se a data estiver fora do formato ou se já houver
    empréstimo ativo da mesma ferramenta para a mesma pessoa.
    """
    _validar_data(data_emprestimo)
    dados = carregar_dados(caminho)

    for registro in dados:
        if (
            registro["ferramenta"] == ferramenta
            and registro["pessoa"] == pessoa
            and registro["devolvido"] is None
        ):
            raise ValueError(
                "Já existe empréstimo ativo desta ferramenta para esta pessoa."
            )

    novo = {
        "ferramenta": ferramenta,
        "pessoa": pessoa,
        "emprestado": data_emprestimo,
        "devolvido": None,
    }
    dados.append(novo)
    salvar_dados(caminho, dados)


def registrar_devolucao(
    caminho: str, ferramenta: str, pessoa: str, data_devolucao: str
) -> None:
    """
    Marca a devolução de um empréstimo ativo;
    levanta ``ValueError`` se não houver registro ativo correspondente
    ou se a data estiver inválida.
    """
    _validar_data(data_devolucao)
    dados = carregar_dados(caminho)

    encontrado = False
    for registro in dados:
        if (
            registro["ferramenta"] == ferramenta
            and registro["pessoa"] == pessoa
            and registro["devolvido"] is None
        ):
            registro["devolvido"] = data_devolucao
            encontrado = True
            break

    if not encontrado:
        raise ValueError(
            "Nenhum empréstimo ativo encontrado para esta ferramenta e pessoa."
        )

    salvar_dados(caminho, dados)


def listar_ativos(caminho: str) -> List[Dict[str, Any]]:
    """Retorna todos os empréstimos que ainda não foram devolvidos."""
    dados = carregar_dados(caminho)
    return [r for r in dados if r["devolvido"] is None]


def listar_atrasados(caminho: str, data_referencia: str) -> List[Dict[str, Any]]:
    """
    Retorna empréstimos ativos cujo período entre a data de empréstimo e a
    data de referência seja maior que 7 dias;
    levanta ``ValueError`` se a data de referência estiver fora do formato.
    """
    _validar_data(data_referencia)
    ativos = listar_ativos(caminho)
    atrasados = []
    for registro in ativos:
        dias = _calcular_dias(registro["emprestado"], data_referencia)
        if dias > 7:
            atrasados.append(registro)
    return atrasados


# ---------- Funções auxiliares para o menu ----------
def _ler_opcao() -> str:
    return input("Escolha uma opção: ").strip()


def _ler_nao_vazio(prompt: str) -> str:
    while True:
        valor = input(prompt).strip()
        if valor:
            return valor
        print("Entrada não pode ser vazia.")


def _menu() -> None:
    print("\n=== Controle de Ferramentas ===")
    print("1 – Registrar empréstimo")
    print("2 – Registrar devolução")
    print("3 – Listar empréstimos ativos")
    print("4 – Listar empréstimos atrasados (>7 dias)")
    print("5 – Sair")


def main() -> None:
    caminho_arquivo = "dados.json"
    while True:
        _menu()
        opcao = _ler_opcao()
        if opcao == "1":
            try:
                ferramenta = _ler_nao_vazio("Ferramenta: ")
                pessoa = _ler_nao_vazio("Pessoa: ")
                data = _ler_nao_vazio("Data do empréstimo (DD/MM/AAAA): ")
                registrar_emprestimo(caminho_arquivo, ferramenta, pessoa, data)
                print("Empréstimo registrado com sucesso.")
            except ValueError as e:
                print(f"Erro: {e}")
        elif opcao == "2":
            try:
                ferramenta = _ler_nao_vazio("Ferramenta: ")
                pessoa = _ler_nao_vazio("Pessoa: ")
                data = _ler_nao_vazio("Data da devolução (DD/MM/AAAA): ")
                registrar_devolucao(caminho_arquivo, ferramenta, pessoa, data)
                print("Devolução registrada com sucesso.")
            except ValueError as e:
                print(f"Erro: {e}")
        elif opcao == "3":
            ativos = listar_ativos(caminho_arquivo)
            if not ativos:
                print("Nenhum empréstimo ativo.")
            else:
                print("\nEmpréstimos ativos:")
                for r in ativos:
                    print(
                        f"  - {r['ferramenta']} | {r['pessoa']} | emprestado em {r['emprestado']}"
                    )
        elif opcao == "4":
            try:
                data_ref = _ler_nao_vazio("Data de referência (DD/MM/AAAA): ")
                atrasados = listar_atrasados(caminho_arquivo, data_ref)
                if not atrasados:
                    print("Nenhum empréstimo atrasado.")
                else:
                    print("\nEmpréstimos atrasados (>7 dias):")
                    for r in atrasados:
                        dias = _calcular_dias(r["emprestado"], data_ref)
                        print(
                            f"  - {r['ferramenta']} | {r['pessoa']} | emprestado em {r['emprestado']} | {dias} dias"
                        )
            except ValueError as e:
                print(f"Erro: {e}")
        elif opcao == "5":
            print("Saindo...")
            break
        else:
            print("Opção inválida. Tente novamente.")


if __name__ == "__main__":
    main()
