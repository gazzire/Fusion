function parseHora(horaStr) {
  var partes = typeof horaStr === 'string' ? /^([01]\d|2[0-3]):([0-5]\d)$/.exec(horaStr) : null;
  if (!partes) {
    throw new Error('Formato de hora inválido: ' + horaStr);
  }
  return Number(partes[1]) * 60 + Number(partes[2]);
}

function calcularMinutosTurno(inicio, fim) {
  var a = parseHora(inicio);
  var b = parseHora(fim);
  if (a === b) {
    throw new Error('Hora fim deve ser diferente de hora início');
  }
  return b > a ? b - a : b + 1440 - a;
}

function indiceDia(dia) {
  var chave = String(dia).trim().toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace('-feira', '');
  var curtos = ['seg', 'ter', 'qua', 'qui', 'sex', 'sab', 'dom'];
  var longos = ['segunda', 'terca', 'quarta', 'quinta', 'sexta', 'sabado', 'domingo'];
  var i = curtos.indexOf(chave);
  return i >= 0 ? i : longos.indexOf(chave);
}

function validarSobreposicao(turnos, novoTurno, idIgnorado) {
  var nome = normalizarNome(novoTurno.funcionario);
  var diaNovo = indiceDia(novoTurno.dia);
  var inicioNovo = parseHora(novoTurno.inicio);
  var fimNovo = inicioNovo + calcularMinutosTurno(novoTurno.inicio, novoTurno.fim);
  var ignorar = idIgnorado !== undefined && idIgnorado !== null;
  turnos.forEach(function (t) {
    if (ignorar && String(t.id) === String(idIgnorado)) return;
    if (normalizarNome(t.funcionario) !== nome) return;
    var diaT = indiceDia(t.dia);
    var distancia;
    if (diaT >= 0 && diaNovo >= 0) {
      distancia = diaT - diaNovo;
    } else if (t.dia === novoTurno.dia) {
      distancia = 0;
    } else {
      return;
    }
    var inicio = distancia * 1440 + parseHora(t.inicio);
    var fim = inicio + calcularMinutosTurno(t.inicio, t.fim);
    if (inicioNovo < fim && inicio < fimNovo) {
      throw new Error('Sobreposição de turno para ' + nome + ' em ' + novoTurno.dia);
    }
  });
  return true;
}

function formatarHorasMinutos(minutos) {
  var resto = minutos % 60;
  return Math.floor(minutos / 60) + 'h' + (resto < 10 ? '0' : '') + resto;
}

function calcularHorasPorFuncionario(turnos) {
  var totais = {};
  turnos.forEach(function (t) {
    var nome = normalizarNome(t.funcionario);
    var anterior = Object.prototype.hasOwnProperty.call(totais, nome) ? totais[nome] : 0;
    Object.defineProperty(totais, nome, {
      value: anterior + calcularMinutosTurno(t.inicio, t.fim),
      enumerable: true,
      writable: true,
      configurable: true
    });
  });
  return totais;
}

function normalizarNome(nome) {
  return String(nome === undefined || nome === null ? '' : nome)
    .normalize('NFC')
    .trim()
    .replace(/\s+/g, ' ')
    .toLocaleLowerCase('pt-BR')
    .replace(/(^|[ -])([^ -])/g, function (tudo, antes, letra) {
      return antes + letra.toLocaleUpperCase('pt-BR');
    });
}

function salvarDados(dados) {
  if (!dados || typeof dados !== 'object' || Array.isArray(dados)) {
    throw new Error('Dados a salvar devem ser objeto');
  }
  localStorage.setItem('escalaRest', JSON.stringify(dados));
}

function carregarDados() {
  var texto = localStorage.getItem('escalaRest');
  if (texto === null) {
    return { turnos: [] };
  }
  var dados = JSON.parse(texto);
  if (!dados || typeof dados !== 'object' || Array.isArray(dados)) {
    throw new Error('Dados guardados inválidos');
  }
  return dados;
}
