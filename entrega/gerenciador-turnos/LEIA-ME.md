# gerenciador_turnos

Organiza turnos semanais dos funcionários do restaurante, evita conflitos e mostra total de horas trabalhadas.

## Veredito: pronto

15 testes passaram; 15 deles caem num programa vazio

- Testes: 15, falhas: 0, correções: 1
- Construiu: nvidia. Testou: anthropic.
- Chamadas: 9, fichas: 18758, tempo: 55 s

## Como usar

Execute o programa com `python app.py`. Um menu numerado será exibido:
1 – Adicionar turno
2 – Listar todos os turnos
3 – Calcular total de horas por funcionário
4 – Sair
Escolha a opção digitando o número correspondente e siga as instruções (datas DD/MM/AAAA, horários HH:MM).

Para abrir: `python app.py`. Para repetir a prova: `python -m unittest test_app`.

## Ficou para depois

- definir se os turnos podem atravessar a meia‑noite
- quantos turnos por dia são permitidos
- se há limite de horas semanais por funcionário
