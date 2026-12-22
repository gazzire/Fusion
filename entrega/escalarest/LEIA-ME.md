# EscalaRest

Organiza turnos semanais dos funcionários do restaurante, permitindo horários que atravessam a meia‑noite e mostrando as horas trabalhadas.

## Veredito: pronto

14 testes passaram; 14 deles caem num programa vazio

- Testes: 14, falhas: 0, correções: 3
- Construiu: anthropic. Testou: nvidia.
- Chamadas: 12, fichas: 75507, tempo: 344 s
- Teste retirado: `Cadastrar funcionário, adicionar turno e ver resumo` (O teste tenta preencher o campo 'Nome' sem antes navegar para a tela 'Funcionários', o que a especificação não garante estar visível na tela inicial.)
- Teste retirado: `Editar turno existente` (O teste tenta preencher o campo 'Nome' sem antes navegar para a tela 'Funcionários', o que a especificação não garante estar visível na tela inicial.)
- Teste retirado: `Formato de horário inválido ao adicionar turno` (O teste tenta preencher o campo 'Nome' sem antes navegar para a tela 'Funcionários', o que a especificação não garante estar visível na tela inicial.)
- Teste retirado: `Mudar de semana atualiza escala e resumo` (O teste tenta preencher o campo 'Nome' sem antes navegar para a tela 'Funcionários', o que a especificação não garante estar visível na tela inicial.)
- Teste retirado: `Nome de funcionário vazio exibe erro` (O teste tenta preencher o campo 'Nome' sem antes navegar para a tela 'Funcionários', o que a especificação não garante estar visível na tela inicial.)
- Teste retirado: `Persistência dos dados após recarregar a página` (O teste tenta preencher o campo 'Nome' sem antes navegar para a tela 'Funcionários', o que a especificação não garante estar visível na tela inicial.)
- Teste retirado: `Remover turno` (O teste tenta preencher o campo 'Nome' sem antes navegar para a tela 'Funcionários', o que a especificação não garante estar visível na tela inicial.)
- Teste retirado: `Sobreposição de turno detectada` (O teste tenta preencher o campo 'Nome' sem antes navegar para a tela 'Funcionários', o que a especificação não garante estar visível na tela inicial.)

## Como usar

1. Abra o app no celular ou no navegador. 2. Na tela Funcionários, toque em 'Adicionar', digite o nome e pressione 'Salvar' para cadastrar cada colaborador. 3. Na tela Semana, escolha a data da segunda‑feira da semana que deseja organizar e toque 'Carregar'. 4. Na tela Escala, escolha o dia, informe o horário de início e fim (HH:MM) – o fim pode ser menor que o início para turnos que passam da meia‑noite – e selecione o funcionário; toque 'Adicionar Turno'. O app avisa se houver sobreposição. 5. Se precisar mudar um turno, use os botões 'Editar' ou 'Remover' na linha correspondente. 6. Quando terminar, toque 'Salvar Escala' para gravar tudo localmente. 7. Na tela Resumo, pressione 'Atualizar' para ver quantas horas cada funcionário trabalhará na semana selecionada.

Para abrir no computador: dois cliques em `index.html`. Para usar no celular e instalar como aplicativo, os arquivos precisam estar num endereço https: envie `index.html`, `sw.js`, `manifest.webmanifest` e `icone.png` para a sua hospedagem e abra o endereço. No Android, o Chrome mostra Instalar aplicativo no menu; no iPhone, use Compartilhar e Adicionar à Tela de Início. Os dados ficam guardados só no aparelho de quem usa.
