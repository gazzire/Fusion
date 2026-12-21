"""Preparação compartilhada do juiz paralelo da FUSION.

Biblioteca padrão apenas. O cache guarda SOMENTE a preparação compartilhada,
nunca o veredito de um ataque. A chave carrega a cabeça julgada e a impressão
do conteúdo. Entrada inválida levanta erro nomeado; nada devolve vazio mudo.
"""
from __future__ import annotations

import hashlib
import importlib
import json
import os
import re
from pathlib import Path
from typing import Any, Callable

PREFIXO = "preparacao-juiz"
CAMPOS = {"chave": str, "ok": bool, "conteudo": dict, "integridade_sha256": str}
_HEX_CABECA = re.compile(r"^[0-9a-f]{7,64}$")
_HEX_IMPRESSAO = re.compile(r"^[0-9a-f]{64}$")
_CHAVE = re.compile(rf"^{PREFIXO}-([0-9a-f]{{7,64}})-([0-9a-f]{{64}})$")
_NOMES_VEREDITO = ("veredito", "verdict", "aprovad", "reprovad", "falha_confirmada", "falhas_confirmadas")
_CAMINHO_ABSOLUTO = re.compile(r"^(/|\\\\|[A-Za-z]:[\\/])")
_CAMINHO_TEMPORARIO = re.compile(r"(/tmp/|/var/folders/|\\temp\\|appdata|runner/_temp|runner\\_temp)", re.I)


class PreparacaoErro(Exception):
    """Base de todas as recusas deste módulo."""


class EntradaInvalida(PreparacaoErro):
    pass


class PreparacaoJaExiste(PreparacaoErro):
    pass


class PreparacaoAusente(PreparacaoErro):
    pass


class PreparacaoIlegivel(PreparacaoErro):
    pass


class CampoAusente(PreparacaoErro):
    pass


class CampoDesconhecido(PreparacaoErro):
    pass


class TipoErrado(PreparacaoErro):
    pass


class CampoDeVeredito(PreparacaoErro):
    pass


class CaminhoNaPreparacao(PreparacaoErro):
    pass


class IntegridadeInvalida(PreparacaoErro):
    pass


class ImpressaoDivergente(PreparacaoErro):
    pass


class ProdutorIndisponivel(PreparacaoErro):
    pass


def _canonico(valor: Any) -> bytes:
    return json.dumps(valor, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def impressao_conteudo(conteudo: dict) -> str:
    if not isinstance(conteudo, dict):
        raise TipoErrado("conteudo deve ser dict")
    try:
        return hashlib.sha256(_canonico(conteudo)).hexdigest()
    except (TypeError, ValueError) as exc:
        raise TipoErrado(f"conteudo não é JSON puro e finito: {exc}") from exc


def chave_cache(cabeca_julgada: str, impressao_conteudo: str) -> str:
    """Chave determinística: nome + cabeça + impressão. Sem caminho algum."""
    if not isinstance(cabeca_julgada, str) or not _HEX_CABECA.match(cabeca_julgada):
        raise EntradaInvalida("cabeca_julgada deve ser sha hexadecimal minúsculo de 7 a 64 caracteres")
    if not isinstance(impressao_conteudo, str) or not _HEX_IMPRESSAO.match(impressao_conteudo):
        raise EntradaInvalida("impressao_conteudo deve ser sha256 hexadecimal minúsculo de 64 caracteres")
    return f"{PREFIXO}-{cabeca_julgada}-{impressao_conteudo}"


def _integridade(chave: str, ok: bool, conteudo: dict) -> str:
    return hashlib.sha256(_canonico({"chave": chave, "ok": ok, "conteudo": conteudo})).hexdigest()


def _varrer(valor: Any, caminho: str = "$") -> None:
    """Recusa campo de veredito e caminho absoluto/temporário em qualquer nível."""
    if isinstance(valor, dict):
        for k, v in valor.items():
            if not isinstance(k, str):
                raise TipoErrado(f"chave não textual em {caminho}")
            if any(n in k.lower() for n in _NOMES_VEREDITO):
                raise CampoDeVeredito(f"campo de veredito proibido na preparação: {caminho}.{k}")
            _varrer(v, f"{caminho}.{k}")
    elif isinstance(valor, list):
        for i, v in enumerate(valor):
            _varrer(v, f"{caminho}[{i}]")
    elif isinstance(valor, str):
        if _CAMINHO_ABSOLUTO.match(valor) or _CAMINHO_TEMPORARIO.search(valor):
            raise CaminhoNaPreparacao(f"caminho absoluto ou temporário em {caminho}")


def _arquivo(destino: Path, chave: str) -> Path:
    return Path(destino) / f"{chave}.json"


def _produtor_padrao(arquivos: dict | None) -> Callable[[], dict]:
    try:
        modulo = importlib.import_module("preparacao_compartilhada")
    except ImportError as exc:
        raise ProdutorIndisponivel("módulo preparacao_compartilhada não encontrado; passe produtor=") from exc
    criar = getattr(modulo, "criar_preparacao", None)
    validar = getattr(modulo, "validar_preparacao", None)
    if not callable(criar) or not callable(validar):
        raise ProdutorIndisponivel("preparacao_compartilhada não expõe criar_preparacao/validar_preparacao; passe produtor=")
    if not isinstance(arquivos, dict) or not arquivos:
        raise ProdutorIndisponivel("produtor padrão exige arquivos= com o conteúdo da preparação")

    def produzir() -> dict:
        # Contrato da preparacao confrontada: conteudo em bytes.
        em_bytes = {nome: (conteudo if isinstance(conteudo, bytes)
                           else str(conteudo).encode("utf-8"))
                    for nome, conteudo in arquivos.items()}
        pacote = criar("preparacao-juiz", em_bytes)
        return validar(pacote)

    return produzir


def preparar(cabeca_julgada: str, destino: Path, produtor: Callable[[], dict] | None = None, arquivos: dict | None = None) -> Path:
    """Produz a preparação uma única vez e grava o artefato. Recusa se já houver válida para a cabeça."""
    chave_cache(cabeca_julgada, "0" * 64)  # valida a cabeça cedo
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    for existente in sorted(destino.glob(f"{PREFIXO}-{cabeca_julgada}-*.json")):
        try:
            _carregar(existente, cabeca_julgada)
        except PreparacaoErro:
            continue  # inválida não conta como preparação válida
        raise PreparacaoJaExiste(f"já existe preparação válida para a cabeça {cabeca_julgada}: {existente.name}")
    conteudo = (produtor or _produtor_padrao(arquivos))()
    if not isinstance(conteudo, dict) or not conteudo:
        raise EntradaInvalida("o produtor deve devolver dict não vazio")
    _varrer(conteudo)
    chave = chave_cache(cabeca_julgada, impressao_conteudo(conteudo))
    artefato = {"chave": chave, "ok": True, "conteudo": conteudo, "integridade_sha256": _integridade(chave, True, conteudo)}
    alvo = _arquivo(destino, chave)
    try:
        with open(alvo, "x", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(artefato, sort_keys=True, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    except FileExistsError as exc:
        raise PreparacaoJaExiste(f"preparação já gravada: {alvo.name}") from exc
    return alvo


def _carregar(arquivo: Path, cabeca_julgada: str) -> dict:
    try:
        bruto = Path(arquivo).read_text(encoding="utf-8")
        artefato = json.loads(bruto)
    except FileNotFoundError as exc:
        raise PreparacaoAusente(f"preparação não encontrada: {Path(arquivo).name}") from exc
    except (OSError, ValueError) as exc:
        raise PreparacaoIlegivel(f"preparação ilegível: {exc}") from exc
    if not isinstance(artefato, dict):
        raise TipoErrado("artefato deve ser objeto JSON")
    for campo in CAMPOS:
        if campo not in artefato:
            raise CampoAusente(f"campo ausente: {campo}")
    for campo in artefato:
        if campo not in CAMPOS:
            if any(n in str(campo).lower() for n in _NOMES_VEREDITO):
                raise CampoDeVeredito(f"campo de veredito proibido na preparação: {campo}")
            raise CampoDesconhecido(f"campo desconhecido: {campo}")
    for campo, tipo in CAMPOS.items():
        if not isinstance(artefato[campo], tipo):
            raise TipoErrado(f"campo {campo} deve ser {tipo.__name__}")
    _varrer(artefato["conteudo"])
    casa = _CHAVE.match(artefato["chave"])
    if not casa:
        raise ImpressaoDivergente("chave fora do formato nome+cabeça+impressão")
    if casa.group(1) != cabeca_julgada:
        raise ImpressaoDivergente("a cabeça da chave não é a cabeça julgada")
    if casa.group(2) != impressao_conteudo(artefato["conteudo"]):
        raise ImpressaoDivergente("a impressão da chave não bate com o conteúdo")
    if artefato["integridade_sha256"] != _integridade(artefato["chave"], artefato["ok"], artefato["conteudo"]):
        raise IntegridadeInvalida("integridade_sha256 não confere")
    if Path(arquivo).stem != artefato["chave"]:
        raise ImpressaoDivergente("nome do arquivo diverge da chave")
    return artefato


def restaurar(cabeca_julgada: str, destino: Path, impressao: str | None = None) -> dict:
    """Lê a preparação, confere tudo e devolve o conteúdo. Somente leitura."""
    chave_cache(cabeca_julgada, "0" * 64)
    destino = Path(destino)
    if impressao is not None:
        arquivo = _arquivo(destino, chave_cache(cabeca_julgada, impressao))
    else:
        achados = sorted(destino.glob(f"{PREFIXO}-{cabeca_julgada}-*.json")) if destino.is_dir() else []
        if len(achados) != 1:
            raise PreparacaoAusente(f"esperava exatamente 1 preparação para a cabeça, achei {len(achados)}")
        arquivo = achados[0]
    artefato = _carregar(arquivo, cabeca_julgada)
    if impressao is not None and not artefato["chave"].endswith(impressao):
        raise ImpressaoDivergente("impressão pedida não bate com a gravada")
    if not artefato["ok"]:
        raise PreparacaoIlegivel("preparação gravada com ok=false")
    return artefato["conteudo"]


def _arquivos_da_pasta(pasta_arquivos: Path) -> dict:
    raiz = Path(pasta_arquivos)
    if not raiz.is_dir():
        raise ProdutorIndisponivel(f"pasta de arquivos da preparação não encontrada: {raiz}")
    arquivos = {}
    for caminho in sorted(raiz.rglob("*")):
        if caminho.is_file():
            arquivos[caminho.relative_to(raiz).as_posix()] = caminho.read_bytes()
    if not arquivos:
        raise ProdutorIndisponivel(f"pasta de arquivos da preparação vazia: {raiz}")
    return arquivos


if __name__ == "__main__":  # uso no fluxo: preparar | restaurar
    import sys

    modo, cabeca, pasta = sys.argv[1], sys.argv[2], sys.argv[3]
    if modo == "preparar":
        if len(sys.argv) < 5:
            raise SystemExit("preparar exige a pasta de arquivos: preparar <cabeça> <destino> <pasta_arquivos>")
        print(preparar(cabeca, Path(pasta), arquivos=_arquivos_da_pasta(Path(sys.argv[4]))).name)
    elif modo == "restaurar":
        restaurar(cabeca, Path(pasta))
        print("preparacao conferida")
    else:
        raise SystemExit("modo deve ser preparar ou restaurar")
