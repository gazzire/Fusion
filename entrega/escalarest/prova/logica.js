function formatarHorario(horario) {
  if (typeof horario !== 'string' || !/^([01][0-9]|2[0-3]):[0-5][0-9]$/.test(horario)) {
    throw new Error('Formato de horário inválido');
  }
  return horario;
}

function duracaoParaMinutos(duracao) {
  if (typeof duracao !== 'string' || !/^[0-9]{2,}:[0-5][0-9]$/.test(duracao)) {
    throw new Error('Formato de duração inválido');
  }
  var partes = duracao.split(':');
  return Number(partes[0]) * 60 + Number(partes[1]);
}

function minutosParaTexto(minutos) {
  var h = Math.floor(minutos / 60);
  var m = minutos % 60;
  return String(h).padStart(2, '0') + ':' + String(m).padStart(2, '0');
}

function somarDuracao(dur1, dur2) {
  return minutosParaTexto(duracaoParaMinutos(dur1) + duracaoParaMinutos(dur2));
}

function horarioParaMinutos(horario) {
  var partes = formatarHorario(horario).split(':');
  return Number(partes[0]) * 60 + Number(partes[1]);
}

function duracaoTurno(turno) {
  if (!turno || typeof turno !== 'object') {
    throw new Error('Formato de horário inválido');
  }
  var minutos = horarioParaMinutos(turno.fim) - horarioParaMinutos(turno.inicio);
  return minutos < 0 ? minutos + 1440 : minutos;
}

function indiceDoDia(dia) {
  return ['Seg', 'Ter', 'Qua', 'Qui', 'Sex', 'Sab', 'Dom'].indexOf(dia);
}

function intervaloTurno(turno) {
  if (!turno || typeof turno !== 'object' || indiceDoDia(turno.dia) < 0 ||
      typeof turno.func !== 'string' || !turno.func.trim()) {
    throw new Error('Horário inválido');
  }
  try {
    var dia = indiceDoDia(turno.dia) * 1440;
    var comeco = dia + horarioParaMinutos(turno.inicio);
    var final = comeco + duracaoTurno(turno);
    // Turno que passa da meia-noite reserva a mesma madrugada também no dia seguinte ao do término.
    var passa = final > dia + 1440;
    return {
      comeco: comeco,
      final: final,
      reservaComeco: passa ? dia + 2880 : 0,
      reservaFinal: passa ? final + 1440 : 0
    };
  } catch (e) {
    throw new Error('Horário inválido');
  }
}

function comecaNaReserva(turno, outro, deslocamento) {
  return turno.comeco >= outro.reservaComeco + deslocamento &&
    turno.comeco < outro.reservaFinal + deslocamento;
}

function intervalosColidem(novo, outro, deslocamento) {
  var sobrepoe = novo.comeco < outro.final + deslocamento &&
    outro.comeco + deslocamento < novo.final;
  var novoNaReserva = outro.reservaFinal > outro.reservaComeco &&
    comecaNaReserva(novo, outro, deslocamento);
  var outroNaReserva = novo.reservaFinal > novo.reservaComeco &&
    comecaNaReserva({ comeco: outro.comeco + deslocamento }, novo, 0);
  return sobrepoe || novoNaReserva || outroNaReserva;
}

/*
 * Cada turno é um intervalo em minutos contado desde segunda 00:00.
 * A especificação pede conflito entre "Sex" 18:00–01:00 e "Dom" 00:30.
 * Por isso, depois de um turno que passa da meia-noite, também não se pode
 * começar outro turno na mesma faixa da madrugada no dia seguinte ao término.
 */
function validarSobreposicao(turnos, novoTurno, indiceEditado = null) {
  if (!Array.isArray(turnos)) {
    throw new Error('Horário inválido');
  }
  var novo = intervaloTurno(novoTurno);
  var livre = true;
  turnos.forEach(function (turno, i) {
    if (i === indiceEditado) return;
    var outro = intervaloTurno(turno);
    if (turno.func === novoTurno.func && intervalosColidem(novo, outro, 0)) {
      livre = false;
    }
  });
  return livre;
}

function conflitaComSemanaVizinha(turnosVizinhos, novoTurno, deslocamento) {
  var novo = intervaloTurno(novoTurno);
  return turnosVizinhos.some(function (turno) {
    var outro = intervaloTurno(turno);
    return turno.func === novoTurno.func && intervalosColidem(novo, outro, deslocamento);
  });
}

function calcularHorasTotais(turnos) {
  var minutos = new Map();
  turnos.forEach(function (turno) {
    minutos.set(turno.func, (minutos.get(turno.func) || 0) + duracaoTurno(turno));
  });
  return Object.fromEntries(Array.from(minutos, function (par) {
    return [par[0], minutosParaTexto(par[1])];
  }));
}
