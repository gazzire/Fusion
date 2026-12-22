teste("formatarMensagemOrcamento retorna mensagem correta", () => {
  igual(formatarMensagemOrcamento('Troca de óleo'), "Olá, gostaria de solicitar orçamento para: Troca de óleo");
});

teste("validarTelefone aceita telefone válido com + e 10 a 15 dígitos", () => {
  verdade(validarTelefone('+5531999990000'));
});

teste("validarTelefone rejeita telefone sem mais ou dígitos insuficientes", () => {
  lanca(() => validarTelefone('31999990000'));
});

teste("formatarLinkWhatsApp gera URL correta e codificada", () => {
  igual(
    formatarLinkWhatsApp('Alinhamento e balanceamento', '+5531999990000'),
    "https://wa.me/5531999990000?text=Ol%C3%A1%2C%20gostaria%20de%20solicitar%20or%C3%A7amento%20para%3A%20Alinhamento%20e%20balanceamento"
  );
});

teste("validarHorario aceita formato válido", () => {
  verdade(validarHorario('Seg-Sex 08:00-18:00, Sáb 08:00-12:00'));
});

teste("validarHorario rejeita formato inválido", () => {
  lanca(() => validarHorario('Segunda 8h às 18h'));
});
