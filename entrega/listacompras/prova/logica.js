function validarNome(nome) {
  if (typeof nome !== 'string' || nome.trim() === '') {
    throw new Error('Nome do item não pode ser vazio');
  }
  return true;
}

function converterQuantidade(q) {
  var numero = NaN;
  if (typeof q === 'number') {
    numero = q;
  } else if (typeof q === 'string') {
    var texto = q.trim();
    // Vírgula decimal; ponto só com até 2 casas, para "1.000" não virar 1.
    if (/^(\d+(,\d+)?|,\d+|\d*\.\d{1,2})$/.test(texto)) {
      numero = Number(texto.replace(',', '.'));
    }
  }
  if (!isFinite(numero) || numero <= 0) {
    throw new Error('Quantidade deve ser número positivo');
  }
  return numero;
}

function validarQuantidade(q) {
  converterQuantidade(q);
  return true;
}

function quantidadeVazia(q) {
  return q === null || q === undefined || (typeof q === 'string' && q.trim() === '');
}

function unidadeValida(unidade) {
  return ['un', 'kg', 'g', 'L'].indexOf(unidade) !== -1;
}

function adicionarItem(lista, nome, quantidade, unidade) {
  validarNome(nome);
  var qtd = quantidadeVazia(quantidade) ? 1 : converterQuantidade(quantidade);
  var un = unidade === '' || unidade === null || unidade === undefined ? null : unidade;
  if (un !== null && !unidadeValida(un)) {
    throw new Error('Unidade deve ser un, kg, g ou L');
  }
  return lista.concat([{ nome: nome.trim(), quantidade: qtd, unidade: un, marcado: false }]);
}

function marcarItem(lista, indice) {
  if (!Number.isInteger(indice) || indice < 0 || indice >= lista.length) {
    throw new Error('Índice fora do intervalo');
  }
  return lista.map(function (item, i) {
    if (i !== indice) {
      return item;
    }
    return { nome: item.nome, quantidade: item.quantidade, unidade: item.unidade, marcado: !item.marcado };
  });
}

function limparComprados(lista) {
  return lista.filter(function (item) {
    return item.marcado === false;
  });
}

function totalItens(lista) {
  return lista.length;
}

function totalPendentes(lista) {
  return limparComprados(lista).length;
}

function formatarItem(item) {
  var unidade = item.unidade === null ? '' : ' ' + item.unidade;
  return (item.marcado ? '[x] ' : '[ ] ') + item.nome + ' (' + item.quantidade + unidade + ')';
}

function listaValida(lista) {
  return Array.isArray(lista) && lista.every(function (item) {
    return item !== null && typeof item === 'object' &&
      typeof item.nome === 'string' && item.nome.trim() !== '' &&
      typeof item.quantidade === 'number' && isFinite(item.quantidade) && item.quantidade > 0 &&
      (item.unidade === null || unidadeValida(item.unidade)) &&
      typeof item.marcado === 'boolean';
  });
}
