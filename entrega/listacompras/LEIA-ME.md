# ListaCompras

App simples para criar, marcar e limpar itens da lista de compras, com quantidade decimal e unidade opcional.

## Veredito: pronto

23 testes passaram; 23 deles caem num programa vazio

- Testes: 23, falhas: 0, correções: 0
- Construiu: anthropic. Testou: nvidia.
- Chamadas: 7, fichas: 24110, tempo: 129 s

## Como usar

Abra o app no celular ou navegador. Preencha o nome do produto; se quiser, informe a quantidade (pode usar vírgula para decimais) e escolha a unidade ou deixe em branco. Toque em "Adicionar". Cada item aparecerá com uma caixa de seleção; marque quando já o tiver pegado. Quando quiser remover os itens já marcados, toque em "Limpar comprados". A lista é salva automaticamente após cada ação e estará disponível na próxima vez que abrir o app.

Para abrir no computador: dois cliques em `index.html`. Para usar no celular e instalar como aplicativo, os arquivos precisam estar num endereço https: envie `index.html`, `sw.js`, `manifest.webmanifest` e `icone.png` para a sua hospedagem e abra o endereço. No Android, o Chrome mostra Instalar aplicativo no menu; no iPhone, use Compartilhar e Adicionar à Tela de Início. Os dados ficam guardados só no aparelho de quem usa.

## Ficou para depois

- exportar ou compartilhar a lista
- sincronização entre dispositivos
