#!/usr/bin/env python3
"""Registro de disputas do FUSION.

Melhoria vinda do agent-debate e do agent-arena: toda divergencia
entre as inteligencias ganha uma linha num registro unico, com
estado aberto, fechado ou estacionado, evidencia obrigatoria
citando arquivo e linha, e dissenso preservado com nome e motivo.

Regras:
- Disputa abre somente com evidencia no formato arquivo::simbolo#impressao
  (formato novo) ou arquivo:linha (formato antigo, aceito durante a
  migracao). Nos dois formatos o arquivo citado tem que existir; no
  formato novo o simbolo tem que existir e a impressao tem que conferir.
- Disputa fecha somente com reproducao executavel citada.
- Ideia fora do escopo da semente estaciona, nao entra na
  construcao.
- Dissenso de quem perdeu fica gravado, nunca apagado.
"""
import ast
import copy
import hashlib
import json
import os
import re
import tempfile
import time

try:
    import fcntl
except ImportError:  # ambiente sem fcntl: escrita falha fechada
    fcntl = None

# Formato novo: arquivo::simbolo#impressao (impressao = sha256 hex de 64).
# Formato antigo: arquivo:linha, aceito durante a migracao.
EVIDENCIA_NOVA = re.compile(r"^([\w./-]+)::([\w.]+)#([0-9a-f]{64})$")
EVIDENCIA = re.compile(r"^[\w./-]+:\d+$")
ESTADOS = ("aberta", "fechada", "estacionada")


_KERNEL_EVIDENCE = None


def _kernel_evidence():
    """Carrega kernel/evidence.py pelo caminho, uma vez (coletor unico, E29)."""
    global _KERNEL_EVIDENCE
    if _KERNEL_EVIDENCE is None:
        import importlib.util

        alvo = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "kernel", "evidence.py",
        )
        spec = importlib.util.spec_from_file_location("_fusion_kernel_evidence", alvo)
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        _KERNEL_EVIDENCE = modulo
    return _KERNEL_EVIDENCE


def _simbolos(caminho):
    """Mapa simbolo -> [(linha, impressao)] pelo coletor unico do nucleo (E29):
    kernel/evidence.py::collect_symbols, chamado pelo caminho. Este modulo nao
    coleta nem imprime por conta propria. Simbolo repetido devolve todas as
    linhas para a recusa por ambiguidade."""
    return _kernel_evidence().collect_symbols(caminho)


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


def _raiz_do_repositorio():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _caminho_na_arvore(raiz, nome):
    """E27: a evidencia so vale dentro da arvore do repositorio, como na
    biblioteca; caminho absoluto ou com .. que escapa da raiz recusa."""
    base = os.path.realpath(raiz)
    caminho = os.path.realpath(os.path.join(base, nome))
    if os.path.commonpath([base, caminho]) != base:
        raise ErroDisputa(f"evidencia fora da arvore do repositorio: {nome}")
    return caminho


def _validar_evidencia(evidencia, raiz=None):
    if not evidencia or not isinstance(evidencia, str):
        raise ErroDisputa(
            "evidencia obrigatoria no formato arquivo::simbolo#impressao "
            f"ou arquivo:linha; recebido: {evidencia!r}"
        )
    texto = evidencia.strip()
    raiz = raiz or _raiz_do_repositorio()
    nova = EVIDENCIA_NOVA.match(texto)
    if nova:
        nome, simbolo, impressao = nova.groups()
        caminho = _caminho_na_arvore(raiz, nome)
        if not os.path.isfile(caminho):
            raise ErroDisputa(f"evidencia aponta arquivo inexistente: {nome}")
        try:
            achados = _simbolos(caminho)
        except (OSError, SyntaxError, UnicodeDecodeError) as erro:
            raise ErroDisputa(
                f"evidencia nao pode ser conferida em {nome}: {erro}"
            ) from erro
        if simbolo not in achados:
            raise ErroDisputa(
                f"evidencia aponta simbolo inexistente: {nome}::{simbolo}"
            )
        if len(achados[simbolo]) > 1:
            linhas = [linha for linha, _ in achados[simbolo]]
            raise ErroDisputa(
                f"evidencia ambigua: simbolo {simbolo} repetido em "
                f"{nome} nas linhas {linhas}"
            )
        if achados[simbolo][0][1] != impressao:
            raise ErroDisputa(
                f"impressao da evidencia nao confere: {nome}::{simbolo}"
            )
        return
    if EVIDENCIA.match(texto):
        nome, linha = texto.rsplit(":", 1)
        caminho = _caminho_na_arvore(raiz, nome)
        if not os.path.isfile(caminho):
            raise ErroDisputa(f"evidencia aponta arquivo inexistente: {nome}")
        try:
            with open(caminho, encoding="utf-8") as f:
                total = len(f.read().splitlines())
        except (OSError, UnicodeDecodeError) as erro:
            raise ErroDisputa(
                f"evidencia nao pode ser conferida em {nome}: {erro}"
            ) from erro
        if int(linha) < 1 or int(linha) > total:
            raise ErroDisputa(
                f"evidencia aponta linha inexistente: {nome}:{linha} "
                f"(arquivo tem {total} linhas)"
            )
        return
    raise ErroDisputa(
        "evidencia obrigatoria no formato arquivo::simbolo#impressao "
        f"ou arquivo:linha; recebido: {evidencia!r}"
    )


class RegistroDisputas:
    # Varredura da rodada 012 (mesma classe de E23 a E25): escrita
    # dentro de secao critica com trava fcntl.flock relendo o disco
    # antes de decidir, temporario de nome unico, todo OSError
    # virando ErroDisputa e leitura relendo o disco. Sem fcntl, a
    # escrita falha fechada.
    def __init__(self, caminho, espera_trava=5.0, raiz=None):
        self.caminho = caminho
        self.raiz = raiz or _raiz_do_repositorio()
        if isinstance(espera_trava, bool) or not isinstance(
            espera_trava, (int, float)
        ) or espera_trava < 0:
            raise ErroDisputa(
                f"espera_trava precisa ser numero maior ou igual a zero; "
                f"recebido: {espera_trava!r}"
            )
        self.espera_trava = float(espera_trava)
        self.dados = self._ler_disco()

    def _ler_disco(self):
        if not os.path.exists(self.caminho):
            return {"disputas": []}
        try:
            with open(self.caminho, encoding="utf-8") as f:
                dados = json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError) as erro:
            raise ErroDisputa(
                f"registro de disputas ilegivel: {self.caminho}: {erro}"
            ) from erro
        except OSError as erro:
            raise ErroDisputa(
                f"registro de disputas nao pode ser lido: {self.caminho}: {erro}"
            ) from erro
        if not isinstance(dados, dict) or not isinstance(
            dados.get("disputas"), list
        ):
            raise ErroDisputa(
                f"registro de disputas fora da forma: {self.caminho}"
            )
        return dados

    def _adquirir_trava(self):
        if fcntl is None:
            raise ErroDisputa(
                "ambiente sem fcntl: escrita recusada, nunca gravar sem trava"
            )
        pasta = os.path.dirname(self.caminho)
        try:
            if pasta:
                os.makedirs(pasta, exist_ok=True)
            descritor = os.open(
                self.caminho + ".lock", os.O_CREAT | os.O_RDWR, 0o644
            )
        except OSError as erro:
            raise ErroDisputa(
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
                    raise ErroDisputa(
                        "trava do registro de disputas ocupada por outra "
                        f"escrita; espera de {self.espera_trava} segundos "
                        "estourada"
                    ) from erro
                time.sleep(0.01)

    def _secao_critica(self, operacao):
        descritor = self._adquirir_trava()
        try:
            return operacao()
        finally:
            try:
                fcntl.flock(descritor, fcntl.LOCK_UN)
            except OSError:
                pass
            os.close(descritor)

    def _salvar(self, dados):
        # Gravacao atomica (escape E12, rodada 008): escreve em
        # arquivo temporario de nome unico na mesma pasta e troca
        # com os.replace. Falha no meio da gravacao deixa o
        # registro antigo intacto, nunca um JSON truncado, e vira
        # ErroDisputa (rodada 012). Todo texto e normalizado antes
        # de gravar: substituto isolado vira U+FFFD.
        dados = _normalizar_estrutura(dados)
        pasta = os.path.dirname(os.path.abspath(self.caminho))
        temporario = None
        try:
            descritor, temporario = tempfile.mkstemp(
                dir=pasta, prefix=".disputas-", suffix=".tmp"
            )
            with os.fdopen(descritor, "w", encoding="utf-8") as f:
                json.dump(dados, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporario, self.caminho)
            temporario = None
        except OSError as erro:
            raise ErroDisputa(
                f"gravacao do registro de disputas falhou: {erro}"
            ) from erro
        finally:
            if temporario is not None:
                try:
                    os.unlink(temporario)
                except OSError:
                    pass
        self.dados = dados

    @staticmethod
    def _achar_em(dados, numero):
        for disputa in dados["disputas"]:
            if disputa["numero"] == numero:
                return disputa
        raise ErroDisputa(f"disputa {numero} nao existe")

    def _achar(self, numero):
        return self._achar_em(self.dados, numero)

    def abrir(self, titulo, autor, evidencia, descricao):
        _validar_evidencia(evidencia, raiz=self.raiz)
        return self._secao_critica(
            lambda: self._abrir_na_trava(titulo, autor, evidencia, descricao)
        )

    def _abrir_na_trava(self, titulo, autor, evidencia, descricao):
        dados = copy.deepcopy(self._ler_disco())
        numero = len(dados["disputas"]) + 1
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
        dados["disputas"].append(disputa)
        self._salvar(dados)
        return numero

    def fechar(self, numero, reproducao, dissenso=None):
        if not reproducao or not reproducao.strip():
            raise ErroDisputa(
                "fechar disputa exige reproducao executavel citada"
            )
        return self._secao_critica(
            lambda: self._fechar_na_trava(numero, reproducao, dissenso)
        )

    def _fechar_na_trava(self, numero, reproducao, dissenso):
        dados = copy.deepcopy(self._ler_disco())
        disputa = self._achar_em(dados, numero)
        if disputa["estado"] != "aberta":
            raise ErroDisputa(
                f"disputa {numero} nao esta aberta: {disputa['estado']}"
            )
        disputa["estado"] = "fechada"
        disputa["reproducao"] = _normalizar_texto(reproducao.strip())
        if dissenso:
            disputa["dissenso"] = _normalizar_texto(dissenso)
        self._salvar(dados)

    def estacionar(self, numero, motivo):
        return self._secao_critica(
            lambda: self._estacionar_na_trava(numero, motivo)
        )

    def _estacionar_na_trava(self, numero, motivo):
        dados = copy.deepcopy(self._ler_disco())
        disputa = self._achar_em(dados, numero)
        disputa["estado"] = "estacionada"
        disputa["motivo_estacionamento"] = _normalizar_texto(motivo)
        self._salvar(dados)

    def abertas(self):
        self.dados = self._ler_disco()
        return [d for d in self.dados["disputas"] if d["estado"] == "aberta"]

    def resumo(self):
        self.dados = self._ler_disco()
        contagem = {estado: 0 for estado in ESTADOS}
        for disputa in self.dados["disputas"]:
            contagem[disputa["estado"]] += 1
        return contagem
