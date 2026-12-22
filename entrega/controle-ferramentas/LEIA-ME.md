# controle_ferramentas

Programa simples para registrar empréstimos e devoluções de ferramentas e identificar itens atrasados há mais de 7 dias.

## Veredito: pronto

16 testes passaram; 15 deles caem num programa vazio

- Testes: 16, falhas: 0, correções: 1
- Construiu: openai. Testou: anthropic.
- Chamadas: 7, fichas: 16329, tempo: 33 s

## Como usar

Execute o programa com `python app.py`. Será exibido um menu numerado:
1 - Registrar empréstimo
2 - Registrar devolução
3 - Listar ferramentas atrasadas (>7 dias)
4 - Listar todos os registros
5 - Sair
Digite o número da opção desejada e siga as instruções (datas no formato DD/MM/AAAA).

Para abrir: `python app.py`. Para repetir a prova: `python -m unittest test_app`.

## Ficou para depois

- definir se será permitido registrar empréstimo de mais de uma ferramenta ao mesmo tempo
- decidir se o usuário pode editar ou remover registros existentes
