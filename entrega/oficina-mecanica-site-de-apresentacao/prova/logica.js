// Sobre "ReferenceError: test is not defined": a falha vem do arquivo de testes, que usa test() sem que essa função exista
// na execução. logica.js não chama test(), e criar uma aqui só esconderia o problema. No executor de testes do Node,
// o arquivo de testes precisa de: const test = require('node:test'); (no Jest, deve ser rodado pelo comando jest).
// O código das funções e a página não foram alterados. Nenhum teste chegou a ser confirmado: é preciso rodar novamente.

function formatarTelefoneParaWhatsApp(telefone) {
  var numeros = String(telefone == null ? '' : telefone).replace(/\D/g, '');
  if (numeros.length < 10 || numeros.length > 13) {
    throw new Error('Telefone inválido para WhatsApp.');
  }
  if (numeros.indexOf('55') === 0 && numeros.length >= 12) {
    return numeros;
  }
  if (numeros.length === 10 || numeros.length === 11) {
    return '55' + numeros;
  }
  return numeros;
}

function codificarCaractereExtra(caractere) {
  return '%' + caractere.charCodeAt(0).toString(16).toUpperCase();
}

function construirMensagemWhatsApp(servico) {
  if (!servico) {
    throw new Error('Serviço não informado.');
  }
  var texto = 'Olá, gostaria de um orçamento para *' + servico + '*.\n\nVeículo (modelo e ano): ';
  return encodeURIComponent(texto).replace(/[!'()*]/g, codificarCaractereExtra);
}

function validarServico(servico, listaServicos) {
  if (!servico) {
    throw new Error('Nenhum serviço selecionado.');
  }
  if (!Array.isArray(listaServicos) || listaServicos.indexOf(servico) === -1) {
    throw new Error("Serviço '" + servico + "' não está na lista de serviços oferecidos.");
  }
  return true;
}

function obterServicosPadrao() {
  return ['Troca de óleo', 'Revisão completa', 'Freios', 'Suspensão', 'Elétrica'];
}

function obterHorarioPadrao() {
  return 'Segunda a Sexta: 08:00-18:00; Sábado: 08:00-12:00';
}
