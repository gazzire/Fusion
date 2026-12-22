# gerenciador_tarefas

App de tarefas da equipe com responsável, prazo e prioridade, que exibe atrasadas e conta concluídas por pessoa.

## Veredito: pronto

19 testes passaram; 19 deles caem num programa vazio

- Testes: 19, falhas: 0, correções: 1
- Construiu: nvidia. Testou: anthropic.
- Chamadas: 9, fichas: 21407, tempo: 61 s

## Como usar

Execute o programa com `python app.py`. Um menu numerado será exibido:
1) Adicionar tarefa
2) Marcar tarefa como concluída
3) Listar tarefas atrasadas
4) Mostrar quantidade de tarefas concluídas por pessoa
5) Sair
Digite o número da opção desejada e siga as instruções na tela, informando datas como DD/MM/AAAA. Todos os dados são gravados automaticamente no arquivo padrão `tarefas.json`.

Para abrir: `python app.py`. Para repetir a prova: `python -m unittest test_app`.

## Ficou para depois

- definir se o usuário pode editar ou remover tarefas
- decidir se o relatório de concluídas será ordenado
- escolher se a prioridade será exibida como texto ou número
