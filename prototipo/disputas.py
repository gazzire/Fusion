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
import tempfile

EVIDENCIA = re.compile(r"^[\w./-]+:\d+$")
ESTADOS = ("aberta", "fechada", "estacionada")


def _normalizar_texto(texto):
    """Texto gravavel em utf-8: substituto isolado vira U+FFFD.

    Funcao pequena duplicada de proposito: este modulo e importado
    por caminho direto pelos ataques e nao pode depender de modulo
    irmao (escape E12, rodada 008)."""
    if not isinstance(texto, str):
        return texto
    try:
        texto.encode("utf-8")
        return texto
    except UnicodeEncodeError:
        return "".join(
            caractere if _gravavel(caractere) else "\ufffd"
            for caractere in texto
        )


def _gravavel(caractere):
    try:
        caractere.encode("utf-8")
        return True
    except UnicodeEncodeError:
        return False


def _normalizar_estrutura(valor):
    if isinstance(valor, str):
        return _normalizar_texto(valor)
    if isinstance(valor, dict):
        return {
            _normalizar_texto(chave) if isinstance(chave, str) else chave:
            _normalizar_estrutura(item)
            for chave, item in valor.items()
        }
    if isinstance(valor, list):
        return [_normalizar_estrutura(item) for item in valor]
    return valor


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
        # Gravacao atomica (escape E12, rodada 008): escreve em
        # arquivo temporario na mesma pasta e troca com os.replace.
        # Falha no meio da gravacao deixa o registro antigo intacto,
        # nunca um JSON truncado. Todo texto e normalizado antes de
        # gravar: substituto isolado vindo de fora vira U+FFFD.
        self.dados = _normalizar_estrutura(self.dados)
        pasta = os.path.dirname(os.path.abspath(self.caminho))
        temporario = tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=pasta,
            prefix=".disputas-", suffix=".tmp", delete=False,
        )
        try:
            with temporario:
                json.dump(self.dados, temporario, ensure_ascii=False, indent=2)
                temporario.flush()
                os.fsync(temporario.fileno())
            os.replace(temporario.name, self.caminho)
        except BaseException:
            try:
                os.unlink(temporario.name)
            except OSError:
                pass
            raise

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
            "titulo": _normalizar_texto(titulo),
            "autor": _normalizar_texto(autor),
            "evidencia": _normalizar_texto(evidencia.strip()),
            "descricao": _normalizar_texto(descricao),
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
        disputa["reproducao"] = _normalizar_texto(reproducao.strip())
        if dissenso:
            disputa["dissenso"] = _normalizar_texto(dissenso)
        self._salvar()

    def estacionar(self, numero, motivo):
        disputa = self._achar(numero)
        disputa["estado"] = "estacionada"
        disputa["motivo_estacionamento"] = _normalizar_texto(motivo)
        self._salvar()

    def abertas(self):
        return [d for d in self.dados["disputas"] if d["estado"] == "aberta"]

    def resumo(self):
        contagem = {estado: 0 for estado in ESTADOS}
        for disputa in self.dados["disputas"]:
            contagem[disputa["estado"]] += 1
        return contagem
