#!/usr/bin/env python3
"""Registro de disputas do FUSION.

Melhoria vinda do agent-debate e do agent-arena: toda divergencia
entre as inteligencias ganha uma linha num registro unico, com
estado aberto, fechado ou estacionado, evidencia obrigatoria
citando arquivo e linha, e dissenso preservado com nome e motivo.

Regras:
- Disputa abre somente com evidencia no formato arquivo:linha.
- Disputa fecha somente com reproducao executavel citada.
- Ideia fora do escopo da semente estaciona, nao entra na
  construcao.
- Dissenso de quem perdeu fica gravado, nunca apagado.
"""
import json
import os
import re

EVIDENCIA = re.compile(r"^[\w./-]+:\d+$")
ESTADOS = ("aberta", "fechada", "estacionada")


class ErroDisputa(Exception):
    pass


def _validar_evidencia(evidencia):
    if not evidencia or not EVIDENCIA.match(evidencia.strip()):
        raise ErroDisputa(
            "evidencia obrigatoria no formato arquivo:linha; "
            f"recebido: {evidencia!r}"
        )


class RegistroDisputas:
    def __init__(self, caminho):
        self.caminho = caminho
        if os.path.exists(caminho):
            with open(caminho, encoding="utf-8") as f:
                self.dados = json.load(f)
        else:
            self.dados = {"disputas": []}

    def _salvar(self):
        with open(self.caminho, "w", encoding="utf-8") as f:
            json.dump(self.dados, f, ensure_ascii=False, indent=2)

    def _achar(self, numero):
        for disputa in self.dados["disputas"]:
            if disputa["numero"] == numero:
                return disputa
        raise ErroDisputa(f"disputa {numero} nao existe")

    def abrir(self, titulo, autor, evidencia, descricao):
        _validar_evidencia(evidencia)
        numero = len(self.dados["disputas"]) + 1
        disputa = {
            "numero": numero,
            "titulo": titulo,
            "autor": autor,
            "evidencia": evidencia.strip(),
            "descricao": descricao,
            "estado": "aberta",
            "reproducao": None,
            "dissenso": None,
        }
        self.dados["disputas"].append(disputa)
        self._salvar()
        return numero

    def fechar(self, numero, reproducao, dissenso=None):
        if not reproducao or not reproducao.strip():
            raise ErroDisputa(
                "fechar disputa exige reproducao executavel citada"
            )
        disputa = self._achar(numero)
        if disputa["estado"] != "aberta":
            raise ErroDisputa(
                f"disputa {numero} nao esta aberta: {disputa['estado']}"
            )
        disputa["estado"] = "fechada"
        disputa["reproducao"] = reproducao.strip()
        if dissenso:
            disputa["dissenso"] = dissenso
        self._salvar()

    def estacionar(self, numero, motivo):
        disputa = self._achar(numero)
        disputa["estado"] = "estacionada"
        disputa["motivo_estacionamento"] = motivo
        self._salvar()

    def abertas(self):
        return [d for d in self.dados["disputas"] if d["estado"] == "aberta"]

    def resumo(self):
        contagem = {estado: 0 for estado in ESTADOS}
        for disputa in self.dados["disputas"]:
            contagem[disputa["estado"]] += 1
        return contagem
