# Guia de Uso do Usuário

## 1. Instalar

Instale o pacote com um comando só: `pip install gift-fusion`.

Tudo funciona com a biblioteca padrão do Python, você não precisa instalar pacotes extras para os aplicativos gerados.

## 2. Colocar as próprias inteligências

Configure as chaves de acesso das inteligências que você já usa (por exemplo, Gemini, Claude ou modelos locais).

Cada chave fica no seu próprio ambiente, fora do código do projeto.

O sistema testa quais estão saudáveis e usa sempre a primeira disponível que responder rápido.

## 3. Escrever a ideia

Descreva o que você quer resolver em frases simples, como se explicasse para um colega.

O sistema devolve uma lista organizada separando:

Confirmado: o que você disse claramente.

Inferido: o que o sistema completou para dar sentido ao fluxo.

Pendente: o que ficou para uma próxima etapa.

Conflito: qualquer ponto que precisa da sua decisão antes de construir.

## 4. Aprovar a especificação

Leia o resumo curto dos arquivos que serão criados e do critério de aceitação.

Resolva os pontos marcados como conflito ou pendente, se quiser mudar algo.

Quando estiver de acordo, aprove a especificação para iniciar a construção.

## 5. Receber o produto com a prova

Você acompanha o andamento em frases diretas, sem jargão técnico.

Ao final, o produto passa por dois portões de verificação e pelos testes automáticos.

Você recebe:

os arquivos do aplicativo pronto;

as instruções de uso em linguagem simples;

o custo medido da execução;

o relatório final salvo com a prova do que passou (e o que não tiver prova fica marcado claramente como sem_prova).
