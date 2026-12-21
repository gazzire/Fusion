#!/usr/bin/env python3
"""Diario de rodada do FUSION (fatia 1 da rodada 002, corrigida na
rodada 003).

Cada chamada a um papel do trio fica gravada no diario com a
chave da etapa, da entrada, do papel e do modo do agente (real
ou simulado). Na retomada, o motor le o diario e reaproveita o
resultado gravado, sem chamar nem cobrar o papel de novo. E isso
que fecha a falha quatro da rodada 001: a ponte de quem executa
nao entra mais em laco pagando os outros papeis a cada retomada.

Correcao da rodada 003 (escape B1): o resultado de um agente
simulado nunca e reaproveitado por agente real, nem o contrario.
A chave do passo inclui papel e modo, cada registro grava o seu
modo, e registro antigo sem campo de modo conta como simulado.
Sem isso, o selo de modo fechava pronto_para_o_dono com zero
chamadas reais, so reaproveitando passo simulado gravado.

O diario e um arquivo de linhas em JSON, somente acrescentavel:
linha gravada nunca e reescrita.
"""

import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    import fcntl
except ImportError:  # ambiente sem fcntl: escrita falha fechada
    fcntl = None

MODO_REAL = "real"
MODO_SIMULADO = "simulado"


def _gravavel(caractere: str) -> bool:
    try:
        caractere.encode("utf-8")
        return True
    except UnicodeEncodeError:
        return False


def normalizar_texto(texto: str) -> str:
    """Texto gravavel em utf-8: substituto isolado vira U+FFFD
    (escape E9, rodada 007). Funcao pequena duplicada de
    adaptadores/base.py: o diario nao importa modulo irmao."""
    try:
        texto.encode("utf-8")
        return texto
    except UnicodeEncodeError:
        return "".join(
            caractere if _gravavel(caractere) else "\ufffd"
            for caractere in texto
        )


def normalizar_estrutura(valor):
    """Normaliza toda string da estrutura (valores, chaves e
    listas aninhadas) sem alterar tipo nem ordem (E9)."""
    if isinstance(valor, str):
        return normalizar_texto(valor)
    if isinstance(valor, dict):
        return {
            normalizar_texto(chave) if isinstance(chave, str) else chave:
            normalizar_estrutura(item)
            for chave, item in valor.items()
        }
    if isinstance(valor, list):
        return [normalizar_estrutura(item) for item in valor]
    if isinstance(valor, tuple):
        return tuple(normalizar_estrutura(item) for item in valor)
    return valor


def _hash(material) -> str:
    texto = json.dumps(
        material, ensure_ascii=False, sort_keys=True, default=str
    )
    # Normalizar antes de codificar: entrada valida gera a
    # mesma chave de sempre; substituto isolado nao levanta.
    texto = normalizar_texto(texto)
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def chave_da_etapa(etapa: str, entrada, modo=None, papel=None) -> str:
    """Chave do passo. Sem modo, devolve a chave antiga (so etapa
    e entrada), que identifica registro legado. Com modo, a chave
    inclui papel e modo: passo simulado e passo real da mesma
    etapa sao registros diferentes."""
    if modo is None:
        return _hash({"etapa": etapa, "entrada": entrada})
    return _hash(
        {"etapa": etapa, "entrada": entrada, "modo": modo, "papel": papel}
    )


def modo_do_registro(registro: dict) -> str:
    """Modo de um registro gravado. Registro antigo, sem campo de
    modo, conta como simulado: nunca alimenta papel real."""
    modo = registro.get("modo")
    if modo in (MODO_REAL, MODO_SIMULADO):
        return modo
    return MODO_SIMULADO


class ErroDiario(Exception):
    pass


class DiarioRodada:
    # Varredura da rodada 012 (mesma classe de E23 a E25): o
    # registro roda sob trava fcntl.flock relendo o arquivo antes
    # de decidir, a leitura que alimenta a retomada relê o disco, e
    # todo OSError vira ErroDiario. Linha cortada continua falhando
    # alto no carregamento (disputa 27 estacionada, nao entra).
    def __init__(self, pasta_rodadas: Path, espera_trava=5.0):
        self.caminho = Path(pasta_rodadas) / "diario.jsonl"
        if isinstance(espera_trava, bool) or not isinstance(
            espera_trava, (int, float)
        ) or espera_trava < 0:
            raise ErroDiario(
                f"espera_trava precisa ser numero maior ou igual a zero; "
                f"recebido: {espera_trava!r}"
            )
        self.espera_trava = float(espera_trava)
        self._registros: dict[str, dict] = {}
        self._recarregar()

    def _recarregar(self):
        registros: dict[str, dict] = {}
        if self.caminho.exists():
            try:
                texto = self.caminho.read_text(encoding="utf-8")
            except OSError as erro:
                raise ErroDiario(
                    f"diario nao pode ser lido: {self.caminho}: {erro}"
                ) from erro
            for linha in texto.splitlines():
                linha = linha.strip()
                if not linha:
                    continue
                registro = json.loads(linha)
                registros[registro["chave"]] = registro
        self._registros = registros

    def _adquirir_trava(self):
        if fcntl is None:
            raise ErroDiario(
                "ambiente sem fcntl: escrita recusada, nunca gravar sem trava"
            )
        try:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            descritor = os.open(
                str(self.caminho) + ".lock", os.O_CREAT | os.O_RDWR, 0o644
            )
        except OSError as erro:
            raise ErroDiario(
                f"arquivo de trava nao pode ser aberto: {erro}"
            ) from erro
        prazo = time.monotonic() + self.espera_trava
        while True:
            try:
                fcntl.flock(descritor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return descritor
            except OSError as erro:
                if time.monotonic() >= prazo:
                    os.close(descritor)
                    raise ErroDiario(
                        "trava do diario ocupada por outra escrita; "
                        f"espera de {self.espera_trava} segundos estourada"
                    ) from erro
                time.sleep(0.01)

    def _registro(self, etapa: str, entrada, modo: str, papel=None):
        registro = self._registros.get(
            chave_da_etapa(etapa, entrada, modo=modo, papel=papel)
        )
        if registro is not None:
            return registro if modo_do_registro(registro) == modo else None
        if modo == MODO_SIMULADO:
            # Registro legado, gravado antes da rodada 003 sem
            # campo de modo: vale somente como simulado.
            legado = self._registros.get(chave_da_etapa(etapa, entrada))
            if legado is not None and modo_do_registro(legado) == MODO_SIMULADO:
                return legado
        return None

    def buscar(self, etapa: str, entrada, modo: str = MODO_SIMULADO, papel=None):
        self._recarregar()
        registro = self._registro(etapa, entrada, modo, papel)
        return None if registro is None else registro["resultado"]

    def registrar(
        self, etapa: str, entrada, resultado,
        modo: str = MODO_SIMULADO, papel=None,
    ):
        """Grava o resultado normalizado e devolve esse mesmo
        valor: substituto isolado vira U+FFFD antes de montar
        o registro, para a gravacao nao levantar depois da
        chamada e a retomada nao chamar o lado de novo (E9)."""
        etapa = normalizar_texto(etapa) if isinstance(etapa, str) else etapa
        papel = normalizar_texto(papel) if isinstance(papel, str) else papel
        resultado = normalizar_estrutura(resultado)
        chave = chave_da_etapa(etapa, entrada, modo=modo, papel=papel)
        descritor = self._adquirir_trava()
        try:
            # Dentro da trava, relê o disco antes de decidir: outra
            # instancia pode ter registrado o mesmo passo, e o
            # diario grava cada passo uma unica vez.
            self._recarregar()
            if chave in self._registros:
                return self._registros[chave]["resultado"]
            registro = {
                "chave": chave,
                "etapa": etapa,
                "papel": papel,
                "modo": modo,
                "real": modo == MODO_REAL,
                "resultado": resultado,
                "gravado_em": datetime.now(timezone.utc).isoformat(),
            }
            try:
                with self.caminho.open("a", encoding="utf-8") as arquivo:
                    arquivo.write(
                        json.dumps(registro, ensure_ascii=False) + "\n"
                    )
                    arquivo.flush()
                    os.fsync(arquivo.fileno())
            except OSError as erro:
                raise ErroDiario(
                    f"gravacao do diario falhou: {erro}"
                ) from erro
            self._registros[chave] = registro
            return resultado
        finally:
            try:
                fcntl.flock(descritor, fcntl.LOCK_UN)
            except OSError:
                pass
            os.close(descritor)

    def chamada_com_origem(
        self, etapa: str, entrada, funcao,
        modo: str = MODO_SIMULADO, papel=None,
    ):
        """Reaproveita o resultado gravado do mesmo papel e modo,
        ou executa e grava. Devolve (resultado, origem): a origem
        diz o papel, o modo e se o passo veio do diario, para o
        selo de modo conferir o que de fato rodou."""
        self._recarregar()
        registro = self._registro(etapa, entrada, modo, papel)
        if registro is not None:
            origem = {
                "papel": papel,
                "modo": modo_do_registro(registro),
                "real": modo_do_registro(registro) == MODO_REAL,
                "reaproveitado": True,
            }
            return registro["resultado"], origem
        resultado = funcao()
        # Devolve o valor normalizado, o mesmo que fica gravado:
        # a primeira execucao e a retomada devolvem o mesmo.
        resultado = self.registrar(
            etapa, entrada, resultado, modo=modo, papel=papel
        )
        origem = {
            "papel": papel,
            "modo": modo,
            "real": modo == MODO_REAL,
            "reaproveitado": False,
        }
        return resultado, origem

    def chamada(
        self, etapa: str, entrada, funcao,
        modo: str = MODO_SIMULADO, papel=None,
    ):
        """Reaproveita o resultado gravado ou executa e grava."""
        resultado, _origem = self.chamada_com_origem(
            etapa, entrada, funcao, modo=modo, papel=papel
        )
        return resultado
