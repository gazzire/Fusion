// Testes das funções declaradas na especificação
test("formatarTelefoneParaWhatsApp – número comum com DDD", () => {
  const result = formatarTelefoneParaWhatsApp("(11) 99999-9999");
  igual(result, "5511999999999");
});

test("formatarTelefoneParaWhatsApp – número já com código do país", () => {
  const result = formatarTelefoneParaWhatsApp("5511999999999");
  igual(result, "5511999999999");
});

test("formatarTelefoneParaWhatsApp – DDD 55 deve ser mantido", () => {
  const result = formatarTelefoneParaWhatsApp("(55) 99999-9999");
  igual(result, "5555999999999");
});

test("formatarTelefoneParaWhatsApp – telefone vazio lança erro", () => {
  lanca(() => formatarTelefoneParaWhatsApp(""));
});

test("formatarTelefoneParaWhatsApp – telefone com tamanho inválido lança erro", () => {
  lanca(() => formatarTelefoneParaWhatsApp("123"));
});

test("construirMensagemWhatsApp – serviço Freios", () => {
  const msg = construirMensagemWhatsApp("Freios");
  igual(
    msg,
    "Ol%C3%A1%2C%20gostaria%20de%20um%20or%C3%A7amento%20para%20%2AFreios%2A.%0A%0AVe%C3%ADculo%20%28modelo%20e%20ano%29%3A%20"
  );
});

test("construirMensagemWhatsApp – serviço vazio lança erro", () => {
  lanca(() => construirMensagemWhatsApp(""));
});

test("validarServico – serviço válido retorna true", () => {
  const ok = validarServico("Troca de óleo", [
    "Troca de óleo",
    "Revisão completa",
  ]);
  verdade(ok);
});

test("validarServico – serviço inexistente lança erro", () => {
  lanca(() => validarServico("Pintura", ["Troca de óleo", "Revisão completa"]));
});

test("validarServico – serviço vazio lança erro", () => {
  lanca(() => validarServico("", ["Troca de óleo"]));
});

test("obterServicosPadrao – retorna lista padrão correta", () => {
  const lista = obterServicosPadrao();
  igual(
    lista,
    ["Troca de óleo", "Revisão completa", "Freios", "Suspensão", "Elétrica"]
  );
});

test("obterHorarioPadrao – retorna horário padrão correto", () => {
  const horario = obterHorarioPadrao();
  igual(
    horario,
    "Segunda a Sexta: 08:00-18:00; Sábado: 08:00-12:00"
  );
});
