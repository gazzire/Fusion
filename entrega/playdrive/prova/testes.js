teste("filtrarAudio aceita todas as extensoes validas e ignora maiusculas", () => {
  const lista = [
    { name: 'musica.mp3' },
    { name: 'som.WAV' },
    { name: 'voz.OgG' },
    { name: 'audio.AAC' },
    { name: 'nota.m4a' },
    { name: 'gravacao.FLAC' },
    { name: 'doc.pdf' }
  ];
  const res = filtrarAudio(lista);
  igual(res.length, 6);
  igual(res[0].name, 'musica.mp3');
  igual(res[5].name, 'gravacao.FLAC');
});

teste("filtrarAudio lanca erro se nenhum arquivo for valido", () => {
  lanca(() => {
    filtrarAudio([{ name: 'foto.jpg' }, { name: 'texto.txt' }]);
  });
});

teste("formatarTempo converte segundos corretamente com zeros a esquerda", () => {
  igual(formatarTempo(75), "01:15");
  igual(formatarTempo(5), "00:05");
  igual(formatarTempo(3661), "61:01");
});

teste("alternarEstadoPlay alterna corretamente e lanca erro para invalidos", () => {
  igual(alternarEstadoPlay('tocando'), 'pausado');
  igual(alternarEstadoPlay('pausado'), 'tocando');
  lanca(() => alternarEstadoPlay('outro'));
});

teste("proximaMusica retorna indice correto ou null e lanca erro se vazia", () => {
  igual(proximaMusica(['a', 'b', 'c'], 1), 2);
  igual(proximaMusica(['a', 'b', 'c'], 2), null);
  lanca(() => proximaMusica([], 0));
});

teste("indiceAnterior retorna indice correto ou null e lanca erro se vazia", () => {
  igual(indiceAnterior(['a', 'b', 'c'], 1), 0);
  igual(indiceAnterior(['a', 'b', 'c'], 0), null);
  lanca(() => indiceAnterior([], 0));
});

teste("gerarChaveAudio cria string unica no formato correto", () => {
  igual(gerarChaveAudio('canto.mp3', '22/12/2026'), 'canto.mp3|22122026');
});
