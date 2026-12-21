# Ligação do escopo positivo ao Porteiro

Substitui a lista negativa de caminhos proibidos. Cada pacote declara `arquivos` permitidos e `criterio_aceitacao`; a Governanta só escreve dentro dessa declaração. Módulo: `prototipo/escopo_positivo.py`.

## Onde a conferência entra
1. **Registro da escrita (Porteiro).** A lista de arquivos da gravação é conferida com `conferir_escrita(arquivos, escopo_do_pacote_vigente)`. Se devolver algum arquivo, a escrita é **recusada** com o arquivo nomeado. Escopo inválido, caminho absoluto ou com subida de pasta também recusam (nunca passam por omissão).
2. **Prova de zero cartão.** Qualquer escrita registrada fora do escopo vigente à época **reprova a janela**.

## Regras
- Escopo vazio nunca significa tudo permitido: significa recusa.
- Normalização nunca amplia o escopo: caminho que sobe e volta (`a/../b`) é recusado.
- Padrão que cubra o repositório inteiro (`*`, `**`, raiz, curinga na primeira pasta, final `/**`) é recusado.
- **Escopo novo só vale para escrita futura, nunca cobre escrita passada.** `escopo_retroativo(escopo, momento_declaracao, momento_escrita)` recusa escopo declarado depois da escrita.
- Quando a raiz do repositório é informada, ligação simbólica que aponte para fora é recusada.

## Estado
Código e testes entregues; o item não está declarado concluído (quem escreveu não aprova).
