"""Ponte da Muse para o FUSION, por estado.

Papel no trio: executar e atacar com prova. A Muse e a unica com
maos para construir, testar, conferir na fonte e operar o GitHub,
e entra sem chave de API: pela operacao da propria Muse.

Como a ponte funciona: quando o motor precisa da Muse, o
adaptador grava o pacote da tarefa em rodadas/pacote-muse.json e
levanta AguardandoMuse. O motor grava o estado e para. A Muse le
o pacote, executa, e grava o resultado em
rodadas/resultado-muse-<tarefa>.json na branch da semente. O push
desse resultado acorda o orquestrador, que retoma a rodada do
ponto gravado.
"""

import json
from pathlib import Path


class AguardandoMuse(Exception):
    """O motor pausou esperando a Muse executar a tarefa."""

    def __init__(self, tarefa: str, pacote: Path):
        super().__init__(f"aguardando a Muse: tarefa {tarefa}, pacote em {pacote}")
        self.tarefa = tarefa
        self.pacote = pacote


class AgenteMuseEstado:
    nome = "muse"
    real = True

    def __init__(self, pasta_rodadas: Path):
        self.pasta = Path(pasta_rodadas)
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.uso = {"tokens_entrada": 0, "tokens_saida": 0, "custo_usd": 0.0, "chamadas": 0}

    def _pedir(self, tarefa: str, dados: dict) -> dict:
        resultado = self.pasta / f"resultado-muse-{tarefa}.json"
        if resultado.exists():
            conteudo = json.loads(resultado.read_text(encoding="utf-8"))
            resultado.unlink()
            self.uso["chamadas"] += 1
            return conteudo
        pacote = self.pasta / "pacote-muse.json"
        pacote.write_text(
            json.dumps(
                {
                    "tarefa": tarefa,
                    "dados": dados,
                    "instrucoes": (
                        "Execute a tarefa, prove na fonte, e grave o resultado em "
                        f"rodadas/resultado-muse-{tarefa}.json na branch da semente. "
                        "O push do resultado retoma a rodada."
                    ),
                },
                ensure_ascii=False,
                indent=1,
            ),
            encoding="utf-8",
        )
        raise AguardandoMuse(tarefa, pacote)

    def construir(self, semente: dict, desenho: dict, interpelacao: dict) -> dict:
        return self._pedir(
            "construir",
            {"semente": semente, "desenho": desenho, "interpelacao": interpelacao},
        )

    def corrigir(self, construcao: dict, escapes: list) -> dict:
        return self._pedir("corrigir", {"construcao": construcao, "escapes": escapes})

    def atacar(self, alvo: dict) -> dict:
        resultado = self._pedir("atacar", {"alvo": alvo})
        resultado.setdefault("reproducao", None)
        resultado.setdefault("declaracao", "")
        return resultado

    def consenso(self, construcao: dict, revisao: dict) -> dict:
        resultado = self._pedir(
            "consenso", {"construcao": construcao, "revisao": revisao}
        )
        resultado.setdefault("concorda", False)
        return resultado
