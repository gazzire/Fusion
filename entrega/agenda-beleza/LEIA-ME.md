# agenda_beleza

Agenda simples para marcar, cancelar e consultar serviços de salão, com persistência em arquivo.

## Veredito: pronto

19 testes passaram; 17 deles caem num programa vazio

- Testes: 19, falhas: 0, correções: 1
- Construiu: nvidia. Testou: anthropic.
- Chamadas: 9, fichas: 17408, tempo: 50 s

## Como usar

Execute o programa com `python app.py`. Um menu numerado será exibido:
1 - Marcar serviço
2 - Cancelar serviço
3 - Ver agenda do dia
4 - Sair
Escolha a opção digitando o número e siga as instruções (datas como DD/MM/AAAA, horas como HH:MM). O arquivo "agenda.json" será criado/atualizado automaticamente no diretório do programa.

Para abrir: `python app.py`. Para repetir a prova: `python -m unittest test_app`.

## Ficou para depois

- definir mensagem de confirmação ao cancelar
- decidir se será permitido editar uma marcação existente
- definir limite de tamanho para os campos cliente e serviço
