# Oficina Mecânica - Site de Apresentação

Site de uma página para oficina mecânica com lista de serviços, horário de funcionamento e botão que abre o WhatsApp com o serviço escolhido e campo para o cliente informar o veículo.

## Veredito: reprovado

1 falhas depois de 3 correções

- Testes: 4, falhas: 1, correções: 3
- Construiu: anthropic. Testou: nvidia.
- Chamadas: 14, fichas: 46022, tempo: 161 s
- Teste retirado: `Orçamento via WhatsApp com serviço válido` (O teste espera a mensagem "Abrindo WhatsApp..." mas o número da oficina permanece como placeholder "[seu telefone]". Segundo a especificação, quando o telefone é o placeholder, deve ser exibida a mensagem "Número da oficina não configurado." e o WhatsApp não deve ser aberto. O teste não inclui etapa para configurar um telefone válido.)
- Teste retirado: `Serviço inválido gera erro de validação` (O teste tenta selecionar "Pintura" no campo select de serviço, mas as opções do select são apenas os serviços da lista padrão (ou informados pelo usuário). Como "Pintura" não está na lista, não pode ser selecionado via UI. A especificação define que o select contém apenas serviços válidos; a validação ocorre ao clicar no botão para o serviço já selecionado.)
- Falhou: `(arquivo de testes)`

## Como usar

1. Abra o site no celular ou computador. 2. Veja os serviços oferecidos e o horário de funcionamento. 3. Escolha um serviço no menu "Serviço" ou clique no botão "Orçamento" de um card. 4. Toque em "Pedir orçamento pelo WhatsApp". 5. Se o número da oficina não estiver configurado, verá o aviso "Número da oficina não configurado.". 6. Se configurado, o WhatsApp abre com a mensagem pronta: "Olá, gostaria de um orçamento para *Serviço Escolhido*.

Veículo (modelo e ano): ". 7. O cliente completa o modelo/ano do veículo e envia a mensagem para a oficina.

Para abrir no computador: dois cliques em `index.html`. Para usar no celular e instalar como aplicativo, os arquivos precisam estar num endereço https: envie `index.html`, `sw.js`, `manifest.webmanifest` e `icone.png` para a sua hospedagem e abra o endereço. No Android, o Chrome mostra Instalar aplicativo no menu; no iPhone, use Compartilhar e Adicionar à Tela de Início. Os dados ficam guardados só no aparelho de quem usa.

## Ficou para depois

- Otimização de SEO e meta tags
- Integração com Google Maps para localização
- Área de depoimentos de clientes
- Formulário de contato alternativo (e-mail)
- Configuração real do número de WhatsApp, lista de serviços e horário (depende das respostas das perguntas)
