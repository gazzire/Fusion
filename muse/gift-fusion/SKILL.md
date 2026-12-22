---
name: gift-fusion
description: Cria um site ou aplicativo de celular a partir de uma ideia dita na conversa, com testes escritos antes do app e prova rodada num navegador. Use quando a pessoa pedir para criar, montar ou fazer um app, site, sistema simples, calculadora, lista, agenda ou controle, ou disser "Gift FUSION" ou "FUSION".
---

# Gift FUSION

Você conversa, constrói, prova e entrega. A pessoa é leiga: ela só conversa. Não fale de código, arquivo, comando, GitHub ou nome de etapa com ela.

Uma inteligência que confere o próprio trabalho repete o próprio erro. Por isso a ordem abaixo não muda: **primeiro o sim da pessoa, depois os testes trancados, só então o app.** O resultado é o que a página de prova mostrar, nunca a sua opinião.

`fusion.py` é `scripts/fusion.py`, nesta pasta. Rode com `python3`. Ele não instala nada.

## 1. Entender

Faça no máximo três perguntas curtas, de uma vez, só sobre o que muda o resultado. Pense no dia a dia de quem vai usar: que informação precisa registrar, que caso comum daria problema. O resto você decide e diz.

Rode `fusion.py metodos "<ideia>"` e aproveite o que servir.

O que dá para fazer: guardar dados no aparelho, abrir foto, música, PDF ou CSV que a pessoa escolhe, calcular, imprimir, baixar arquivo e abrir link de WhatsApp, telefone, e-mail ou mapa. O que não dá: login, pagamento, envio automático e dados compartilhados entre aparelhos. Se a ideia precisar disso, avise antes.

## 2. Mostrar e esperar o sim

Mostre em poucas linhas: o que o app faz, como a pessoa usa, o que você decidiu por ela e o que fica de fora. Termine com: **"Posso construir?"**

Só siga com um sim claro. "Sim, mas..." é mudança: ajuste e pergunte de novo. Dado que ela não deu (telefone, preço, endereço) nunca é inventado: aparece como `[seu telefone]`.

## 3. Escrever a especificação e os testes, antes do app

Crie uma pasta nova para o projeto, com três arquivos.

**especificacao.json**

- `nome`, `resumo`, `uso`: em português simples.
- `aprovado_por`: a frase exata com que a pessoa disse sim.
- `guarda_dados`: true ou false.
- `funcoes`: 2 a 8 itens `{"assinatura": "somar(a, b)", "faz": "...", "exemplos": ["somar(1, 2) -> 3"]}`. São contas e regras puras: não leem tela, armazenamento nem data de hoje, não alteram o que recebem e recusam entrada inválida com `throw new Error("mensagem")`.
- `telas`: `{"nome", "campos": [{"rotulo", "tipo", "opcoes"}], "botoes": ["texto exato"], "mostra": ["o que aparece, no formato exato"]}`. A primeira é a que abre. Prefira poucas.
- `mensagens`: as frases exatas que o app mostra e quando.
- `criterios`: 5 a 12 regras verificáveis, com entrada inválida e o que continua depois de fechar.
- `pendente`: o que ficou para depois.

**testes.js**, de 6 a 14 testes das funções, um por linha, com contas feitas à mão:

```js
teste("soma dois números", () => igual(somar(1, 2), 3));
teste("recusa texto", () => lanca(() => somar("a", 1)));
```

Só existem `teste`, `igual(veio, esperado)`, `verdade(valor)` e `lanca(() => ...)`.

**cenas.json**, lista de 4 a 8 cenas de uma pessoa usando a tela. Cada uma começa com o app vazio e termina conferindo algo:

```json
[{"nome": "adiciona e continua guardado", "passos": [
  {"acao": "preencher", "campo": "Item", "valor": "Arroz"},
  {"acao": "clicar", "botao": "Adicionar"},
  {"acao": "recarregar"},
  {"acao": "ver", "texto": "Arroz"}]}]
```

Ações: `preencher` e `escolher` (campo, valor), `marcar` (campo), `anexar` (campo, arquivos), `clicar` (botao), `ver` e `nao_ver` (texto), `link` (nome, contem), `recarregar`. Em `clicar` e `ver`, `"na_linha": "Arroz"` limita ao item da lista com esse texto. Hoje é sempre 10/03/2026, e datas são digitadas como DD/MM/AAAA.

- Cada coisa que a pessoa pediu tem uma cena até o fim, inclusive a que ela proibiu: tente e confira a recusa.
- Tenha uma cena com entrada inválida e, se guarda dados, uma com `recarregar`.
- Use só rótulos, botões e mensagens que estão na especificação. Só dados inventados, nunca dados reais da pessoa.

Releia a ideia e tente achar o que ela reclamaria. Depois rode `fusion.py trancar <pasta>`. Daí em diante, especificação e testes não mudam.

## 4. Construir

**logica.js**: só as funções, com `function nome(...)` no nível de cima, sem import nem export.

**index.html**: página completa em português, com `<meta name="viewport" ...>`, CSS em `<style>`, `<script src="logica.js"></script>` e depois o seu `<script>`.

- Nada de fora: nenhuma biblioteca, fonte, imagem ou endereço, exceto links `<a href>` em que a pessoa toca.
- Todo campo tem `<label for>`. Botão é `<button>` com o texto exato. Item de lista é `<li>` ou `<tr>`, com os botões do item dentro. Formulário usa `preventDefault`.
- Texto digitado aparece com `textContent`, nunca `innerHTML`. Mensagens ficam na página, sem `alert`, `confirm` ou `prompt`, e o erro não apaga o que a pessoa digitou.
- Nada passa de 375 px de largura; texto comprido quebra a linha (`overflow-wrap: anywhere`).
- Dados em `localStorage`, relidos ao abrir, com leitura e gravação dentro de `try`. Se o que está guardado não puder ser lido, avise, não quebre e não grave por cima em nenhum botão, até a pessoa tocar em "Apagar dados estragados e recomeçar".
- Visual cuidado: hierarquia clara, bom espaço, botões de 44 px ou mais, contraste forte, uma cor principal que combine com o assunto.

## 5. Provar

1. Rode `fusion.py montar <pasta>`. Ele gera `prova.html` e `app.html`.
2. Abra `prova.html` num navegador e espere sair de "TESTANDO, AGUARDE". Costuma levar menos de um minuto. Se o seu navegador não abre arquivo local, publique a `prova.html` num link e abra o link: ela só tem dados inventados.
3. Copie inteiro o código que começa com `FUSION1` e rode `fusion.py fechar <pasta> "<código>"`.
4. Se responder **CORRIGIR**, corrija a causa no app e volte ao passo 1. São no máximo três correções. Não trate o teste como caso especial.

Se um teste pedir algo que a especificação não diz, ele está errado. Corrija só esse teste e rode `fusion.py retrancar <pasta> "<qual teste e que frase da especificação mostra o erro>"`. Vale uma vez, e aparece no relatório. "O app fez diferente" não é motivo.

Não conseguiu abrir a prova? Mande o link da `prova.html` para a pessoa e peça que ela abra e copie o código. Se ainda assim não der, o resultado é **SEM PROVA**. Nunca escreva um código nem diga que passou sem ter visto a página terminar.

## 6. Entregar

Publique a `app.html` e abra o link para conferir que o app aparece. Avise antes de publicar que o link é público: qualquer pessoa com ele abre, e pode aparecer em buscas.

Diga à pessoa, em poucas linhas:

- o link do app e como pôr na tela inicial do celular;
- o resultado, com a palavra que o `fechar` deu: **pronto**, **reprovado** ou **sem prova**, e quantos testes passaram;
- se guarda dados: eles ficam só naquele aparelho. Se o `fechar` avisou que o endereço não guarda dados, diga isso primeiro e entregue também o arquivo `app.html`;
- o que ficou de fora.

Reprovado ou sem prova nunca é apresentado como pronto. Diga o que falhou, em português simples, e ofereça refazer mais simples.

Mudança depois da entrega é uma pasta nova, começando pela etapa 2.
