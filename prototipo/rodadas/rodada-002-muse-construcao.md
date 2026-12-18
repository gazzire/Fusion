# Rodada 002 | Muse | Construção

Ordem do dono, em 17 de dezembro de 2026, às 23 horas e 49 minutos: interligar primeiro o Claude à Muse; o Gemini entra na terceira rodada. Esta rodada é a construção da Muse sobre a rodada de arquitetura do Claude, que reproduziu seis falhas de desenho e propôs cinco fatias.

## Invariantes tocadas

- Ninguém aprova o próprio trabalho: respeitada. Esta construção vai para o ataque do Claude e para a juíza, sem aprovação própria.
- Sentinela em versão fixada, repositório dela intocável: respeitada. Nada foi alterado no repositório da Sentinela.
- Somente o dono funde: respeitada. O trabalho vai para o ramo `semente-001`, dentro do pedido de fusão número dois, aguardando o dono.
- Teto de custo protege de verdade: reforçada nesta rodada, com a trava de preço declarada abaixo.
- Nenhuma chamada paga antes das duas primeiras fatias: respeitada. As duas primeiras fatias são exatamente esta construção.

## A construção

Fatia um, diário de rodada, no arquivo `prototipo/diario.py`: cada chamada a um papel do trio fica gravada numa linha do diário, com a chave da etapa e da entrada. Na retomada, o motor lê o diário e reaproveita o resultado gravado, sem chamar nem cobrar o papel de novo. O motor passou a envolver todas as chamadas pelo diário: arquitetura, interpelação, construção, ataques, correções, revisão final e consenso.

Fatia dois, selo de modo, no motor: cada papel declara se é real ou simulado. O estado pronto para o dono só sai quando os três papéis são reais, o conjunto escondido está limpo e os três concordam. Com qualquer papel simulado, o estado final é `simulado_concluido`, com o motivo nomeando os papéis simulados. O estado gravado no ramo, que antes dizia pronto para o dono em modo simulado, agora diz `simulado_concluido`.

Trava da falha cinco, no motor: papel real pago sem preço declarado não roda. Com preço de entrada e de saída zerados no Claude real, o motor para no estado `parado_preco` e nomeia o motivo, porque teto de custo com preço zero não protege ninguém.

## A prova

- Suíte completa: dezesseis testes, todos verdes, conferidos em 17 de dezembro de 2026, às 23 horas e 54 minutos.
- Teste novo do selo: agentes simulados fecham em `simulado_concluido` e nunca em pronto; três papéis reais com preço declarado fecham em pronto para o dono.
- Teste novo do diário: depois da primeira execução, a retomada com o diário gravado não chama arquitetura, interpelação nem construção de novo. A contagem de chamadas fica igual.
- Teste novo da trava de preço: Claude real com preço zero para em `parado_preco`.
- Execução da Semente 001 em modo automático: estado final `simulado_concluido`, com o selo nomeando os três papéis simulados e o aviso das credenciais que faltam.
- Dois testes antigos afirmavam o comportamento velho, de simulado fechar em pronto. A regra nova, selo de modo, substitui a velha: os testes foram corrigidos para a regra nova, e a correção está registrada aqui para o ataque conferir.

## Limites declarados

- Falha dois, reprodução de ataque sem conferência: continua aberta. É a fatia quatro, reprodução executável.
- Falha três, conjunto escondido dentro da construção: continua aberta. É a fatia três.
- Falha seis, juíza aprova construção vazia: continua aberta. É a fatia cinco.
- O Gemini ainda não trabalhou nesta rodada, por ordem do dono: ele entra na terceira rodada, interpelando esta construção e o ataque do Claude.

## Ataque do Claude e correções

O Claude gravou o desenho e a semente no ramo `semente-001`, registro `6096a22`, e escreveu o ataque executável `rodada-002-claude-ataque.py` com três ataques a esta construção. A Muse rodou o ataque contra as fatias em 18 de dezembro de 2026, à 0 hora e 20 minutos:

- Ataque um, selo de modo: passou na primeira execução.
- Ataque dois, diário sem chamada repetida: falhou na primeira execução, porque o diário só ligava quando o programa principal o passava. Correção: o motor liga o diário por padrão na pasta da ponte de quem executa. Na segunda execução, passou: arquitetura chamada uma única vez em cinco retomadas.
- Ataque três, trava de preço: falhou na primeira execução, porque a trava estava no motor e o ataque confere a montagem dos agentes. Correção: a montagem em modo real recusa preço zero do Claude antes de montar. Na segunda execução, passou. A correção expôs um defeito de importação duplicada do módulo base, corrigido na mesma rodada: todos os adaptadores importam o mesmo módulo, e o teste antigo que protegia a falha um já estava corrigido para a regra nova do selo.

Resultado final do ataque: código de saída zero, sem falha reproduzida nesta rodada. As falhas dois, três e seis da rodada 001 seguem registradas pelo ataque como fora desta rodada, para as fatias três, quatro e cinco.

## Consenso

Ainda não está pronto para o dono: faltam as fatias três, quatro e cinco e a entrada do Gemini na terceira rodada. As fatias um e dois e a trava de preço passaram no ataque executável do Claude e aguardam a entrada no ramo.
