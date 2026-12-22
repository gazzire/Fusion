"""Skills que acompanham a Gift FUSION.

O pacote traz um índice pronto (skills.json). O usuário pode baixar as skills
novas sem esperar outra versão do pacote; o que foi baixado fica na pasta dele e
só entra depois de validado. Nada é baixado sem o comando dele.
"""
from __future__ import annotations

import json
import math
import os
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

from . import biblioteca_ponte as ponte

INDICE_DO_PACOTE = Path(__file__).with_name("skills.json")
ENDERECO = "https://raw.githubusercontent.com/gazzire/fusion/main/gift_fusion/skills.json"
TAMANHO_MAXIMO = 5_000_000
LIMITE = 3
# palavras que aparecem em quase todo pedido e não dizem o assunto
_GENERICAS = {"criar", "fazer", "quero", "preciso", "usar", "novo", "nova", "meu", "minha", "app", "aplicativo",
              "site", "sistema", "ter", "tem", "pessoa", "pessoas", "simples", "bem", "projeto", "codigo"}


class SkillsErro(ponte.PonteErro):
    """O índice de skills não pôde ser lido, baixado ou gravado."""


def pasta_do_usuario() -> Path:
    return Path(os.environ.get("GIFT_FUSION_PASTA") or Path.home() / ".gift_fusion")


def _validar(fichas: list[dict]) -> list[dict]:
    for f in fichas:
        passos = f.get("passos")
        if (not isinstance(f.get("titulo"), str) or not isinstance(passos, list) or not passos
                or not all(isinstance(p, str) and p.strip() for p in passos)):
            raise SkillsErro(f"skill {f['id']!r} sem título ou sem passos")
    return fichas


def _ler_usos() -> dict:
    try:
        usos = json.loads((pasta_do_usuario() / "usos.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(usos, dict):
        return {}
    return {k: v for k, v in usos.items() if isinstance(v, int) and not isinstance(v, bool) and v > 0}


def carregar() -> tuple[list[dict], str]:
    """Skills disponíveis e um aviso (vazio quando está tudo certo). As baixadas completam as do pacote."""
    todas = {f["id"]: f for f in _validar(ponte.carregar_indice(INDICE_DO_PACOTE))}
    aviso = ""
    baixado = pasta_do_usuario() / "skills.json"
    if baixado.is_file():
        try:
            todas.update((f["id"], f) for f in _validar(ponte.carregar_indice(baixado)))
        except (ponte.PonteErro, OSError):
            aviso = "As skills baixadas estão com defeito e foram ignoradas. Rode: fusion skills --atualizar"
    usos = _ler_usos()
    return [dict(f, usos_provados=usos.get(f["id"], 0)) for f in todas.values()], aviso


def escolher(ideia: Any, fichas: list[dict], limite: int = LIMITE) -> list[dict]:
    """Até `limite` skills do assunto. Palavra rara pesa mais; palavra genérica não conta; sem assunto, nenhuma."""
    if not isinstance(ideia, str):
        return []
    pedido = ponte._termos(ideia) - _GENERICAS
    termos = [ponte._termos(" ".join([f["problema"], f["titulo"], *f.get("termos", [])])) for f in fichas]
    chaves = [ponte._termos(" ".join(f.get("termos", []))) for f in fichas]
    peso = {t: math.log(1 + len(fichas) / n) for t in pedido if (n := sum(t in x for x in termos))}
    notas = []
    for f, do_texto, da_chave in zip(fichas, termos, chaves):
        if not pedido & da_chave:  # só vale quando o pedido toca um termo declarado da skill
            continue
        nota = sum(peso[t] for t in pedido & do_texto) + sum(peso[t] for t in pedido & da_chave)
        notas.append((nota * (1 + 0.1 * min(f.get("usos_provados", 0), 5)), f))
    if not notas:
        return []
    corte = max(n for n, _ in notas) / 3
    notas.sort(key=lambda x: (-x[0], x[1]["id"]))
    return [f for n, f in notas if n >= corte][:limite]


def da_ideia(estado: dict) -> tuple[list[dict], str]:
    """Skills da ideia. A escolha da primeira rodada vale até o fim, para o histórico não perder a referência."""
    fichas, aviso = carregar()
    registro = estado.get("biblioteca")
    if isinstance(registro, dict) and isinstance(registro.get("fichas"), list):
        return [f for f in fichas if f["id"] in registro["fichas"]], aviso
    return escolher(estado.get("ideia"), fichas), aviso


def _gravar(destino: Path, texto: str) -> None:
    temporario = None
    try:
        destino.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=destino.parent, delete=False) as f:
            temporario = f.name
            f.write(texto)
        os.replace(temporario, destino)
    except OSError as exc:
        if temporario:
            Path(temporario).unlink(missing_ok=True)
        raise SkillsErro(f"não consegui gravar em {destino.parent}") from exc


def registrar_acerto(ids: list[str]) -> None:
    """Rodada aprovada conta um uso provado por skill, só na máquina do usuário."""
    if not ids:
        return
    usos = _ler_usos()
    for i in ids:
        usos[i] = usos.get(i, 0) + 1
    _gravar(pasta_do_usuario() / "usos.json", json.dumps(usos, ensure_ascii=False, indent=1))


def atualizar(abrir=urllib.request.urlopen) -> int:
    """Baixa o índice público, valida e grava. Índice ruim não substitui o que já funciona."""
    try:
        with abrir(ENDERECO, timeout=20) as resposta:
            dados = resposta.read(TAMANHO_MAXIMO + 1)
    except OSError as exc:
        raise SkillsErro("não consegui baixar as skills; confira a internet e tente de novo") from exc
    if len(dados) > TAMANHO_MAXIMO:
        raise SkillsErro("o índice baixado é grande demais e foi recusado")
    try:
        conteudo = json.loads(dados.decode("utf-8"))
        fichas = conteudo.get("fichas") if isinstance(conteudo, dict) else conteudo
        total = len(_validar(ponte._validar_fichas(fichas)))
    except (ValueError, ponte.PonteErro) as exc:
        raise SkillsErro("o índice baixado está com defeito e foi recusado") from exc
    _gravar(pasta_do_usuario() / "skills.json", dados.decode("utf-8"))
    return total
