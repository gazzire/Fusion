import json
import os
import re
import sys
from datetime import datetime

ARQUIVO_DADOS = "dados.json"


def carregar_dados(caminho: str) -> dict:
    """
    Lê o arquivo JSON indicado e devolve o dicionário de dados;
    levanta ValueError se o conteúdo estiver corrompido.
    Se o arquivo não existir, cria‑o com a estrutura vazia
    ``{'clientes': []}`` e o devolve.
    """
    if not os.path.exists(caminho):
        # cria arquivo vazio com a estrutura correta
        dados_vazios = {"clientes": []}
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(dados_vazios, f, ensure_ascii=False, indent=2)
        return dados_vazios

    # arquivo existe
    with open(caminho, "r", encoding="utf-8") as f:
        conteudo = f.read()

    # conteúdo vazio ou apenas espaços é considerado corrompido
    if not conteudo.strip():
        raise ValueError("Arquivo JSON vazio ou corrompido.")

    try:
        dados = json.loads(conteudo)
    except json.JSONDecodeError as e:
        raise ValueError(f"Arquivo JSON corrompido: {e}") from e

    if not isinstance(dados, dict) or "clientes" not in dados:
        raise ValueError("Estrutura inválida: chave 'clientes' ausente.")
    return dados


def salvar_dados(dados: dict, caminho: str) -> None:
    """
    Grava o dicionário de dados no arquivo JSON indicado,
    preservando formatação legível.
    """
    # Serializa primeiro para validar; só escreve se der certo
    texto = json.dumps(dados, ensure_ascii=False, indent=2)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(texto)


def _validar_data(data_str: str) -> None:
    """
    Valida formato DD/MM/AAAA; levanta ValueError se inválido.
    O formato exige exatamente dois dígitos para dia e mês.
    """
    if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", data_str):
        raise ValueError("Data inválida. Use o formato DD/MM/AAAA.")
    try:
        datetime.strptime(data_str, "%d/%m/%Y")
    except ValueError as e:
        raise ValueError("Data inválida. Use o formato DD/MM/AAAA.") from e


def _validar_valor(valor: float) -> None:
    """Valida se valor é positivo; levanta ValueError caso contrário."""
    if not isinstance(valor, (int, float)) or valor <= 0:
        raise ValueError("Valor do serviço deve ser um número positivo.")


def _encontrar_cliente(dados: dict, nome: str) -> dict | None:
    for cliente in dados["clientes"]:
        if cliente["nome"] == nome:
            return cliente
    return None


def _encontrar_carro_por_placa(dados: dict, placa: str) -> tuple[dict, dict] | tuple[None, None]:
    """Retorna (cliente, carro) se encontrar a placa; senão (None, None)."""
    for cliente in dados["clientes"]:
        for carro in cliente["veiculos"]:
            if carro["placa"] == placa:
                return cliente, carro
    return None, None


def _placa_existe(dados: dict, placa: str) -> bool:
    _, carro = _encontrar_carro_por_placa(dados, placa)
    return carro is not None


def adicionar_cliente(dados: dict, nome: str, telefone: str) -> None:
    """Inclui um novo cliente com nome e telefone; cria a lista de veículos vazia para ele."""
    if _encontrar_cliente(dados, nome):
        raise ValueError(f"Cliente '{nome}' já cadastrado.")
    dados["clientes"].append({
        "nome": nome,
        "telefone": telefone,
        "veiculos": []
    })


def adicionar_carro(dados: dict, cliente_nome: str, modelo: str, placa: str) -> None:
    """Associa ao cliente existente um novo carro com modelo e placa; inicia o histórico de serviços vazio."""
    cliente = _encontrar_cliente(dados, cliente_nome)
    if not cliente:
        raise ValueError(f"Cliente '{cliente_nome}' não encontrado.")
    if _placa_existe(dados, placa):
        raise ValueError(f"Placa '{placa}' já cadastrada.")
    cliente["veiculos"].append({
        "modelo": modelo,
        "placa": placa,
        "historico": []
    })


def registrar_servico(dados: dict, placa: str, data: str, valor: float) -> None:
    """Adiciona ao histórico do carro identificado pela placa um serviço com data (DD/MM/AAAA) e valor."""
    _validar_data(data)
    _validar_valor(valor)
    _, carro = _encontrar_carro_por_placa(dados, placa)
    if not carro:
        raise ValueError(f"Veículo com placa '{placa}' não encontrado.")
    carro["historico"].append({
        "data": data,
        "valor": float(valor)
    })


def listar_tudo(caminho: str) -> None:
    """Carrega e imprime na tela, de forma legível, todos os clientes, veículos e serviços armazenados."""
    dados = carregar_dados(caminho)
    if not dados["clientes"]:
        print("Nenhum cliente cadastrado.")
        return
    for cliente in dados["clientes"]:
        print(f"\nCliente: {cliente['nome']} | Telefone: {cliente['telefone']}")
        if not cliente["veiculos"]:
            print("  (nenhum veículo)")
        for carro in cliente["veiculos"]:
            print(f"  Veículo: {carro['modelo']} | Placa: {carro['placa']}")
            if not carro["historico"]:
                print("    (nenhum serviço)")
            for servico in carro["historico"]:
                print(f"    Serviço: Data={servico['data']} | Valor=R$ {servico['valor']:.2f}")


def _ler_opcao() -> int:
    while True:
        try:
            opcao = int(input("Escolha uma opção: ").strip())
            if 1 <= opcao <= 5:
                return opcao
            print("Opção inválida. Digite um número entre 1 e 5.")
        except ValueError:
            print("Entrada inválida. Digite apenas o número da opção.")


def _ler_nao_vazio(prompt: str) -> str:
    while True:
        valor = input(prompt).strip()
        if valor:
            return valor
        print("Campo obrigatório. Tente novamente.")


def _ler_float_positivo(prompt: str) -> float:
    while True:
        try:
            valor = float(input(prompt).strip().replace(",", "."))
            if valor > 0:
                return valor
            print("Valor deve ser positivo.")
        except ValueError:
            print("Número inválido. Use ponto ou vírgula como separador decimal.")


def main() -> None:
    print("=== Oficina - Cadastro de Clientes, Veículos e Serviços ===")
    while True:
        print("\nMenu:")
        print("1) Cadastrar cliente")
        print("2) Cadastrar carro")
        print("3) Registrar serviço")
        print("4) Listar tudo")
        print("5) Sair")
        opcao = _ler_opcao()

        if opcao == 1:
            nome = _ler_nao_vazio("Nome do cliente: ")
            telefone = _ler_nao_vazio("Telefone: ")
            try:
                dados = carregar_dados(ARQUIVO_DADOS)
                adicionar_cliente(dados, nome, telefone)
                salvar_dados(dados, ARQUIVO_DADOS)
                print("Cliente cadastrado com sucesso.")
            except ValueError as e:
                print(f"Erro: {e}")

        elif opcao == 2:
            cliente_nome = _ler_nao_vazio("Nome do cliente: ")
            modelo = _ler_nao_vazio("Modelo do carro: ")
            placa = _ler_nao_vazio("Placa (ex: ABC-1234): ").upper()
            try:
                dados = carregar_dados(ARQUIVO_DADOS)
                adicionar_carro(dados, cliente_nome, modelo, placa)
                salvar_dados(dados, ARQUIVO_DADOS)
                print("Carro cadastrado com sucesso.")
            except ValueError as e:
                print(f"Erro: {e}")

        elif opcao == 3:
            placa = _ler_nao_vazio("Placa do veículo: ").upper()
            data = _ler_nao_vazio("Data do serviço (DD/MM/AAAA): ")
            valor = _ler_float_positivo("Valor do serviço: ")
            try:
                dados = carregar_dados(ARQUIVO_DADOS)
                registrar_servico(dados, placa, data, valor)
                salvar_dados(dados, ARQUIVO_DADOS)
                print("Serviço registrado com sucesso.")
            except ValueError as e:
                print(f"Erro: {e}")

        elif opcao == 4:
            try:
                listar_tudo(ARQUIVO_DADOS)
            except ValueError as e:
                print(f"Erro ao listar: {e}")

        elif opcao == 5:
            print("Encerrando o programa. Até logo!")
            break


if __name__ == "__main__":
    main()
