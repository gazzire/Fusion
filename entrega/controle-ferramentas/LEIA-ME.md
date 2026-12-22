# controle_ferramentas

Programa para registrar empréstimos e devoluções de ferramentas e identificar atrasos.

## Veredito: pronto

17 testes passaram; 17 deles caem num programa vazio

- Testes: 17, falhas: 0, correções: 1
- Construiu: openai. Testou: anthropic.
- Chamadas: 10, fichas: 16789, tempo: 99 s

## Como usar

Execute o programa com `python app.py`. Um menu numerado em português será exibido:
1 – Registrar empréstimo
2 – Registrar devolução
3 – Listar empréstimos ativos
4 – Listar empréstimos atrasados (>7 dias)
5 – Sair
Digite o número da opção e siga as instruções (datas no formato DD/MM/AAAA).

Para abrir: `python app.py`. Para repetir a prova: `python -m unittest test_app`.
