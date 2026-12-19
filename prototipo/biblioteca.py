"""Biblioteca de skills do FUSION: empréstimo e devolução.

A Biblioteca Geral é a estante única. A executora pega a ficha emprestada
para uma rodada, usa o método e devolve com relatório de uso. O histórico
de uso fica gravado na ficha: funcionou ou falhou, onde foi aplicada e a
evidência. Empréstimo sem devolução quando a rodada fecha é atraso e vira
aviso para o dono.

Regras:
- Um empréstimo aberto por ficha por vez. Ficha emprestada não pode ser
  emprestada de novo até a devolução.
- A devolução exige resultado (funcionou ou falhou) e evidência no
  formato arquivo:linha ou comando executado.
- O histórico nunca apaga: cada devolução acrescenta um registro.
- A escolha de ficha segue a ordem de uso provado: mais acertos primeiro,
  depois mais usos, depois o código.
"""
import json
import os
import re
from datetime import datetime, timezone

EVIDENCIA_RE = re.compile(r"^[\w./-]+:\d+$|^comando:\s*.+$")
RESULTADOS = ("funcionou", "falhou")


class ErroBiblioteca(Exception):
    pass


def _agora():
    return datetime.now(timezone.utc).isoformat()


class Biblioteca:
    def __init__(self, caminho):
        self.caminho = caminho
        self.dados = {"fichas": {}, "emprestimos": []}
        if os.path.exists(caminho):
            with open(caminho, encoding="utf-8") as f:
                self.dados = json.load(f)

    def _gravar(self):
        pasta = os.path.dirname(self.caminho)
        if pasta:
            os.makedirs(pasta, exist_ok=True)
        tmp = self.caminho + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.dados, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.caminho)

    def registrar_ficha(self, codigo, categoria, origem, licenca=""):
        ficha = self.dados["fichas"].setdefault(
            codigo,
            {
                "codigo": codigo,
                "categoria": categoria,
                "origem": origem,
                "licenca": licenca,
                "historico": [],
            },
        )
        ficha["categoria"] = categoria
        ficha["origem"] = origem
        ficha["licenca"] = licenca
        self._gravar()
        return ficha

    def _emprestimo_aberto(self, codigo):
        for e in self.dados["emprestimos"]:
            if e["codigo"] == codigo and e["devolucao"] is None:
                return e
        return None

    def emprestar(self, codigo, executora, rodada):
        if codigo not in self.dados["fichas"]:
            raise ErroBiblioteca(f"ficha desconhecida: {codigo}")
        aberto = self._emprestimo_aberto(codigo)
        if aberto is not None:
            raise ErroBiblioteca(
                f"ficha {codigo} emprestada para {aberto['executora']} "
                f"na rodada {aberto['rodada']}"
            )
        emprestimo = {
            "codigo": codigo,
            "executora": executora,
            "rodada": rodada,
            "instante_emprestimo": _agora(),
            "devolucao": None,
        }
        self.dados["emprestimos"].append(emprestimo)
        self._gravar()
        return emprestimo

    def devolver(self, codigo, resultado, aplicacao, evidencia):
        if resultado not in RESULTADOS:
            raise ErroBiblioteca(f"resultado invalido: {resultado}")
        if not EVIDENCIA_RE.match(evidencia or ""):
            raise ErroBiblioteca(
                "devolucao exige evidencia arquivo:linha ou comando executado"
            )
        aberto = self._emprestimo_aberto(codigo)
        if aberto is None:
            raise ErroBiblioteca(f"ficha {codigo} nao esta emprestada")
        aberto["devolucao"] = {
            "resultado": resultado,
            "aplicacao": aplicacao,
            "evidencia": evidencia,
            "instante_devolucao": _agora(),
        }
        self.dados["fichas"][codigo]["historico"].append(
            {
                "executora": aberto["executora"],
                "rodada": aberto["rodada"],
                "resultado": resultado,
                "aplicacao": aplicacao,
                "evidencia": evidencia,
                "instante": aberto["devolucao"]["instante_devolucao"],
            }
        )
        self._gravar()
        return aberto

    def atrasos(self, rodada_atual):
        """Empréstimos abertos de rodadas anteriores à atual."""
        return [
            e
            for e in self.dados["emprestimos"]
            if e["devolucao"] is None and e["rodada"] < rodada_atual
        ]

    def escolher(self, categoria):
        """Fichas da categoria ordenadas por uso provado."""
        fichas = [
            f for f in self.dados["fichas"].values() if f["categoria"] == categoria
        ]

        def chave(f):
            acertos = sum(1 for h in f["historico"] if h["resultado"] == "funcionou")
            return (-acertos, -len(f["historico"]), f["codigo"])

        return sorted(fichas, key=chave)
