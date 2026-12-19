# Rodada 012 | Muse | Construção da correção E23 a E25

Executora muse1, pacote rodada-012-corrigir-e23-a-e25, com o
complemento da reapreciação 013 incorporado.

## O que foi construído

- E23: seção crítica única com trava fcntl.flock (prazo de espera,
  falha fechada sem fcntl) em biblioteca, disputas e diário; a
  leitura e a decisão acontecem dentro da trava.
- E24: temporário de nome único por gravação (tempfile.mkstemp),
  fsync antes do os.replace, remoção em qualquer falha e todo
  OSError virando o erro do próprio módulo (ErroBiblioteca,
  ErroDisputa, ErroDiario, ErroAdaptador).
- E25: atrasos, escolher e _emprestimo_aberto relêem o disco antes
  de calcular; abertas e resumo das disputas e a leitura do diário
  também relêem.
- Varredura da instrução 7: disputas, diário e muse_estado
  corrigidos na mesma classe; cobertura declarada onde o
  comportamento já estava de pé.
- Juiz: ataques 012 e 013 no trabalho julgar; obrigatoriedade
  exigindo 002 a 013.

## Provas

- Testes novos quebrando no código anterior: 3 falhas e 2 erros
  (1 pulado como root local), antes do conserto.
- Ataque 012: L1, L1b, L2, L3 e L7 não confirmados depois da
  correção. Deriva declarada: G4 do ataque 009 espera OSError cru
  de disputas._salvar; agora sai ErroDisputa (regra 21).
  Recalibragem é do Claude; nenhum arquivo de ataque foi editado.
- Disputas 37, 38 e 39 fechadas com as reproduções citadas.

A palavra final é do juiz do GitHub e do ataque do Claude.

## Complemento da reapreciação 014

- Teste de processos reais com fichas distintas (regra 22):
  todo ok devolvido está gravado no disco, o arquivo definitivo
  continua JSON válido e nenhum temporário sobra. No código
  anterior a prova quebra (ok=36 e disco=28, ok=36 e disco=22,
  JSON inválido numa terceira repetição).
- Ataque 014 no juiz depois da 013; obrigatoriedade exigindo
  002 a 014. Disputa 44 (sala limpa) estacionada, sem construção.

## Complementos das reapreciações 015 e 016

- Nenhuma construção nova: a correção E23 a E25 segue sendo a
  única construção do pacote. A proposta do juiz sem repetição
  (disputa 46) não foi construída, e a ordem sobre as dez
  melhorias não entrou neste pacote.
- Os ataques 015 e 016 repetem as reproduções L1, L2 e L3 e o
  caso de 50 processos sobre os mesmos escapes; as provas de
  construção citadas nas disputas 37 a 39 cobrem esses itens.

## Juiz local antes do envio

- Suíte completa: 112 testes aprovados, 1 pulado (execução
  local como root), na cópia com histórico completo.
- Ataques 002 a 008 e 010 com saída zero. Ataque 009 com saída
  um só pelo item G4, deriva declarada (ErroDisputa no lugar do
  OSError cru esperado, regra 21). Ataque 011 com saída um por
  deriva K3 e K3b declarada (ErroBiblioteca no lugar do OSError
  cru; propriedade conferida à mão: memória e disco sem
  empréstimo, nenhum temporário sobrando, retentativa aceita).
- Os ataques 012 a 016 não rodaram no juiz local desta vez: o
  ambiente local passou a recusar a gravação de arquivos
  temporários pelo Python (tempfile sem diretório utilizável,
  erro de operação não permitida), e o ataque 012 parou na
  criação da pasta temporária, sem veredito sobre a construção.
  As reproduções do ataque 012 citadas nas disputas 37 a 39
  vieram da fase de construção. A palavra final é o juiz do
  GitHub, que roda a suíte e os ataques 002 a 014; os ataques
  015 e 016 ficam para a conferência do Claude na próxima
  rodada.

## Reparo depois da primeira passagem do juiz

- A primeira passagem do juiz do GitHub (execução 50509632977)
  falhou com duas falhas e um erro. O erro era arquivo de teste
  omitido no primeiro empurrão: testes/test_forma_consenso_008.py
  ainda esperava OSError cru onde a correção levanta ErroDisputa.
  O reparo empurra esse teste. A falha de citação do fluxo foi
  reparada marcando o item do fluxo como cobertura no resultado.
- Resta a falha do teste de obrigatoriedade do fluxo: as linhas
  dos ataques 012, 013 e 014 em .github/workflows/claude-ataca.yml
  foram recusadas com 403 pela integração e aguardam empurrão
  pela página do GitHub. Sem esse empurrão o juiz fica vermelho
  por esse item, sem mascaramento.
