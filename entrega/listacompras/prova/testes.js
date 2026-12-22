teste("adicionarItem adiciona item com quantidade e unidade", () => {
  const lista = adicionarItem([], "Carne", "1,5", "kg");
  igual(lista.length, 1);
  igual(lista[0].nome, "Carne");
  igual(lista[0].quantidade, 1.5);
  igual(lista[0].unidade, "kg");
  igual(lista[0].marcado, false);
});

teste("adicionarItem assume quantidade 1 quando vazia", () => {
  const lista = adicionarItem([], "Pão", "", "un");
  igual(lista[0].quantidade, 1);
});

teste("adicionarItem lança erro se nome vazio", () => {
  lanca(() => adicionarItem([], "", "2", null));
});

teste("adicionarItem lança erro se nome só espaços", () => {
  lanca(() => adicionarItem([], "   ", "2", null));
});

teste("adicionarItem lança erro se quantidade inválida", () => {
  lanca(() => adicionarItem([], "Arroz", "abc", null));
});

teste("marcarItem alterna marcado", () => {
  const lista = [{nome:"Maçã", quantidade:3, unidade:null, marcado:false}];
  const nova = marcarItem(lista, 0);
  verdade(nova[0].marcado);
  igual(lista[0].marcado, false);
});

teste("marcarItem lança erro índice fora", () => {
  lanca(() => marcarItem([], 0));
});

teste("limparComprados remove apenas marcados", () => {
  const lista = [
    {nome:"Maçã", quantidade:3, unidade:null, marcado:true},
    {nome:"Pão", quantidade:1, unidade:"un", marcado:false}
  ];
  const nova = limparComprados(lista);
  igual(nova.length, 1);
  igual(nova[0].nome, "Pão");
});

teste("totalItens conta todos", () => {
  const lista = [
    {nome:"Maçã", quantidade:3, unidade:null, marcado:true},
    {nome:"Pão", quantidade:1, unidade:"un", marcado:false}
  ];
  igual(totalItens(lista), 2);
});

teste("totalPendentes conta não marcados", () => {
  const lista = [
    {nome:"Maçã", quantidade:3, unidade:null, marcado:true},
    {nome:"Pão", quantidade:1, unidade:"un", marcado:false}
  ];
  igual(totalPendentes(lista), 1);
});

teste("formatarItem sem unidade", () => {
  const item = {nome:"Maçã", quantidade:3, unidade:null, marcado:false};
  igual(formatarItem(item), "[ ] Maçã (3)");
});

teste("formatarItem com unidade", () => {
  const item = {nome:"Carne", quantidade:1.5, unidade:"kg", marcado:true};
  igual(formatarItem(item), "[x] Carne (1.5 kg)");
});

teste("validarNome retorna true para nome válido", () => {
  verdade(validarNome("Leite"));
});

teste("validarNome lança erro para vazio", () => {
  lanca(() => validarNome("   "));
});

teste("validarQuantidade aceita string com vírgula", () => {
  verdade(validarQuantidade("1,5"));
});

teste("validarQuantidade lança erro para zero", () => {
  lanca(() => validarQuantidade("0"));
});
