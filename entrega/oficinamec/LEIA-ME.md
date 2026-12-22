# OficinaMec

Site simples para oficina mecânica que exibe serviços, horário e permite solicitar orçamento via WhatsApp com o serviço escolhido.

## Veredito: pronto

13 testes passaram; 10 deles caem num programa vazio

- Testes: 13, falhas: 0, correções: 1
- Construiu: anthropic. Testou: google.
- Chamadas: 11, fichas: 22844, tempo: 84 s

## Como usar

Ao abrir o site, o visitante vê a lista de serviços da oficina e o horário de funcionamento. Ele escolhe o serviço desejado marcando a opção correspondente e clica no botão 'Pedir Orçamento via WhatsApp'. O app valida a escolha, gera a mensagem, monta a URL correta (incluindo o código do país 55) e abre o WhatsApp com o número da oficina já preenchido. Se nenhum serviço for escolhido, aparece a mensagem solicitando a seleção. Todas as informações são estáticas e iguais para todos os visitantes.

Para abrir no computador: dois cliques em `index.html`. Para usar no celular e instalar como aplicativo, os arquivos precisam estar num endereço https: envie `index.html`, `sw.js`, `manifest.webmanifest` e `icone.png` para a sua hospedagem e abra o endereço. No Android, o Chrome mostra Instalar aplicativo no menu; no iPhone, use Compartilhar e Adicionar à Tela de Início. Os dados ficam guardados só no aparelho de quem usa.
