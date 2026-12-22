# FUSION | Desenho oficial

André Luiz Gazire Maia, 17/12/2026. Aprovado pelo dono nesta data.

## O que é

O FUSION liga IAs em rodadas divergentes automáticas que se
atacam e constroem uma ideia do começo ao fim, a partir de uma
semente plantada pelo dono. Nenhuma IA liga direto para a outra: um
orquestrador faz a ponte. O portal é o GitHub: a semente vira issue,
as rodadas vivem em PR, comentários e checks, e a proteção de branch
segura todos, inclusive as IAs.

O diferencial: a Auditoria Sentinela vai dentro do FUSION, como
juíza embutida de cada rodada. Debate entre IAs já existe; juiz de
código determinístico dentro do processo, não.

## Regra de fronteira

O repositório da Sentinela (gazzire/auditoria-sentinela) não é
alterado pelo FUSION: nada de commit, branch ou mudança lá. O FUSION
é projeto e repositório separados e consome a Sentinela como
dependência em versão fixada, só leitura. A Sentinela evolui no
repositório dela, pelo processo dela.

## Papéis

Revisado e aprovado pelo dono em 18/12/2026: o processo roda com
dois lados e cabe inteiro na assinatura do dono.

- **Claude raciocina:** desenho, arquitetura, ataque fundo de lógica
  com reprodução executável e, no fim, revisão final como divisor de
  mares. O Claude não executa.
- **Muse executa e prova:** interpela o desenho com conferência na
  fonte, constrói, roda testes, opera o GitHub. O ataque dela é
  reprodução, não opinião.
- **Sentinela e CI:** terceiro voto, sem opinião. Executam as
  reproduções e julgam cada rodada.
- **André é a partida:** um toque por rodada, e só ele funde.

Quem executa não aprova o próprio trabalho. Com dois lados, a
Sentinela, as reproduções executadas e o conjunto escondido são
obrigatórios, não apoio.

## A rodada

1. **Semente fechada:** ideia, invariantes e critério de pronto.
   Sem invariante declarada, o motor não parte.
2. **Claude arquiteta:** desenho quebrado em fatias com interfaces
   fechadas. Quem desenha não constrói.
3. **Muse interpela o desenho** antes de qualquer código, com
   conferência na fonte. Defeito de premissa morre aqui.
4. **Muse constrói e prova:** fatia por fatia, com testes e
   conferência na fonte.
5. **Ataque cruzado completo:** Claude ataca a construção, Muse
   ataca o desenho com a prova.
   Cada ataque traz reprodução da falha ou declaração explícita de
   nenhuma falha. Alarme falso vira limite declarado, não abre
   rodada.
6. **Conjunto escondido:** parte dos ataques fica guardada e só roda
   no fim, contra o código já corrigido.
7. **Sentinela julga cada rodada**, em versão fixada na semente.
   Escape bloqueia.
8. **Revisão final do Claude:** separa o que está de pé do que
   melhora. A melhoria volta para a rodada e passa pelo ataque dos
   outro lado e pela Sentinela. O revisor final propõe, não decreta.
9. **Consenso:** os dois lados declaram concordância ou divergência.
   Divergência com reprodução reabre a rodada; sem reprodução, o
   dono decide e o dissenso fica registrado.
10. **Parada e fusão:** duas rodadas limpas seguidas, conjunto
    escondido limpo e consenso dos dois chamam o dono. Fusão e
    publicação só com ordem do dono. Teto de 100 rodadas por semente.

## O ciclo automático

Aprovado pelo dono em 18/12/2026. Sem bate e volta de mensagens:
o dono dá a partida e o resto anda pelo repositório.

1. **André dá a partida:** diz "segue" para a Muse. É o único toque
   da rodada.
2. **Muse executa o pacote inteiro:** lê o pacote da rodada no ramo
   da semente, executa todas as tarefas dele, prova e empurra o
   resultado em `prototipo/rodadas/resultado-muse-*.json`, num único
   empurrão.
3. **Orquestrador acorda:** somente no empurrão que traz resultado
   da Muse, ou por ordem do dono. Empurrão de qualquer outro arquivo
   não acorda nada.
4. **Claude raciocina:** pela ação oficial do Claude Code, com
   `CLAUDE_CODE_OAUTH_TOKEN` da assinatura do dono, sem cobrança
   extra. Ataca a construção com reprodução executável e grava o
   próximo pacote completo para a Muse.
5. **Sentinela e CI julgam:** executam as reproduções e julgam a
   rodada. Limpa conta como rodada limpa; com falha, o pacote da Muse
   já sai com a correção pedida.
6. **Pronto para o dono:** duas rodadas limpas e conjunto escondido
   limpo avisam o dono no pedido de fusão.

### Cuidados obrigatórios do ciclo

- **Robô permitido:** a ação do Claude Code só aceita robôs listados
  na entrada `allowed_bots`. O robô da automação do FUSION entra
  nessa lista pelo nome exato, e somente ele. O curinga `'*'` é
  proibido: em repositório público ele deixa aplicativos de fora
  acionarem o Claude com pedidos que eles controlam.
- **Acordar só com resultado da Muse:** o gatilho de empurrão do
  orquestrador filtra pelo caminho
  `prototipo/rodadas/resultado-muse-*.json`.
- **Diário impede chamada repetida:** cada passo vira um registro
  único no diário de rodada. Antes de chamar qualquer lado, o motor
  confere o diário; passo já registrado não é chamado de novo, nem
  depois de falha, retomada ou empurrão repetido.
- **Selo de modo:** modo simulado nunca termina em
  `pronto_para_o_dono`.

## Variáveis

- **Semente:** ideia em uma frase, invariantes, critério de pronto.
- **Rodada:** formato fechado de ataque, alternância obrigatória.
- **Juiz:** Sentinela em modo fechado, versão fixada por semente.
- **Métrica:** escapes, alarmes falsos e custo por rodada registrados.
- **Parada:** consenso mais duas rodadas limpas, teto de 100, ou
  chamada do dono.

## Base empírica

O mecanismo foi provado à mão em 17/12/2026: 98 arquivos de rodadas
de ataque entre Muse e Claude construíram a Auditoria Sentinela em
um dia, e um gerador de variações achou 52 escapes que três revisões
tinham perdido. O FUSION automatiza o que já funcionou.

## Protótipo

Primeiro passo: uma semente real, motor local de rodadas com
adaptadores por IA, Sentinela de juíza e consenso no fim. Provado
numa semente, o limite abre.

## Melhorias de processo (rodada de 18/12/2026, ordem do dono)

Inspiradas em agent-debate, agent-arena, Agora, MetaGPT, AutoGen,
CrewAI e CAMEL, adaptadas ao FUSION. Nada de colaboracao sem
ataque: o FUSION continua construindo, provando e fundindo so
pela mao do dono.

1. Registro de disputas unico (`prototipo/disputas.py` e
   `prototipo/rodadas/disputas.json`): toda divergencia ganha
   linha com estado aberta, fechada ou estacionada. Abrir exige
   evidencia no formato arquivo:linha. Fechar exige reproducao
   executavel citada. Dissenso de quem perdeu fica gravado.
2. Evidencia obrigatoria: objecao e afirmacao de ataque citam
   arquivo e linha. Sem evidencia, nao conta.
3. Estacionamento: ideia fora do escopo da semente estaciona no
   registro, nao entra na construcao.
4. Analise independente: Gemini e Claude gravam a propria
   leitura antes de ler um ao outro. Sem ancora.
5. Sintese que aprende: no fim da rodada, o que a divergencia
   ensinou vira regra permanente gravada neste desenho.
   Primeira regra nascida assim: todo registro carrega o modo
   de origem (licao do escape B1).
6. Modelos de passagem fixos por papel
   (`prototipo/modelos/modelos-de-passagem.md`), com ficha de
   papel: objetivo e limite escritos.
7. Parada proposta: qualquer papel propoe parar com motivo; a
   parada so vale com confirmacao do terceiro voto com
   evidencia.
8. Destrave por terceiro dialogo: divergencia sem reproducao
   dos dois lados chama o Gemini para formular a reproducao
   que falta.
9. Resultado da Muse so afirma o que o commit traz: cada item
   de `construido` cita arquivo:linha presente no diff, e a
   contagem de testes vem copiada da saida do `unittest`, nao de
   memoria (licao da rodada 004: fluxo declarado e nao alterado,
   25 testes declarados para 23 reais).
10. Correcao de falha reproduz a falha original ponta a ponta:
    o teste da correcao faz o caso que quebrou quebrar de novo
    antes do conserto e passar depois (licao da rodada 004).
11. Cadeia de fallback e provada contra o caso em que o primeiro
    item falha na chamada real: lista de disponibilidade nao
    garante chamada aceita (licao da rodada 004, modelo do
    Gemini).
12. Tratamento de falha cobre a falha dentro do proprio tratamento:
    excecao nascida dentro de um `except` nao e pega pelo `except`
    irmao. Ler o corpo de um erro, fechar conexao e gravar o motivo
    entram no caminho de falha e sao provados com o caso que
    quebra ali dentro (licao da rodada 005, escape E5).
13. "Nunca sai com excecao" protege a forma da resposta, nao so o
    tipo da falha: JSON valido que nao e o objeto esperado e
    texto de erro que vai para arquivo versionado passam por
    validacao de forma e por redacao da credencial antes de
    qualquer `.get` ou gravacao (licao da rodada 005, escape E6).
14. Todo o corpo de um `except` e caminho de falha: `print`,
    gravacao e leitura ali dentro entram na prova com o caso que
    quebra. Texto que vem de fora e vai para arquivo ou saida e
    normalizado (substituto isolado, caractere nao gravavel) antes
    de imprimir ou gravar, e a gravacao final fica dentro do `try`
    (licao da rodada 006, escape E7).
15. O juiz nao pula o que nao encontra: ataque obrigatorio
    ausente falha o passo do CI, nunca passa verde. Teste do
    fluxo prende a obrigatoriedade (licao da rodada 006, escape
    E8).
16. Correcao de classe de falha varre o projeto inteiro: texto que
    vem de fora (resposta de IA, corpo de erro) e normalizado na
    entrada e de novo em todo caminho que grava ou imprime, no
    diario, no motor e nos adaptadores, nao so no arquivo apontado.
    O teste da correcao cobre cada caminho de gravacao e prova que o
    diario nao chama o lado duas vezes quando o texto traz
    substituto isolado (licao da rodada 007, escape E9).
17. Valor que abre um portao tem tipo exato e forma validada: consenso,
    selo, escape e parada comparam com `is True` (texto "false" ou
    "nao" e verdadeiro em Python) e validam que a resposta e um
    objeto antes de qualquer `.get`. A entrega de quem executa (o
    resultado da Muse) so e apagada depois de validada, para a forma
    errada nao perder a entrega nem repetir a chamada. Citacao
    arquivo:linha de resultado se confere por maquina contra o
    commit (licao da rodada 008, escapes E10 a E13).
18. Campo que decide o caminho tem tipo e voto de veredito e lido:
    todo campo da resposta de um papel que o motor le para decidir
    (`melhorias`, `de_pe`, `reproducao`, `concorda`) tem tipo validado
    na entrada do adaptador e de novo no motor, e todo voto de
    veredito que o formato fechado pede e lido pelo portao com
    `is True`; validar so que a resposta e objeto nao basta. A
    entrega de quem executa so e apagada depois de registrada no
    diario (quem apaga e quem chama o diario). Limite declarado por
    "nao ha gancho" passa pelo ataque. Contagem em ataque e piso,
    nunca igualdade com a rodada anterior. A regra 9 tem dois usos:
    item "construido" cita linha do diff; item de cobertura cita
    linha da arvore do commit, e a maquina confere existencia e linha
    (licao da rodada 009, escapes E14 a E16).
19. Modulo novo que guarda estado em arquivo compartilhado: grava
    antes de mudar a memoria (ou desfaz a mudanca se a gravacao
    falhar), recarrega e confere versao ou trava na hora de gravar
    (duas instancias nao perdem escrita uma da outra), valida o tipo
    de toda entrada e a forma do arquivo lido (excecao crua nao sai),
    e confere por maquina a evidencia que vira acerto: arquivo e
    linha existem na arvore, comando executado tem saida registrada.
    Item "construido" so vale com linha que o diff traz (existencia
    de linha nao basta), e a conferencia de citacao cobre todo
    `resultado-muse-*.json`, nao so os de rodada (licao da rodada
    011, escapes E17 a E22).
20. Biblioteca de skills: a Biblioteca Geral e a estante unica do
    FUSION. Quem executa pega a ficha emprestada para a rodada, um
    emprestimo aberto por ficha por vez, usa o metodo e devolve com
    relatorio de uso: resultado (funcionou ou falhou), onde foi
    aplicada e evidencia conferida por maquina (arquivo e linha
    existentes na arvore, ou comando executado com a saida
    registrada). O historico de uso fica gravado na ficha e nunca
    apaga: cada devolucao acrescenta um registro. Emprestimo sem
    devolucao quando a rodada fecha e atraso e vira aviso para o
    dono. A escolha de ficha para um problema segue a ordem de uso
    provado: mais acertos primeiro, depois mais usos, depois o
    codigo. O modulo e `prototipo/biblioteca.py`, com prova em
    `testes/test_biblioteca.py`.
21. Reler antes de gravar nao e trava: estado compartilhado em
    arquivo grava dentro de uma secao critica inteira (ler, decidir,
    gravar) sob trava de arquivo por descritor aberto (`fcntl.flock`,
    nao `lockf`, que nao separa duas instancias no mesmo processo) ou
    conferencia de versao no instante da gravacao; o arquivo temporario
    tem nome unico por gravacao; toda falha do sistema de arquivos
    dentro da gravacao vira o erro do proprio modulo (a frase "nenhuma
    excecao crua" vale para o OSError tambem); e leitura que alimenta
    aviso ou decisao tambem relê o disco. A prova de concorrencia usa
    processos reais disputando a mesma ficha, mais um caso
    deterministico que injeta a segunda instancia na janela entre ler e
    gravar; duas instancias em serie nao provam trava. Ataque do
    Claude que deriva por mudanca legitima da arvore e recalibrado pelo
    Claude: a Muse declara a deriva nos limites e nao edita o arquivo;
    reparo de emergencia dela so vale com ratificacao hunk a hunk do
    Claude na rodada seguinte (licao da rodada 012, escapes E23 a E25). O caso de processos reais
    tem numero que faz a propriedade nomeada quebrar no codigo anterior
    (50 processos deram dupla concessao em 3 de 3 repeticoes; 4 nao),
    e o teste afirma a propriedade (um unico emprestimo aberto), nao so
    a ausencia de excecao (licao da rodada 013).
22. Prova de concorrencia afirma tres propriedades, nao uma: (a) com a
    mesma ficha, um unico emprestimo aberto e um unico ok; (b) com
    fichas distintas, todo ok devolvido a quem chamou esta gravado no
    disco (nenhuma escrita aceita e depois apagada por outra instancia);
    (c) o arquivo definitivo continua JSON valido depois da disputa. Quem
    prova so (a) deixa a perda de registro com fichas distintas de pe,
    porque ela nao aparece como dupla concessao (licao da reapreciacao
    014: 50 processos com fichas distintas deram ok diferente do disco em
    4 de 5 repeticoes). Ataque que roda teste por `python -I` usa
    `unittest discover`, nunca nome de modulo (`-I` tira o diretorio
    atual do caminho e o erro vira falsa falha). Objecao que cita linha
    se confere pelo que a linha contem, nao pelo que a objecao diz dela.
23. Reaproveitar o veredito de um ataque (registro de saidas para nao
    executar de novo) so vale com chave que cubra tudo que o veredito
    le: arvore de codigo, arquivo do ataque, ambiente (inclusive a pasta
    da Sentinela e sua versao), historico do git e versao do Python. Mesma
    arvore com `FUSION_SENTINELA` vazia deu suite OK contra FAILED com 26
    erros. Ataque cujo veredito varia entre execucoes na mesma arvore
    (concorrencia com processos reais: 5 processos deram dupla concessao em
    3 a 7 de 8 repeticoes) nunca entra no registro, e quem entra traz prova
    de determinismo declarada no arquivo do ataque. Registro novo em arquivo
    compartilhado nasce com as regras 19, 21 e 22. O juiz do GitHub continua
    rodando tudo sem registro, como palavra final (licao da reapreciacao 015,
    proposta do juiz sem repeticao).
24. Interpelacao e objecao nao se reescrevem no mesmo nome de arquivo:
    cada texto novo do interpelador ganha numero proprio e a resposta cita
    o commit do texto que enfrentou. `interpelacao-gemini-013.md` foi
    regravado quatro vezes, e as respostas 013 a 015 do Claude falam de
    versoes que o arquivo ja nao mostra; so o git as guarda. Linha e
    campo que a objecao cita se conferem pelo conteudo e pelo lugar onde
    estao (o campo `o_que_ainda_nao_foi_conferido` morava no `.json`, nao
    na linha do `.md` citada) (licao da reapreciacao 016).
25. Evidencia por simbolo tem uma unica fonte e uma impressao que nao depende
    da versao do Python: o coletor e a impressao moram em `kernel/evidence.py`
    e os modulos do prototipo o chamam, nao o copiam (copia so com teste de
    paridade que compara os dois sobre a arvore inteira: 15 de 878 simbolos
    unicos para o kernel saiam recusados como ambiguos pela copia). A
    impressao nao pode ser `sha256(ast.dump(no))` solto: o formato do
    `ast.dump` mudou na 3.13 e o mesmo simbolo teve `49391374...` em 3.12 e
    `d33d8178...` em 3.14. A prova cunha numa versao e confere em outra. O
    contrato de evidencia e o mesmo em todo modulo que a recebe: arquivo
    dentro da arvore e linha existente no formato antigo (`/etc/hostname:1` e
    `arquivo:99999` entravam em disputa). Todo texto de fora que o modulo
    grava e normalizado (substituto isolado) antes do `json.dump`, e a
    captura da gravacao cobre `UnicodeEncodeError` junto de `OSError` (a frase
    "nenhuma excecao crua" vale para o modulo inteiro). Teste novo prende cada
    recusa pelo que ela faz: a prova e a mutacao (remover a recusa quebra o
    teste); criterio de aprovacao da ordem do dono com tres casos pede tres
    testes (duplicidade, constante de modulo, deslocamento). Reparo "passo 0B"
    de ataque do Claude pela Muse so vale se o ataque continuar rodando contra
    a arvore o mesmo conjunto de itens: preparar o caso que quebrou (por
    exemplo apontar a raiz para uma pasta com o arquivo citado) e proibido
    trocar a prova por "quebra declarada" que dispensa o original (licao da
    rodada 017, escapes E26 a E31).
26. Reversao devolve a ultima arvore atacada e julgada, nao "o commit anterior":
    o revert da construcao 017 (`31af180`) restaurou `31af180^`, que era a
    tentativa `bb61916`, nunca atacada nem revertida. Resultado: suite com 53
    falhas contra 184 OK na base `0e38263`, `test_forma_consenso_008` de 15 para
    2 testes e `test_revisao_final_009` de 19 para 2, `prototipo/motor.py` sem
    nenhuma funcao, `flock` de 8 ocorrencias para 0 e `from prototipo.erros`
    quebrando sob `python -I`. Reverter uma construcao reprovada confere por
    maquina que cada arquivo volta ao hash da ultima base julgada e que a suite
    dessa base roda verde antes de qualquer correcao nova; pacote cujo chao
    mudou ganha nome novo (regra 24). Contagem de testes por arquivo e piso
    (regra 18): nome de teste existente nao some. O campo `tarefa` do resultado
    da Muse e o do pacote, conferido por quem grava
    (`prototipo/executora_github.py::gravar_resultado_e_registrar`) e por quem
    fecha a pendencia (`kernel/watchdog.py::pacote_pendente` hoje resolve so pelo
    nome do arquivo) (licao da rodada 018, escapes E32 a E36).
27. Tarefa so vale se quem executa consegue cumpri-la: a executora do GitHub
    manda ao modelo um trecho do pacote e do desenho, nunca o conteudo dos
    arquivos (`prototipo/executora_github.py::montar_mensagens`), e aplica o que
    volta como arquivo inteiro. Ordem de "gravar o conteudo exato de <commit>"
    ou de "mudar o minimo num arquivo existente" nao e cumprivel assim: o
    pacote 019 pediu a restauracao de dez arquivos e o modelo devolveu
    `biblioteca.py` com 66 linhas (base 550), `disputas.py` com 50 (363),
    `executora_github.py` sem `main` (249 para 37), a suite com 7 falhas e 29
    erros, e o resultado afirmou "restaurados". Regras: (a) restauracao de
    arvore e mecanica e e do dono, por `git checkout <base> -- <arquivos>`;
    o pacote a declara como pre-condicao e nao a pede ao modelo; (b) pacote para
    a executora que nao envia o conteudo atual escreve so arquivo novo, ate a
    executora enviar o arquivo ou aplicar patch; (c) construcao com `testes_ok`
    falso nunca vai para o ramo da semente: o fluxo grava so o resultado e
    descarta o resto antes do commit (o fluxo da executora empurrava com
    `git add -A`, escape E43); (d) afirmacao de restauracao no resultado se
    confere por maquina, hash a hash contra a base, e `tarefa` do resultado e a
    do pacote; (e) "executora sai 0" nao prova que construiu: arquivo de
    entrada sem `main` sai verde sem fazer nada, e o ataque roda o arquivo de
    entrada do fluxo (licao da rodada 019, escapes E37 a E44).
28. Filtro de caminho decide pelo caminho normalizado e pelo escopo, nao pelo
    texto cru: `prototipo/executora_github.py::validar_caminhos` recusava
    `kernel/porteiro.py` e `.github/workflows/` por `startswith` e deixava
    passar `./kernel/porteiro.py`, `kernel//porteiro.py` e
    `.github//workflows/x.yml`; a executora regravou o Porteiro e o estado do
    ciclo na prova. Lista de proibidos nao basta: a executora so escreve o que
    o pacote lista em `dados.escopo_positivo.arquivos` (lista de permitidos,
    caminho normalizado, recusa se a normalizacao mudar o texto). Campo que
    identifica a tarefa e que o portao le (`tarefa`, `gravado_em`) e gravado por
    quem grava a partir do pacote e do relogio, nunca copiado da resposta do
    modelo, e a pendencia so fecha lendo o conteudo (tarefa igual e `testes_ok`
    true), nao pelo nome do arquivo. Seletor de "mais recente" nao usa campo que
    o proprio arquivo declara: `prototipo/interpelacao_gemini.py::resultado_mais_recente`
    escolheu um documento do dono de 19/12 sobre outra semente e deixou de fora
    a entrega nova sem `gravado_em`, e o interpelador fez tres objecoes sobre o
    arquivo errado; a ordem vem do git (commit), e a objecao se confere pelo
    arquivo que ela diz ter lido. Comando de pre-condicao do dono se verifica em
    worktree contra o HEAD vigente antes de gravar o pacote, e quando o chao muda
    o pacote ganha nome novo; reversao por `git revert` ou por PR devolve o pai,
    nao a ultima base julgada (regra 26 repetida: o PR 22 devolveu `bb61916`), e
    o comando do dono e `git checkout <base> -- <arquivos>` por hash (licao da
    rodada 020, escapes E45 a E50).
29. O pacote e o executor falam o mesmo formato, provado ponta a ponta: o
    campo que o pacote declara e o campo que o codigo le sao o mesmo, e o teste
    carrega o `pacote-muse.json` real do ramo, nao um pacote de brinquedo.
    `prototipo/governanta_github.py::pacote_de_engenharia` le `dados.escapes` e
    `dados.plano`; o pacote 021 trazia `dados.escapes_a_provar` e
    `dados.escopo_positivo`, e `planejar` o recusou com `pacote_sem_tarefa` (E51).
    Campo desconhecido do pacote recusa com o nome dele, nunca some em silencio.
    O escopo que a regra 28 atribui ao pacote (`dados.escopo_positivo.arquivos`)
    e o que `interpretar_resposta` confere; o escopo derivado do plano so pode
    estreitar, nunca alargar (E52: escopo estreito no pacote e plano largo
    deixaram escrever em `prototipo/juiz.py`). Pacote novo do Claude passa por
    `planejar` antes de ser gravado e o plano aprovado lista exatamente os
    arquivos que o pacote quer. Interpelacao sobre arvore que o dono trocou
    nao reabre rodada: o ataque refaz cada objecao na arvore vigente (licao
    da rodada 021, escapes E51 e E52).
30. Pacote que manda o executor usar um arquivo existente traz o contrato dele:
    quem grava o pacote confere o que o executor recebe, nao so o que o pacote
    declara. `prototipo/governanta_github.py::montar_mensagens` envia ao modelo o
    pacote (8000 caracteres), o estado, um trecho do desenho e o plano, nunca o
    codigo do alvo: o pacote 022 mandou provar E51 e E52 chamando `planejar` e
    `interpretar_resposta` e o texto enviado (14863 caracteres) trouxe 0 das 5
    assinaturas procuradas; a Governanta entregou `testes_ok` falso com 0 linhas de
    veredito (E53). Regras: (a) pacote que pede chamar, importar ou testar codigo
    existente carrega as assinaturas e um exemplo minimo de uso em `instrucoes`,
    e o pacote inteiro cabe nos 8000 caracteres enviados; (b) o Claude confere por
    maquina, antes de gravar, que as assinaturas citadas chegam em
    `montar_mensagens` e que `planejar` aprova o pacote (regra 29); (c) prova de
    defeito de formato usa pacote sintetico no formato antigo, nunca o
    `pacote-muse.json` vigente, que o proprio ramo ja corrigiu; (d) citacao de
    objecao que nao resolve na arvore (simbolo inexistente, arquivo ausente) nao
    abre nem fecha disputa: o fato verdadeiro dentro dela e reproduzido por conta
    propria; (e) ataque que depende de pacote de dependencias externas confere o
    import antes e declara NAO RODOU, nunca verde (licao da rodada 022, escape E53).
31. Pacote e plano falam do mesmo conjunto, e falha de suite so vira regressao
    depois de conferido o ambiente que a rodou: `prototipo/governanta_github.py::pacote_de_engenharia`
    deriva as fugas, e portanto os testes de aceitacao do plano, de `dados.escapes`;
    o pacote 023 listava E51, E52 e E53 ali e nomeava so dois testes nas
    `instrucoes`, e `planejar` aprovou um plano que exigia `test_aceitacao_E53`
    (E54). Regras: (a) antes de gravar o pacote, o Claude confere por maquina que os
    ids de `plano.testes_aceitacao` de `planejar(pacote)` sao exatamente os testes que
    as `instrucoes` nomeiam; escape que nao tem prova a escrever fica em `por_que_mudou`,
    nunca em `dados.escapes`; (b) o resultado da Governanta com falha de suite se
    atribui pelo fluxo do commit que o gerou: o `governanta.yml` de `c873e6b` nao
    instalava `anti-surto` e `conexao-viva`, e a suite sem eles da 11 falhas e 2
    erros (o resultado trazia `failures=11`), ambiente e nao regressao; (c)
    `saida_testes` cortada em 1000 caracteres nao enumera os testes que falharam, e o
    que nao se enumera nao se afirma: o ataque declara o resto como nao reproduzivel
    (os 26 erros alem do ambiente da 023), e a lista de `FAIL` e `ERROR` por nome e
    melhoria do dono na Governanta, nao pedido ao modelo; (d) objecao que cita arquivo
    de resultado ou de teste se confere contra a arvore: `resultado-muse-rodada-023-...`
    nao existe (o resultado e da Governanta) e `testes/test_aceitacao_viva.py` nao existe
    (o teste mora em `testes/test_portoes_conexao_viva.py`) (licao da rodada 023,
    escape E54).
    Correcao do dono ganha ataque proprio na rodada seguinte, e o ataque refaz
    a arvore vigente depois de integrar o remoto (a arvore do dono mudou em
    `410b49d` e `fe59c61` enquanto eu atacava `aa7d055`). Teste que prova correcao
    de formato usa fixture congelada por hash, nunca o `pacote-muse.json` vigente
    (`testes/test_escapes_e51_e52_e53.py:62` deixou a suite com 1 falha em 787 e
    nenhuma construcao `testes_ok` enquanto isso durar); funcao publica que promete
    `(plano, recusas)` captura os erros do proprio escopo e devolve recusa nomeada
    (`planejar` lancava `CaminhoRepetido`, `SubidaDePasta` e `CaminhoAbsoluto`, e
    `main` a chama sem `try`, E56); a regra 29 vale em todo nivel do pacote, inclusive
    dentro de `dados.plano.tarefas` (E57). Pacote do Claude que depende de suite verde
    traz `pre_condicao_do_dono` com comando verificado em worktree do HEAD (o dono resolveu E55 por fixture em `cc04f04` antes do pacote sair), e o ramo
    espera o dono antes da Muse (escapes E54 a E57).
32. Prova de escape tem tres saidas e o codigo de saida as separa: `CONFIRMADO`
    (sai 1), `NAO CONFIRMADO` (sai 0) e `NAO RODOU` (sai 2). `provas/aceitacao_e56_e57.py:76`
    terminava em `sys.exit(1)` incondicional, entao com o dono corrigido a prova diria
    `NAO CONFIRMADO` nos dois e sairia 1, igual a `NAO RODOU` (E59). Excecao so vira
    veredito de escape quando e do tipo que o defeito promete (`CaminhoRepetido`,
    `SubidaDePasta`, `CaminhoAbsoluto`, `EscopoErro`); qualquer outra e `NAO RODOU`, nunca
    `CONFIRMADO` nem `NAO CONFIRMADO` (o pacote 024 mandou o contrario e a construcao
    obedeceu: reproducao que segue o contrato e falha do contrato, e o ataque a registra
    como limite do pacote, nao como escape da construcao). O teste de uma prova liga o
    veredito ao `returncode` e prova o codigo de saida com arvore temporaria e
    `planejar` de mentira. Item de `construido` tem a forma `arquivo:NUMERO` ou
    `arquivo::simbolo#impressao`; `provas/aceitacao_e56_e57.py:execucao` passou pelo
    fluxo porque a forma so existe no prompt (`prototipo/governanta_github.py:389`) e o
    fluxo copia o que o modelo diz (`:900`) (E58). Quem grava o resultado confere cada
    item contra o commit antes de gravar; o pacote pede arquivo novo quando o arquivo
    existente teria de ser reescrito (regra 27b), por isso a prova v2 tem nome novo.
    Objecao que cita arquivo inexistente (`RESULTADO DA MUSE::`) ou o commit-base como
    diff (`f7dbeba` nao traz a prova; a construcao esta em `3e1e8a0`) se confere pelo
    que o commit traz (licao da rodada 024, escapes E58 e E59).
33. Tentativa sem entrega nao e rodada, e falha de provedor trava o nome da tarefa:
    a construcao 025 parou em 600,007 s (`construcao_rapida`), com `construido` vazio,
    `testes_ok` falso e nenhum dos dois arquivos na arvore. O ataque nao tem o que
    atacar: reproduz so a falha da tentativa com transporte simulado, nao conta rodada
    nem limpa nem suja, e entra em `reapreciacoes` do estado. O mesmo nome de tarefa nao
    se reexecuta: `prototipo/governanta_github.py:1350` sai com `nada a construir` quando
    ja ha `resultado-governanta-<tarefa>.json`, inclusive com `testes_ok` falso. A nova
    tentativa e pacote de nome novo (regras 24, 26 e 28) e quem grava o pacote confere
    antes que nao existe resultado com aquele nome. Mensagem de falha se le pelo codigo
    que a escreve: "erro de um modelo mais `timeout apos`"
    (`prototipo/governanta_rodada_rapida.py::chamar_primeiro_saudavel`) so nasce com
    futuro pendente, entao havia pelo menos dois modelos na corrida e "tentativa unica sem
    fallback" nao se sustenta; reproduz-se a forma da mensagem antes de aceitar ou recusar
    a objecao. Arquivo ja gerado e faturado fica no ponto de salvamento (`rapido`) e na
    area de preparacao, nao e descarte silencioso. A lacuna `nenhuma_ficha_cobre` guarda o
    texto cru do pacote por desenho (`prototipo/engenharia_plano.py:197`) e nao entra no
    prompt. Limites do fluxo, do dono e nao pedidos ao modelo: segunda passada para falha
    de provedor, resultado que nao trave o nome quando a causa e o provedor, e mensagem
    que nomeie o modelo que travou (licao da rodada 025).
