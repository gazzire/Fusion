# PlayDrive

Reprodutor offline que toca músicas armazenadas no Google Drive, guardando os áudios no aparelho.

## Veredito: pronto

10 testes passaram; 9 deles caem num programa vazio

- Testes: 10, falhas: 0, correções: 1
- Construiu: anthropic. Testou: google.
- Chamadas: 15, fichas: 36625, tempo: 144 s

## Como usar

1. Abra o aplicativo. 2. Toque em "Selecionar músicas"; o seletor de arquivos do celular aparecerá, permitindo escolher um ou vários arquivos de áudio do Google Drive ou de outras pastas. 3. Os arquivos válidos são armazenados no aparelho (IndexedDB) e listados na tela Biblioteca com nome e data de adição. 4. Toque no ícone play ao lado de um arquivo para iniciar a reprodução. 5. Use os botões Anterior, Play/Pause, Próxima e Parar para controlar a música; a reprodução continua mesmo com a tela apagada. 6. Quando fechar o app, todos os áudios permanecem armazenados e a lista será recarregada na próxima abertura.

Para abrir no computador: dois cliques em `index.html`. Para usar no celular e instalar como aplicativo, os arquivos precisam estar num endereço https: envie `index.html`, `sw.js`, `manifest.webmanifest` e `icone.png` para a sua hospedagem e abra o endereço. No Android, o Chrome mostra Instalar aplicativo no menu; no iPhone, use Compartilhar e Adicionar à Tela de Início. Os dados ficam guardados só no aparelho de quem usa.

## Ficou para depois

- Deseja exibir capa da música e outros metadados (título, artista)?
- Quer permitir a criação de playlists nomeadas dentro do app?
- Precisa de botão para compartilhar a música via WhatsApp ou e‑mail?
