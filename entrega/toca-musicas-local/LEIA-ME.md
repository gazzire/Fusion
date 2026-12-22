# toca_musicas_local

Reprodutor simples de músicas armazenadas localmente, com interface de menu em português.

## Veredito: pronto

17 testes passaram; 11 deles caem num programa vazio

- Testes: 17, falhas: 0, correções: 1
- Construiu: google. Testou: anthropic.
- Chamadas: 10, fichas: 22030, tempo: 601 s

## Como usar

Execute `python app.py`. O programa mostrará um menu numerado em português: 
1 – Listar músicas disponíveis
2 – Tocar uma música (digite o número da música listada)
3 – Ver todas as músicas guardadas (exibe o conteúdo completo do JSON)
4 – Sair
Digite a opção desejada e siga as instruções na tela. As datas, se solicitadas, devem ser inseridas como DD/MM/AAAA. O programa usa o arquivo `dados/musicas.json` no diretório atual para armazenar os metadados das músicas.

Para abrir: `python app.py`. Para repetir a prova: `python -m unittest test_app`.

## Ficou para depois

- Como obter as músicas do Google Drive sem usar internet ou bibliotecas externas
- Formato de áudio suportado pelo módulo padrão (ex.: .wav) e como reproduzi‑lo
- Caminho padrão onde os arquivos de áudio serão armazenados
