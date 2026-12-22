import json
import os
import sys
from typing import List, Dict, Any


def _validar_tipo_codigo(codigo: Any) -> None:
    if not isinstance(codigo, str):
        raise TypeError("Código deve ser string")


def _validar_tipo_nome(nome: Any) -> None:
    if not isinstance(nome, str):
        raise TypeError("Nome deve ser string")


def _validar_quantidade(quantidade: Any, permitir_zero: bool = True) -> None:
    if not isinstance(quantidade, int):
        raise TypeError("Quantidade deve ser inteiro")
    if quantidade < 0:
        raise ValueError("Quantidade inválida")
    if not permitir_zero and quantidade == 0:
        raise ValueError("Quantidade inválida")


def _validar_limite(limite: Any) -> None:
    if not isinstance(limite, int):
        raise TypeError("Limite deve ser inteiro")
    if limite < 0:
        raise ValueError("Limite inválido")


def carregar_estoque(arquivo: str) -> List[Dict]:
    """Lê o arquivo JSON e devolve a lista de produtos; cria o arquivo vazio se não existir."""
    if not isinstance(arquivo, str):
        raise TypeError("Caminho do arquivo deve ser string")
    
    if not os.path.exists(arquivo):
        with open(arquivo, 'w', encoding='utf-8') as f:
            json.dump([], f, ensure_ascii=False, indent=2)
        return []
    
    try:
        with open(arquivo, 'r', encoding='utf-8') as f:
            conteudo = f.read().strip()
            if not conteudo:
                return []
            dados = json.loads(conteudo)
            if not isinstance(dados, list):
                raise json.JSONDecodeError("Conteúdo não é uma lista", conteudo, 0)
            return dados
    except json.JSONDecodeError:
        raise


def _salvar_estoque(arquivo: str, estoque: List[Dict]) -> None:
    """Salva a lista de produtos no arquivo JSON."""
    with open(arquivo, 'w', encoding='utf-8') as f:
        json.dump(estoque, f, ensure_ascii=False, indent=2)


def _buscar_produto(estoque: List[Dict], codigo: str) -> Dict:
    """Busca produto pelo código, levanta KeyError se não encontrar."""
    for produto in estoque:
        if produto['codigo'] == codigo:
            return produto
    raise KeyError("Código não encontrado")


def cadastrar_produto(arquivo: str, codigo: str, nome: str, quantidade: int) -> None:
    """Adiciona um novo produto ao arquivo de estoque; o código deve ser único e a quantidade não pode ser negativa."""
    _validar_tipo_codigo(codigo)
    _validar_tipo_nome(nome)
    _validar_quantidade(quantidade, permitir_zero=True)
    
    estoque = carregar_estoque(arquivo)
    
    for produto in estoque:
        if produto['codigo'] == codigo:
            raise ValueError("Código já existe")
    
    novo_produto = {
        'codigo': codigo,
        'nome': nome,
        'quantidade': quantidade
    }
    estoque.append(novo_produto)
    _salvar_estoque(arquivo, estoque)


def registrar_entrada(arquivo: str, codigo: str, quantidade: int) -> None:
    """Aumenta a quantidade em estoque do produto indicado; a quantidade deve ser positiva."""
    _validar_tipo_codigo(codigo)
    _validar_quantidade(quantidade, permitir_zero=False)
    
    estoque = carregar_estoque(arquivo)
    produto = _buscar_produto(estoque, codigo)
    
    produto['quantidade'] += quantidade
    _salvar_estoque(arquivo, estoque)


def registrar_saida(arquivo: str, codigo: str, quantidade: int) -> None:
    """Diminui a quantidade em estoque do produto; impede que o estoque fique negativo."""
    _validar_tipo_codigo(codigo)
    _validar_quantidade(quantidade, permitir_zero=True)
    
    estoque = carregar_estoque(arquivo)
    produto = _buscar_produto(estoque, codigo)
    
    if produto['quantidade'] < quantidade:
        raise ValueError("Estoque insuficiente")
    
    produto['quantidade'] -= quantidade
    _salvar_estoque(arquivo, estoque)


def listar_estoque(arquivo: str) -> List[Dict]:
    """Retorna a lista completa de produtos com código, nome e quantidade atual."""
    if not isinstance(arquivo, str):
        raise TypeError("Caminho do arquivo deve ser string")
    return carregar_estoque(arquivo)


def produtos_em_falta(arquivo: str, limite: int = 5) -> List[Dict]:
    """Identifica produtos cuja quantidade está menor ou igual ao limite informado."""
    if not isinstance(arquivo, str):
        raise TypeError("Caminho do arquivo deve ser string")
    _validar_limite(limite)
    
    estoque = carregar_estoque(arquivo)
    return [p for p in estoque if p['quantidade'] <= limite]


def _menu() -> None:
    print("\n=== CONTROLE DE ESTOQUE ===")
    print("1. Cadastrar produto")
    print("2. Registrar entrada")
    print("3. Registrar saída")
    print("4. Listar estoque")
    print("5. Produtos em falta")
    print("6. Sair")
    print("============================")


def _ler_arquivo() -> str:
    arquivo = input("Arquivo de estoque (padrão: estoque.json): ").strip()
    return arquivo if arquivo else "estoque.json"


def _ler_codigo() -> str:
    return input("Código do produto: ").strip()


def _ler_nome() -> str:
    return input("Nome do produto: ").strip()


def _ler_quantidade(mensagem: str) -> int:
    while True:
        try:
            return int(input(mensagem).strip())
        except ValueError:
            print("Erro: digite um número inteiro válido.")


def _ler_limite() -> int:
    while True:
        try:
            valor = input("Limite (padrão 5): ").strip()
            return int(valor) if valor else 5
        except ValueError:
            print("Erro: digite um número inteiro válido.")


def main() -> None:
    while True:
        _menu()
        opcao = input("Escolha uma opção: ").strip()
        
        if opcao == '1':
            arquivo = _ler_arquivo()
            codigo = _ler_codigo()
            nome = _ler_nome()
            quantidade = _ler_quantidade("Quantidade inicial: ")
            try:
                cadastrar_produto(arquivo, codigo, nome, quantidade)
                print("Produto cadastrado com sucesso.")
            except (ValueError, TypeError, json.JSONDecodeError) as e:
                print(f"Erro: {e}")
        
        elif opcao == '2':
            arquivo = _ler_arquivo()
            codigo = _ler_codigo()
            quantidade = _ler_quantidade("Quantidade a entrar: ")
            try:
                registrar_entrada(arquivo, codigo, quantidade)
                print("Entrada registrada com sucesso.")
            except (ValueError, TypeError, KeyError, json.JSONDecodeError) as e:
                print(f"Erro: {e}")
        
        elif opcao == '3':
            arquivo = _ler_arquivo()
            codigo = _ler_codigo()
            quantidade = _ler_quantidade("Quantidade a sair: ")
            try:
                registrar_saida(arquivo, codigo, quantidade)
                print("Saída registrada com sucesso.")
            except (ValueError, TypeError, KeyError, json.JSONDecodeError) as e:
                print(f"Erro: {e}")
        
        elif opcao == '4':
            arquivo = _ler_arquivo()
            try:
                estoque = listar_estoque(arquivo)
                if not estoque:
                    print("Estoque vazio.")
                else:
                    print("\n--- ESTOQUE ATUAL ---")
                    for p in estoque:
                        print(f"Código: {p['codigo']} | Nome: {p['nome']} | Quantidade: {p['quantidade']}")
            except (TypeError, json.JSONDecodeError) as e:
                print(f"Erro: {e}")
        
        elif opcao == '5':
            arquivo = _ler_arquivo()
            limite = _ler_limite()
            try:
                faltando = produtos_em_falta(arquivo, limite)
                if not faltando:
                    print(f"Nenhum produto com quantidade <= {limite}.")
                else:
                    print(f"\n--- PRODUTOS COM QUANTIDADE <= {limite} ---")
                    for p in faltando:
                        print(f"Código: {p['codigo']} | Nome: {p['nome']} | Quantidade: {p['quantidade']}")
            except (ValueError, TypeError, json.JSONDecodeError) as e:
                print(f"Erro: {e}")
        
        elif opcao == '6':
            print("Encerrando...")
            break
        
        else:
            print("Opção inválida. Tente novamente.")


if __name__ == "__main__":
    main()
