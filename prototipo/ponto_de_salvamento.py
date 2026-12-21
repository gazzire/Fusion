"""Ponto de salvamento da Governanta (parte dela, nao e peca nova).

Um arquivo por pacote em prototipo/rodadas/ponto-<tarefa>.json. Guarda a ultima
resposta ja paga do modelo, a posicao na cadeia e o tempo de cada etapa de cada
tentativa. Gravado em disco a cada passo, de forma atomica: o teto do fluxo perde
no maximo a etapa em andamento. Medicao ausente vira alerta com o nome da etapa."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

PASTA = "prototipo/rodadas"
PREFIXO = "ponto-"


def caminho_do_ponto(tarefa):
    return "%s/%s%s.json" % (PASTA, PREFIXO, tarefa)


def _agora():
    return datetime.now(timezone.utc)


class Ponto:
    def __init__(self, raiz, tarefa, agora=_agora):
        self.caminho = Path(raiz) / caminho_do_ponto(tarefa)
        self.agora = agora
        dados = None
        if self.caminho.is_file():
            try:
                dados = json.loads(self.caminho.read_text(encoding="utf-8"))
            except ValueError:
                dados = None
        if not isinstance(dados, dict) or dados.get("tarefa") != tarefa:
            dados = {"tarefa": tarefa}
        for chave, padrao in (("tentativas", []), ("alertas", []), ("esgotados", []),
                              ("pendente", None), ("modelo", None), ("parada", None),
                              ("concluido", False)):
            dados.setdefault(chave, padrao)
        self.dados = dados

    def gravar(self):
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        temporario = self.caminho.with_name(self.caminho.name + ".tmp")
        temporario.write_text(json.dumps(self.dados, ensure_ascii=False, indent=1),
                              encoding="utf-8")
        os.replace(temporario, self.caminho)

    def abrir_tentativa(self, execucao=""):
        """Etapa que ficou aberta numa tentativa anterior nao tem fim medido."""
        for tentativa in self.dados["tentativas"]:
            for etapa in tentativa["etapas"]:
                if etapa["fim"] is None and not etapa.get("alertada"):
                    etapa["alertada"] = True
                    self._alertar(etapa["etapa"], tentativa["numero"])
                    tipo, _, resto = etapa["etapa"].partition(":")
                    if tipo in ("modelo", "reparo"):
                        # modelo que nao respondeu antes do teto nao e o primeiro a voltar
                        self.dados["esgotados"].append(resto.rsplit(":", 1)[0])
        self.dados["tentativas"].append({"numero": len(self.dados["tentativas"]) + 1,
                                         "execucao": execucao,
                                         "inicio": self.agora().isoformat(), "etapas": []})
        self.gravar()

    def _alertar(self, etapa, numero):
        texto = "medicao_ausente: etapa %s da tentativa %d interrompida sem fim" % (etapa, numero)
        self.dados["alertas"].append(texto)
        print("[ALERTA] " + texto)

    def medir(self, nome, funcao):
        """Grava o inicio antes, o fim e a duracao depois, falhe a etapa ou nao."""
        inicio = self.agora()
        etapa = {"etapa": nome, "inicio": inicio.isoformat(), "fim": None, "duracao_s": None}
        self.dados["tentativas"][-1]["etapas"].append(etapa)
        self.gravar()

        def fechar():
            fim = self.agora()
            etapa["fim"] = fim.isoformat()
            etapa["duracao_s"] = round((fim - inicio).total_seconds(), 3)
            self.gravar()
        try:
            saida = funcao()
        except Exception:
            fechar()
            raise
        fechar()
        return saida

    def concluir(self):
        self.dados.update(concluido=True, pendente=None)
        self.gravar()
