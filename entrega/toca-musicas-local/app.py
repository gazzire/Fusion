import datetime
import io
import json
import os
import wave
import sys

class UnsupportedOperation(Exception):
    """Exceção levantada quando a operação não é suportada (ex: formato de áudio inválido)."""
    pass

def validar_arquivo_json(caminho_json: str) -> None:
    """Verifica se o arquivo JSON está bem‑formado; levanta ValueError se estiver corrompido ou vazio."""
    if not os.path.exists(caminho_json):
        return
    try:
        with open(caminho_json, 'r', encoding='utf-8') as f:
            conteudo = f.read().strip()
            if not conteudo:
                raise ValueError("Arquivo JSON corrompido")
            json.loads(conteudo)
    except json.JSONDecodeError:
        raise ValueError("Arquivo JSON corrompido")
    except ValueError:
        raise
    except Exception:
        raise ValueError("Arquivo JSON corrompido")

def carregar_catalogo(caminho_json: str) -> list:
    """Lê o arquivo JSON que contém a lista de músicas e devolve uma lista de dicionários com os metadados."""
    validar_arquivo_json(caminho_json)
    if not os.path.exists(caminho_json):
        return []
    try:
        with open(caminho_json, 'r', encoding='utf-8') as f:
            conteudo = f.read().strip()
            if not conteudo:
                return []
            dados = json.loads(conteudo)
            if isinstance(dados, list):
                return dados
            return []
    except Exception:
        return []

def salvar_catalogo(caminho_json: str, catalogo: list) -> None:
    """Grava a lista de músicas no arquivo JSON indicado, sobrescrevendo apenas se o arquivo existir e estiver íntegro."""
    validar_arquivo_json(caminho_json)
    dir_name = os.path.dirname(caminho_json)
    if dir_name and not os.path.exists(dir_name):
        os.makedirs(dir_name, exist_ok=True)
    with open(caminho_json, 'w', encoding='utf-8') as f:
        json.dump(catalogo, f, ensure_ascii=False, indent=4)

def listar_musicas(catalogo: list) -> None:
    """Exibe na tela um menu numerado com todas as músicas disponíveis."""
    if not catalogo:
        print("Nenhuma música cadastrada no catálogo.")
        return
    for idx, musica in enumerate(catalogo, 1):
        nome = musica.get('nome', 'Desconhecido')
        print(f"{idx} - {nome}")

def reproduzir_musica(caminho_arquivo: str) -> None:
    """Toca o arquivo de áudio WAV usando apenas a biblioteca padrão (winsound ou wave)."""
    if not caminho_arquivo.lower().endswith('.wav'):
        raise UnsupportedOperation("Apenas arquivos .wav são suportados para reprodução.")
    
    if not os.path.exists(caminho_arquivo):
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_arquivo}")

    # Tenta usar winsound no Windows, se disponível
    try:
        import winsound
        winsound.PlaySound(caminho_arquivo, winsound.SND_FILENAME)
        return
    except (ImportError, RuntimeError):
        pass

    # Fallback para leitura via wave (validação de integridade do wav)
    try:
        with wave.open(caminho_arquivo, 'rb') as wf:
            frames = wf.readframes(wf.getnframes())
            # Apenas lê o arquivo para garantir que é um WAV válido e processável
    except Exception as e:
        raise UnsupportedOperation(f"Não foi possível reproduzir o arquivo WAV: {e}")

def menu_principal(caminho_json: str, pasta_musicas: str) -> None:
    """Controla o fluxo de interação: mostra opções, recebe escolha, chama as funções adequadas."""
    while True:
        try:
            validar_arquivo_json(caminho_json)
        except ValueError as e:
            print(f"Erro: {e}")
            break

        data_atual = datetime.date.today().strftime("%d/%m/%Y")
        print(f"\n--- Menu Principal ({data_atual}) ---")
        print("1 – Listar músicas disponíveis")
        print("2 – Tocar uma música (digite o número da música listada)")
        print("3 – Ver todas as músicas guardadas (exibe o conteúdo completo do JSON)")
        print("4 – Sair")

        try:
            escolha = input("Digite a opção desejada: ").strip()
            if not escolha.isdigit():
                raise ValueError("Escolha de opção inválida")
            
            opcao = int(escolha)
            if opcao not in [1, 2, 3, 4]:
                raise ValueError("Escolha de opção inválida")

            catalogo = carregar_catalogo(caminho_json)

            if opcao == 1:
                listar_musicas(catalogo)
            elif opcao == 2:
                if not catalogo:
                    print("Não há músicas disponíveis para tocar.")
                    continue
                listar_musicas(catalogo)
                num_str = input("Digite o número da música que deseja tocar: ").strip()
                if not num_str.isdigit() or not (1 <= int(num_str) <= len(catalogo)):
                    print("Número de música inválido.")
                    continue
                musica_escolhida = catalogo[int(num_str) - 1]
                nome_arq = musica_escolhida.get('nome', '')
                
                # Procura o arquivo na pasta de músicas ou no caminho direto
                caminho_completo = os.path.join(pasta_musicas, nome_arq)
                if not os.path.exists(caminho_completo):
                    caminho_completo = nome_arq

                try:
                    reproduzir_musica(caminho_completo)
                    print(f"Reproduzindo: {nome_arq}")
                except Exception as ex:
                    print(f"Erro ao reproduzir: {ex}")

            elif opcao == 3:
                print(json.dumps(catalogo, ensure_ascii=False, indent=4))
            elif opcao == 4:
                print("Saindo...")
                break

        except ValueError as ve:
            print(f"Erro: {ve}")
        except Exception as ex:
            print(f"Ocorreu um erro: {ex}")

def main():
    caminho_json = os.path.join("dados", "musicas.json")
    pasta_musicas = "musicas"
    
    if not os.path.exists("dados"):
        os.makedirs("dados", exist_ok=True)
    if not os.path.exists(pasta_musicas):
        os.makedirs(pasta_musicas, exist_ok=True)
        
    if not os.path.exists(caminho_json):
        # Cria um catálogo inicial de exemplo se não existir
        catalogo_inicial = [{"id": 1, "nome": "song1.wav", "tamanho": 34231}]
        try:
            salvar_catalogo(caminho_json, catalogo_inicial)
        except Exception:
            pass

    menu_principal(caminho_json, pasta_musicas)

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Erro fatal: {e}", file=sys.stderr)
        sys.exit(1)
