# estoque_loja

Controle simples de estoque para cadastrar produtos, registrar entradas e saídas, evitando estoque negativo e avisando itens com pouca quantidade.

## Veredito: pronto

18 testes passaram; 18 deles caem num programa vazio

- Testes: 18, falhas: 0, correções: 0
- Construiu: nvidia. Testou: anthropic.
- Chamadas: 7, fichas: 9352, tempo: 30 s

## Como usar

No terminal, importe o módulo app e chame as funções desejadas, passando o caminho do arquivo de estoque. Por exemplo:

```bash
python -c "import app; app.cadastrar_produto('estoque.json','001','Caneta',10)"
python -c "import app; app.registrar_entrada('estoque.json','001',5)"
python -c "import app; app.registrar_saida('estoque.json','001',3)"
python -c "import app; print(app.listar_estoque('estoque.json'))"
python -c "import app; print(app.produtos_em_falta('estoque.json'))"
```

Para abrir: `python app.py`. Para repetir a prova: `python -m unittest test_app`.

## Ficou para depois

- definir se o limite de aviso será configurável por linha de comando ou fixo
- escolher se o programa deve imprimir tabelas formatadas ou JSON puro
