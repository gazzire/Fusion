function ehAudio(arquivo) {
  return !!arquivo && typeof arquivo.name === 'string' && /\.(mp3|wav|ogg|aac|m4a|flac)$/i.test(arquivo.name);
}

function filtrarAudio(arquivos) {
  var aceitos = Array.from(arquivos || []).filter(ehAudio);
  if (aceitos.length === 0) {
    throw new Error('Nenhum arquivo de áudio válido');
  }
  return aceitos;
}

function doisDigitos(numero) {
  return String(numero).padStart(2, '0');
}

function formatarTempo(segundos) {
  return doisDigitos(Math.floor(segundos / 60)) + ':' + doisDigitos(segundos % 60);
}

function alternarEstadoPlay(estadoAtual) {
  if (estadoAtual === 'tocando') return 'pausado';
  if (estadoAtual === 'pausado') return 'tocando';
  throw new Error('Estado inválido');
}

function proximaMusica(lista, indiceAtual) {
  if (!lista || lista.length === 0) throw new Error('Lista vazia');
  return indiceAtual < lista.length - 1 ? indiceAtual + 1 : null;
}

function indiceAnterior(lista, indiceAtual) {
  if (!lista || lista.length === 0) throw new Error('Lista vazia');
  return indiceAtual > 0 ? indiceAtual - 1 : null;
}

function gerarChaveAudio(nome, data) {
  return nome + '|' + String(data).replace(/\D/g, '');
}
