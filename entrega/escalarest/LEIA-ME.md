# EscalaRest

App offline para montar turnos semanais de funcionários, evitar sobreposições, suportar turnos após a meia-noite e somar horas trabalhadas.

## Veredito: pronto

15 testes passaram; 15 deles caem num programa vazio

- Testes: 15, falhas: 0, correções: 0
- Construiu: anthropic. Testou: google.
- Chamadas: 11, fichas: 26148, tempo: 93 s

## Como usar

Abra o app e veja os dias da semana. Toque em um dia para ver os turnos cadastrados ou toque em 'Adicionar Turno' para inserir funcionário, dia e horários. O app avisa se houver sobreposição ou horário errado. Toque em qualquer turno para editar ou excluir. Use 'Resumo da Semana' para ver quantas horas cada funcionário vai trabalhar no formato de horas e minutos. Use 'Limpar Semana' para reiniciar a escala. Tudo fica salvo no seu celular.

Para abrir no computador: dois cliques em `index.html`. Para usar no celular e instalar como aplicativo, os arquivos precisam estar num endereço https: envie `index.html`, `sw.js`, `manifest.webmanifest` e `icone.png` para a sua hospedagem e abra o endereço. No Android, o Chrome mostra Instalar aplicativo no menu; no iPhone, use Compartilhar e Adicionar à Tela de Início. Os dados ficam guardados só no aparelho de quem usa.

## Ficou para depois

- formato de exportação da escala (CSV, PDF ou nenhum)
- limite máximo de horas por funcionário, se houver
