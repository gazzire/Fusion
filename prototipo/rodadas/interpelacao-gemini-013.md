# Interpelacao do Gemini

Modelo: gemini-flash-latest (faixa gratuita). Papel: interpelador.

### Invariantes Tocadas

1. **Invariante de Rastreabilidade e Transparência da Entrega (Regras 9, 18 e 19 do Desenho):** Nenhuma alteração de código ou de teste pode ser entregue em segredo; todo item construído e alterado no diff deve ser listado em `resultado-muse-*.json` com citação `arquivo:linha` conferível por máquina, acompanhado da saída real do `unittest`.
2. **Invariante de Seção Crítica e Atomicidade sob Substituição de Inode (Regras 19 e 21 do Desenho):** Mecanismos de exclusão mútua baseados em `fcntl.flock` não podem ser burlados por operações de renomeação atômica (`os.replace`) que trocam o descritor de arquivo/inode no disco enquanto processos concorrentes aguardam a trava.
3. **Invariante de Coesão de Sistema de Arquivos em Escritas Seguras (Regra 19 do Desenho):** Criação de arquivos temporários destinados a `os.replace` deve ocorrer obrigatoriamente no mesmo diretório do arquivo final (`dir=os.path.dirname(caminho)`), impedindo falha fatal por link cruzado de dispositivos (`EXDEV`).
4. **Invariante de Não Regressão e Portão Verde da Executora (Regras 10 e 15 do Desenho):** Quem executa e entrega a correção não pode subir código com suíte de testes quebrada ou transferir para o atacante a obrigação de consertar teste em falha sob o pretexto de "deriva declarada".

---

### Objeções Concretas

#### 1. Omissão estrutural de código e testes no manifesto de entrega da Muse
- **Evidência:** `prototipo/rodadas/semente-fusion-bootstrap-001.md:3` (único item listado no `resultado-muse`) confrontado com `prototipo/disputas.py:1`, `prototipo/biblioteca.py:1` e `prototipo/diario.py:1`.
- **Problema:** O estado registra que a Muse entregou as correções dos escapes E23 a E25 implementando trava `fcntl.flock`, arquivos temporários de nome único e encapsulamento de `OSError`. No entanto, o `resultado-muse` apresentado ignora completamente essas alterações e declara unicamente a linha da semente (`prototipo/rodadas/semente-fusion-bootstrap-001.md:3`). Não há citação das linhas de diff dos módulos corrigidos nem a contagem de testes copiada do `unittest`. Isso viola a Regra 9 ("Resultado da Muse só afirma o que o commit traz") e a Regra 19 ("A conferência de citação cobre todo resultado-muse-*.json"). A prova é nula porque o manifesto esconde as alterações do crivo mecânico.
- **O que a reprodução do Claude deve testar:** Executar o validador mecânico de citações contra o commit entregue pela Muse e provar que o commit falha por conter diff em arquivos de produção não declarados no manifesto `resultado-muse` e por ausência de registro da suíte de testes.

#### 2. Condição de corrida entre `fcntl.flock` e substituição atômica por `os.replace`
- **Evidência:** `prototipo/disputas.py:1` (e correspondentes em `prototipo/biblioteca.py:1` e `prototipo/diario.py:1`).
- **Problema:** A trava `fcntl.flock` no Linux atua sobre o inode/descritor de arquivo aberto, e não sobre o caminho no sistema de arquivos. Se o salvamento abre e trava o próprio arquivo alvo (ex.: `disputas.json`) e, em seguida, grava em arquivo temporário e executa `os.replace(tmp, "disputas.json")`, o caminho passa a apontar para um novo inode. Qualquer processo paralelo que abra `disputas.json` logo após o `replace` receberá o novo inode e adquirirá o lock concorrentemente com o processo anterior, rompendo o isolamento mútuo da seção crítica se não houver um arquivo `.lock` independente e estável.
- **O que a reprodução do Claude deve testar:** Disparar múltiplos processos/threads em rajada concorrente executando `salvar` simultâneo nos módulos protegidos, verificando se há escritas sobrepostas, leitura de estado inconsistente ou bloqueios em inodes órfãos durante o ciclo de `os.replace`.

#### 3. Risco de falha de sistema de arquivos cruzado (`EXDEV`) em temporários de nome único
- **Evidência:** `prototipo/biblioteca.py:1` e `prototipo/disputas.py:1`.
- **Problema:** Ao instanciar arquivos temporários com nome único para viabilizar escrita atômica, a omissão do parâmetro explícito `dir=os.path.dirname(alvo)` faz o Python alocar o arquivo no diretório temporário padrão do sistema (como `/tmp`). Se o repositório estiver em partição, volume montado ou contêiner com pontos de montagem distintos para `/tmp` e o diretório de trabalho, a chamada a `os.replace` falhará com `OSError: [Errno 18] Invalid cross-device link`.
- **O que a reprodução do Claude deve testar:** Simular salvamento em caminho cujo diretório resida em partição/ponto de montagem montado separadamente do `/tmp` do sistema (ou interceptar `tempfile` sem fixação de `dir`), confirmando se a rotina quebra com erro `EXDEV`.

#### 4. Regressão tolerada na suíte de testes sob a justificativa de "deriva declarada"
- **Evidência:** `prototipo/rodadas/disputas.json:1` (citada no estado: teste `G4` do ataque 009 espera `OSError` cru e passa a falhar ao receber `ErroDisputa`).
- **Problema:** O registro de estado transfere para o Claude a recalibragem de um teste quebrado pela alteração da Muse. Pela Regra 10 e Regra 15, a executora é estritamente proibida de entregar pacote com teste quebrando; todo caminho alterado deve subir verde na suíte de testes antes de ser submetido ao ataque do Claude. Ao alterar a interface de saída para `ErroDisputa` (Regra 21) sem adequar a suíte inteira, a Muse entregou uma regressão ativa mascarada como deriva.
- **O que a reprodução do Claude deve testar:** Executar a suíte de testes de `disputas` no commit exato entregue pela Muse e demonstrar que o teste `G4` falha no `unittest`, provando que o pacote da rodada violou o critério de entrega limpa.
