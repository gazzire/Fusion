teste("validarTelefone com 11 digitos", () => {
  verdade(validarTelefone("11987654321"));
});

teste("validarTelefone com formatacao", () => {
  verdade(validarTelefone("(11) 98765-4321"));
});

teste("validarTelefone com menos digitos", () => {
  lanca(() => validarTelefone("12345"));
});

teste("validarTelefone com letras", () => {
  lanca(() => validarTelefone("1198765432a"));
});

teste("selecionarServico valido", () => {
  igual(selecionarServico(["Troca de óleo", "Alinhamento"], 0), "Troca de óleo");
});

teste("selecionarServico fora do intervalo", () => {
  lanca(() => selecionarServico(["Troca de óleo"], 2));
});

teste("selecionarServico indice negativo", () => {
  lanca(() => selecionarServico(["Troca de óleo"], -1));
});

teste("formatarMensagemWhatsApp padrao", () => {
  igual(formatarMensagemWhatsApp("Troca de óleo"), "Olá, gostaria de solicitar um orçamento para o serviço: Troca de óleo");
});

teste("montarUrlWhatsApp valido", () => {
  igual(montarUrlWhatsApp("Olá", "11987654321"), "https://wa.me/5511987654321?text=Ol%C3%A1");
});

teste("montarUrlWhatsApp com telefone invalido", () => {
  lanca(() => montarUrlWhatsApp("Teste", "123"));
});
