function formatarMensagemOrcamento(servico) {
  return "Olá, gostaria de solicitar orçamento para: " + servico;
}

function validarTelefone(telefone) {
  if (typeof telefone !== "string" || !/^\+[0-9]{10,15}$/.test(telefone)) {
    throw new Error("Telefone inválido: deve iniciar com + e conter 10\u201115 dígitos");
  }
  return true;
}

function formatarLinkWhatsApp(servico, telefone) {
  validarTelefone(telefone);
  var numero = telefone.slice(1);
  var texto = encodeURIComponent(formatarMensagemOrcamento(servico));
  return "https://wa.me/" + numero + "?text=" + texto;
}

function padraoDePeriodo() {
  var dia = "(?:Segunda|Terça|Quarta|Quinta|Sexta|Sábado|Domingo|Seg|Ter|Qua|Qui|Sex|Sáb|Sab|Dom)";
  var traco = "\\s*[-\\u2010\\u2011\\u2013]\\s*";
  var hora = "(?:[01][0-9]|2[0-3]):[0-5][0-9]";
  return new RegExp("^" + dia + "(?:" + traco + dia + ")?\\s+" + hora + traco + hora + "$", "i");
}

function validarHorario(horario) {
  var erro = "Formato de horário inválido";
  if (typeof horario !== "string") {
    throw new Error(erro);
  }
  var padrao = padraoDePeriodo();
  var trechos = horario.normalize("NFC").split(",");
  for (var i = 0; i < trechos.length; i++) {
    if (!padrao.test(trechos[i].trim())) {
      throw new Error(erro);
    }
  }
  return true;
}
