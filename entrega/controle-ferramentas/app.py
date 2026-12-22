import json
import os
import tempfile
from datetime import datetime, date

# Formato de data esperado
DATA_FMT = "%d/%m/%Y"
# Nome padrão do arquivo de dados
ARQUIVO_PADRAO = "dados.json"


def _validar_data(data_str: str) -> date:
    """Converte a string para ``datetime.date`` ou levanta ValueError."""
    try:
        return datetime.strptime(data_str, DATA_FMT).date()
    except Exception:
        raise ValueError("Data deve estar no formato DD/MM/AAAA")


def carregar_dados(caminho: str) -> list:
    """
    Lê o arquivo JSON indicado e devolve a lista de registros;
    cria lista vazia se o arquivo não existir (e grava o arquivo vazio).
    """
    if not os.path.exists(caminho):
        # Cria o arquivo com lista vazia e devolve [].
        try:
            with open(caminho, "w", encoding="utf-8") as f:
                json.dump([], f, ensure_ascii=False, indent=2)
        except Exception as exc:
            raise ValueError(f"Erro ao criar arquivo de dados: {exc}")
        return []

    try:
        with open(caminho, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        raise ValueError("Arquivo JSON corrompido")
    except Exception as exc:
        raise ValueError(str(exc))


def salvar_dados(caminho: str, registros: list) -> None:
    """
    Grava a lista de registros no arquivo JSON indicado,
    preservando o conteúdo anterior em caso de erro.
    """
    dir_name = os.path.dirname(os.path.abspath(caminho)) or "."
    fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
            json.dump(registros, tmp_file, ensure_ascii=False, indent=2)
        os.replace(tmp_path, caminho)
    except Exception as exc:
        # Remove o temporário e mantém o arquivo original intacto.
        os.remove(tmp_path)
        raise ValueError(f"Erro ao salvar dados: {exc}")


def registrar_emprestimo(caminho: str, ferramenta: str, pessoa: str, data: str) -> None:
    """
    Adiciona um novo registro de empréstimo sem devolução;
    levanta ValueError se já houver empréstimo aberto da mesma ferramenta
    para a mesma pessoa ou se a data estiver fora do formato DD/MM/AAAA.
    """
    _validar_data(data)  # valida formato

    registros = carregar_dados(caminho)

    for reg in registros:
        if (
            reg.get("ferramenta") == ferramenta
            and reg.get("pessoa") == pessoa
            and reg.get("devolucao") is None
        ):
            raise ValueError(
                "Já existe empréstimo aberto para esta ferramenta e pessoa"
            )

    novo = {
        "ferramenta": ferramenta,
        "pessoa": pessoa,
        "emprestimo": data,
        "devolucao": None,
    }
    registros.append(novo)
    salvar_dados(caminho, registros)


def registrar_devolucao(caminho: str, ferramenta: str, pessoa: str, data: str) -> None:
    """
    Marca a devolução de um empréstimo aberto;
    levanta ValueError se não houver registro correspondente
    ou se a data estiver fora do formato.
    """
    _validar_data(data)  # valida formato

    registros = carregar_dados(caminho)

    for reg in registros:
        if (
            reg.get("ferramenta") == ferramenta
            and reg.get("pessoa") == pessoa
            and reg.get("devolucao") is None
        ):
            reg["devolucao"] = data
            salvar_dados(caminho, registros)
            return

    raise ValueError("Empréstimo não encontrado")


def listar_todos(caminho: str) -> None:
    """
    Exibe na tela todos os registros armazenados,
    indicando ferramenta, pessoa, data de empréstimo e data de devolução
    (ou 'não devolvido').
    """
    registros = carregar_dados(caminho)

    if not registros:
        print("Nenhum registro encontrado.")
        return

    for reg in registros:
        devolucao = reg["devolucao"] if reg["devolucao"] is not None else "não devolvido"
        print(
            f"Ferramenta: {reg['ferramenta']}, Pessoa: {reg['pessoa']}, "
            f"Empréstimo: {reg['emprestimo']}, Devolução: {devolucao}"
        )


def listar_atrasados(caminho: str) -> None:
    """
    Exibe as ferramentas emprestadas há mais de 7 dias sem devolução,
    calculando a diferença a partir da data atual do computador.
    """
    registros = carregar_dados(caminho)
    hoje = date.today()
    encontrou = False

    for reg in registros:
        if reg["devolucao"] is None:
            try:
                data_emp = datetime.strptime(reg["emprestimo"], DATA_FMT).date()
            except Exception:
                continue  # ignora registro com data inválida
            diff = (hoje - data_emp).days
            if diff > 7:
                encontrou = True
                print(
                    f"Ferramenta: {reg['ferramenta']}, Pessoa: {reg['pessoa']}, "
                    f"Empréstimo: {reg['emprestimo']} (há {diff} dias)"
                )

    if not encontrou:
        print("Nenhum empréstimo atrasado encontrado.")


def _obter_opcao() -> int:
    """Solicita ao usuário uma opção válida entre 1 e 5."""
    while True:
        try:
            opcao = int(input("Opção: ").strip())
            if 1 <= opcao <= 5:
                return opcao
            print("Opção inválida. Digite um número entre 1 e 5.")
        except ValueError:
            print("Entrada inválida. Digite o número da opção.")


def main() -> None:
    """
    Menu interativo:
    1 - Registrar empréstimo
    2 - Registrar devolução
    3 - Listar ferramentas atrasadas (>7 dias)
    4 - Listar todos os registros
    5 - Sair
    """
    caminho = ARQUIVO_PADRAO

    while True:
        print("\n=== Controle de Ferramentas ===")
        print("1 - Registrar empréstimo")
        print("2 - Registrar devolução")
        print("3 - Listar ferramentas atrasadas (>7 dias)")
        print("4 - Listar todos os registros")
        print("5 - Sair")

        opcao = _obter_opcao()

        if opcao == 1:
            ferramenta = input("Ferramenta: ").strip()
            pessoa = input("Pessoa: ").strip()
            data = input("Data de empréstimo (DD/MM/AAAA): ").strip()
            try:
                registrar_emprestimo(caminho, ferramenta, pessoa, data)
                print("Empréstimo registrado com sucesso.")
            except ValueError as e:
                print(f"Erro: {e}")

        elif opcao == 2:
            ferramenta = input("Ferramenta: ").strip()
            pessoa = input("Pessoa: ").strip()
            data = input("Data de devolução (DD/MM/AAAA): ").strip()
            try:
                registrar_devolucao(caminho, ferramenta, pessoa, data)
                print("Devolução registrada com sucesso.")
            except ValueError as e:
                print(f"Erro: {e}")

        elif opcao == 3:
            try:
                listar_atrasados(caminho)
            except ValueError as e:
                print(f"Erro: {e}")

        elif opcao == 4:
            try:
                listar_todos(caminho)
            except ValueError as e:
                print(f"Erro: {e}")

        else:  # opcao == 5
            print("Encerrando o programa. Até logo!")
            break


if __name__ == "__main__":
    main()
