function limparTelefone(telefone) {
  return String(telefone).replace(/[\s()\-]/g, '');
}

function validarTelefone(telefone) {
  if (typeof telefone !== 'string' || !/^[0-9]{10,11}$/.test(limparTelefone(telefone))) {
    throw new Error('Telefone inválido');
  }
  return true;
}

function selecionarServico(servicos, indice) {
  if (!Array.isArray(servicos) || !Number.isInteger(indice) || indice < 0 || indice >= servicos.length) {
    throw new Error('Serviço inválido');
  }
  return servicos[indice];
}

function formatarMensagemWhatsApp(servico) {
  if (typeof servico !== 'string' || servico.trim() === '') {
    throw new Error('Serviço inválido');
  }
  return 'Olá, gostaria de solicitar um orçamento para o serviço: ' + servico;
}

function montarUrlWhatsApp(mensagem, telefone) {
  validarTelefone(telefone);
  return 'https://wa.me/55' + limparTelefone(telefone) + '?text=' + encodeURIComponent(mensagem);
}
