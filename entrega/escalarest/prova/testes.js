teste("parseHora válido", () => {
  igual(parseHora("08:30"), 510);
  igual(parseHora("23:59"), 1439);
});

teste("parseHora inválido", () => {
  lanca(() => parseHora("8h"));
  lanca(() => parseHora("25:00"));
});

teste("calcularMinutosTurno normal e meia-noite", () => {
  igual(calcularMinutosTurno("09:00", "12:00"), 180);
  igual(calcularMinutosTurno("18:00", "02:00"), 480);
});

teste("calcularMinutosTurno igual lança erro", () => {
  lanca(() => calcularMinutosTurno("12:00", "12:00"));
});

teste("normalizarNome padroniza", () => {
  igual(normalizarNome("  ana  "), "Ana");
  igual(normalizarNome("JOÃO SILVA"), "João Silva");
});

teste("formatarHorasMinutos converte corretamente", () => {
  igual(formatarHorasMinutos(450), "7h30");
  igual(formatarHorasMinutos(90), "1h30");
  igual(formatarHorasMinutos(0), "0h00");
});

teste("validarSobreposicao detecta conflito", () => {
  const turnos = [{ id: 1, funcionario: "Ana", dia: "Segunda", inicio: "09:00", fim: "12:00" }];
  lanca(() => validarSobreposicao(turnos, { funcionario: "ana", dia: "Segunda", inicio: "11:00", fim: "14:00" }));
  verdade(validarSobreposicao(turnos, { funcionario: "Ana", dia: "Segunda", inicio: "12:00", fim: "15:00" }));
});

teste("salvarDados valida tipo", () => {
  igual(salvarDados({ turnos: [] }), undefined);
  lanca(() => salvarDados("texto"));
});

teste("carregarDados retorna objeto", () => {
  verdade(typeof carregarDados() === "object");
});

teste("calcularHorasPorFuncionario soma minutos", () => {
  const turnos = [
    { funcionario: "Ana", inicio: "09:00", fim: "12:00" },
    { funcionario: "Ana", inicio: "13:00", fim: "17:00" }
  ];
  igual(calcularHorasPorFuncionario(turnos, {}), { "Ana": 420 });
  igual(calcularHorasPorFuncionario([], {}), {});
});
