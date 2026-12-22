# agenda_beleza

Agenda simples para salão de beleza com marcação, cancelamento e visualização diária, persistindo em arquivo.

## Veredito: pronto

14 testes passaram; 14 deles caem num programa vazio

- Testes: 14, falhas: 0, correções: 3
- Construiu: google. Testou: anthropic.
- Chamadas: 13, fichas: 26191, tempo: 104 s

## Como usar

No terminal, execute python app.py <subcomando> <caminho_arquivo> [parâmetros]. Subcomandos disponíveis:
- marcar <caminho> "Cliente" "Serviço" <data> <hora>
- cancelar <caminho> "Cliente" <data> <hora>
- ver <caminho> <data>
Exemplo: python app.py marcar agenda.json "Laura" "Escova" 2023-10-07 11:30

Para abrir: `python app.py`. Para repetir a prova: `python -m unittest test_app`.

## Ficou para depois

- definir se o programa aceita múltiplos arquivos de agenda ou apenas um padrão
- decidir mensagens de ajuda detalhadas para o usuário
