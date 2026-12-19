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

import copy
import json
import os
import tempfile
from pathlib import Path

try:
    from adaptadores.base import ErroAdaptador, forma_consenso, normalizar_estrutura
except ImportError:  # execucao direta dentro da pasta adaptadores
    from base import ErroAdaptador, forma_consenso, normalizar_estrutura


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
        # Entregas validadas e ainda nao apagadas (escape E14,
        # rodada 009): tarefa -> (caminho, conteudo entregue).
        # O arquivo so sai depois que o motor confirma o registro
        # no diario, chamando apagar_resultado_entregue.
        self._entregas_pendentes: dict[str, tuple[Path, dict]] = {}

    def _ler_resultado(self, caminho: Path):
        """Conteudo normalizado do arquivo, ou None se ausente,
        ilegivel ou fora de forma. Nunca levanta: serve so para
        decidir o apagamento depois do registro."""
        try:
            conteudo = json.loads(caminho.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            return None
        if not isinstance(conteudo, dict):
            return None
        return normalizar_estrutura(conteudo)

    @staticmethod
    def _apagar(caminho: Path) -> None:
        """Apaga sem excecao crua (rodada 012): arquivo que some
        entre a leitura e o apagamento nao levanta; outra falha do
        sistema de arquivos deixa o arquivo para o proximo _pedir
        revalidar, nunca quebra o passo ja registrado."""
        try:
            caminho.unlink(missing_ok=True)
        except OSError:
            pass

    def _mesma_entrega(self, candidato: dict, esperado: dict) -> bool:
        """O conteudo do arquivo e a mesma entrega ja registrada?

        Compara o conteudo normalizado direto e tambem depois
        dos ajustes que os metodos deste adaptador aplicam sobre
        o conteudo entregue antes de o diario gravar (padroes de
        atacar e forma do consenso): na retomada, o passo
        registrado ja traz esses ajustes e o arquivo ainda nao."""
        esperado = normalizar_estrutura(esperado)
        if candidato == esperado:
            return True
        com_padroes = dict(candidato)
        com_padroes.setdefault("reproducao", None)
        com_padroes.setdefault("declaracao", "")
        if com_padroes == esperado:
            return True
        try:
            return forma_consenso(copy.deepcopy(candidato)) == esperado
        except ErroAdaptador:
            return False

    def apagar_resultado_entregue(self, conteudo_registrado=None) -> None:
        """Apaga o arquivo de resultado somente depois do
        registro no diario (escape E14, rodada 009).

        Idempotente: arquivo ausente nao levanta. Arquivo com
        conteudo diferente do entregue e um resultado novo e nao
        e apagado. Sem conteudo_registrado, usa as entregas
        guardadas em memoria por _pedir. Com conteudo_registrado
        (passo reaproveitado do diario, por exemplo depois de
        uma queda entre o registro e o apagamento), apaga o
        arquivo cujo conteudo atual e a mesma entrega do passo
        registrado."""
        if conteudo_registrado is not None and isinstance(
            conteudo_registrado, dict
        ):
            for caminho in sorted(
                self.pasta.glob("resultado-muse-*.json")
            ):
                atual = self._ler_resultado(caminho)
                if atual is not None and self._mesma_entrega(
                    atual, conteudo_registrado
                ):
                    self._apagar(caminho)
        for tarefa, (caminho, entregue) in list(
            self._entregas_pendentes.items()
        ):
            atual = self._ler_resultado(caminho)
            if atual is not None and atual == entregue:
                self._apagar(caminho)
            # Entrega ja registrada: a pendencia se resolve aqui.
            # Arquivo diferente fica para o proximo _pedir, que
            # valida e guarda a nova entrega.
            del self._entregas_pendentes[tarefa]

    def _pedir(self, tarefa: str, dados: dict) -> dict:
        resultado = self.pasta / f"resultado-muse-{tarefa}.json"
        if resultado.exists():
            # Valida a forma ANTES de qualquer apagamento (escape
            # E11, rodada 008): JSON invalido ou valor que nao e
            # objeto levanta ErroAdaptador e o arquivo permanece
            # onde esta. O arquivo NAO e apagado aqui (escape
            # E14, rodada 009): o conteudo validado e normalizado
            # fica guardado em memoria e o motor apaga o arquivo
            # com apagar_resultado_entregue somente depois que o
            # diario registra o passo. Se a gravacao do diario
            # falhar nessa janela, a entrega continua na pasta e
            # a retomada a consome sem pedir a Muse de novo
            # (invariante 9).
            try:
                conteudo = json.loads(resultado.read_text(encoding="utf-8"))
            except OSError as exc:
                raise ErroAdaptador(
                    f"resultado da Muse na tarefa {tarefa} nao pode ser "
                    f"lido: {exc}; o arquivo permanece em {resultado}"
                ) from exc
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise ErroAdaptador(
                    f"resultado da Muse na tarefa {tarefa} nao e JSON "
                    f"valido: {exc}; o arquivo permanece em {resultado}"
                ) from exc
            if not isinstance(conteudo, dict):
                raise ErroAdaptador(
                    f"resultado da Muse na tarefa {tarefa} nao e objeto: "
                    f"{type(conteudo).__name__}; o arquivo permanece em "
                    f"{resultado}"
                )
            conteudo = normalizar_estrutura(conteudo)
            self._entregas_pendentes[tarefa] = (resultado, conteudo)
            self.uso["chamadas"] += 1
            return conteudo
        pacote = self.pasta / "pacote-muse.json"
        texto = json.dumps(
            {
                "tarefa": tarefa,
                "dados": normalizar_estrutura(dados),
                "instrucoes": (
                    "Execute a tarefa, prove na fonte, e grave o resultado em "
                    f"rodadas/resultado-muse-{tarefa}.json na branch da semente. "
                    "O push do resultado retoma a rodada."
                ),
            },
            ensure_ascii=False,
            indent=1,
        )
        # Gravacao atomica (rodada 012): temporario de nome unico na
        # mesma pasta, fsync e os.replace; OSError vira ErroAdaptador
        # e nenhum pacote truncado fica para a ponte ler.
        temporario = None
        try:
            descritor, temporario = tempfile.mkstemp(
                prefix=".pacote-muse-", suffix=".tmp", dir=self.pasta
            )
            with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
                arquivo.write(texto)
                arquivo.flush()
                os.fsync(arquivo.fileno())
            os.replace(temporario, pacote)
            temporario = None
        except OSError as exc:
            raise ErroAdaptador(
                f"pacote da tarefa {tarefa} nao pode ser gravado: {exc}"
            ) from exc
        finally:
            if temporario is not None:
                try:
                    os.unlink(temporario)
                except OSError:
                    pass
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
        return forma_consenso(resultado)
