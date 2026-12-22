# gerenciador_tarefas

Gerencia tarefas da equipe com responsável, prazo e prioridade, exibindo as atrasadas e estatísticas de conclusão por pessoa.

## Veredito: reprovado

1 falhas depois de 3 correções

- Testes: 17, falhas: 1, correções: 3
- Construiu: nvidia. Testou: anthropic.
- Chamadas: 14, fichas: 33738, tempo: 143 s
- Falhou: `test_prazo_invalido`

## Como usar

No terminal, execute o script passando o arquivo de dados e a ação desejada:

python app.py tarefas.json add "Revisar contrato" "Mariana" 2023-12-20 alta
python app.py tarefas.json done 3   # marca a tarefa de índice 3 como concluída
python app.py tarefas.json overdue   # lista tarefas atrasadas
python app.py tarefas.json report    # mostra quantas tarefas cada pessoa concluiu

Os índices são mostrados ao listar tarefas (comando list, opcional) e começam em 0.

Para abrir: `python app.py`. Para repetir a prova: `python -m unittest test_app`.

## Ficou para depois

- definir se a prioridade será exibida como número ou texto
- decidir se o programa deve suportar remoção ou edição de tarefas
