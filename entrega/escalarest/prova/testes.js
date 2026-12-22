teste("formatarHorario aceita HH:MM válido", () => {
  igual(formatarHorario("09:30"), "09:30");
  igual(formatarHorario("23:59"), "23:59");
  igual(formatarHorario("00:00"), "00:00");
});

teste("formatarHorario rejeita formatos inválidos", () => {
  lanca(() => formatarHorario("9:30"));
  lanca(() => formatarHorario("24:00"));
  lanca(() => formatarHorario("12:60"));
  lanca(() => formatarHorario("abc"));
  lanca(() => formatarHorario(""));
});

teste("somarDuracao soma duas durações corretamente", () => {
  igual(somarDuracao("02:15", "01:45"), "04:00");
  igual(somarDuracao("10:30", "05:45"), "16:15");
  igual(somarDuracao("00:00", "00:00"), "00:00");
  igual(somarDuracao("12:30", "12:30"), "25:00");
});

teste("somarDuracao lança erro para formato inválido", () => {
  lanca(() => somarDuracao("2:15", "01:45"));
  lanca(() => somarDuracao("02:15", "1:45"));
  lanca(() => somarDuracao("ab:cd", "01:45"));
});

teste("duracaoTurno calcula minutos sem atravessar meia-noite", () => {
  igual(duracaoTurno({dia:"Seg", inicio:"09:00", fim:"12:00", func:"Ana"}), 180);
  igual(duracaoTurno({dia:"Ter", inicio:"13:00", fim:"17:00", func:"Bruno"}), 240);
});

teste("duracaoTurno calcula minutos atravessando meia-noite", () => {
  igual(duracaoTurno({dia:"Sex", inicio:"18:00", fim:"01:00", func:"Ana"}), 420);
  igual(duracaoTurno({dia:"Dom", inicio:"22:00", fim:"06:00", func:"Carlos"}), 480);
});

teste("duracaoTurno lança erro para horários inválidos", () => {
  lanca(() => duracaoTurno({dia:"Seg", inicio:"9:00", fim:"12:00", func:"Ana"}));
  lanca(() => duracaoTurno({dia:"Seg", inicio:"09:00", fim:"12:60", func:"Ana"}));
});

teste("validarSobreposicao detecta sobreposição simples", () => {
  const turnos = [{dia:"Seg", inicio:"09:00", fim:"12:00", func:"Ana"}];
  verdade(validarSobreposicao(turnos, {dia:"Seg", inicio:"12:00", fim:"15:00", func:"Ana"}) === true);
  verdade(validarSobreposicao(turnos, {dia:"Seg", inicio:"11:00", fim:"14:00", func:"Ana"}) === false);
});

teste("validarSobreposicao considera meia-noite e dias diferentes", () => {
  const turnos = [{dia:"Sex", inicio:"18:00", fim:"01:00", func:"Ana"}];
  verdade(validarSobreposicao(turnos, {dia:"Dom", inicio:"00:30", fim:"02:00", func:"Ana"}) === false);
  verdade(validarSobreposicao(turnos, {dia:"Dom", inicio:"02:00", fim:"04:00", func:"Ana"}) === true);
});

teste("validarSobreposicao ignora índice editado", () => {
  const turnos = [{dia:"Seg", inicio:"09:00", fim:"12:00", func:"Ana"}];
  verdade(validarSobreposicao(turnos, {dia:"Seg", inicio:"09:00", fim:"12:00", func:"Ana"}, 0) === true);
});

teste("validarSobreposicao lança erro para parâmetros mal-formados", () => {
  lanca(() => validarSobreposicao("não é array", {dia:"Seg", inicio:"09:00", fim:"12:00", func:"Ana"}));
  lanca(() => validarSobreposicao([], {dia:"Seg", inicio:"9:00", fim:"12:00", func:"Ana"}));
});

teste("calcularHorasTotais soma horas de múltiplos turnos", () => {
  const turnos = [
    {dia:"Seg", inicio:"09:00", fim:"12:00", func:"Ana"},
    {dia:"Ter", inicio:"13:00", fim:"17:00", func:"Ana"},
    {dia:"Qua", inicio:"18:00", fim:"01:00", func:"Bruno"}
  ];
  const res = calcularHorasTotais(turnos);
  igual(res["Ana"], "07:00");
  igual(res["Bruno"], "07:00");
});

teste("calcularHorasTotais retorna objeto vazio para lista vazia", () => {
  igual(calcularHorasTotais([]), {});
});

teste("calcularHorasTotais lida com vários funcionários", () => {
  const turnos = [
    {dia:"Seg", inicio:"09:00", fim:"12:00", func:"Ana"},
    {dia:"Seg", inicio:"10:00", fim:"14:00", func:"Bruno"}
  ];
  const res = calcularHorasTotais(turnos);
  igual(res["Ana"], "03:00");
  igual(res["Bruno"], "04:00");
});
