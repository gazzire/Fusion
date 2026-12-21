"""
Caminho de Um Clique de Ponta a Ponta para o Usuário Final — FUSION.
Biblioteca padrão somente. Nenhuma peça nova além das seis.

Invariantes:
- Instalação limpa em comando único.
- Chaves do usuário gravadas localmente uma única vez, sem nunca passar por conversa.
- Conversa guiada especifica e valida a ideia; construção só começa com aprovação explícita.
- Equipe do usuário exige famílias diferentes por papel (construcao, ataque, interpelacao).
- O projeto nasce no repositório do próprio usuário e o ciclo dispara sozinho.
- A palavra proibida ('cartão' / 'cartao') nunca aparece nas mensagens ao usuário.
"""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Any, Callable, Dict, List


def _sanitizar_mensagem_usuario(texto: str) -> str:
    """Garante que a palavra proibida nunca chegue ao usuário final."""
    proibida = ("cartão", "cartao", "Cartão", "Cartao", "CARTÃO", "CARTAO")
    limpo = str(texto or "")
    for termo in proibida:
        limpo = limpo.replace(termo, "intervenção manual")
    return limpo


def instalar_pacote_limpo(destino: Path) -> Dict[str, Any]:
    """
    Comando único de instalação limpa do ambiente local do usuário.
    Cria apenas a estrutura mínima necessária no diretório de destino.
    """
    raiz = Path(destino)
    raiz.mkdir(parents=True, exist_ok=True)
    subpastas = ["config", "especificacoes", "registros"]
    for nome in subpastas:
        (raiz / nome).mkdir(parents=True, exist_ok=True)

    manifesto = raiz / "config" / "instalacao.json"
    dados = {
        "status": "instalado",
        "ambiente": "biblioteca_padrao_python",
        "subpastas": subpastas,
    }
    manifesto.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "destino": str(raiz),
        "manifesto": str(manifesto),
        "mensagem": _sanitizar_mensagem_usuario("Instalação concluída com sucesso."),
    }


def configurar_chaves_local(
    destino_config: Path,
    chaves: Dict[str, str],
) -> Dict[str, Any]:
    """
    Salva as chaves do usuário diretamente em arquivo local restrito (0600 no POSIX),
    sem devolver nenhum valor de chave na saída/conversa.
    """
    if not chaves or not isinstance(chaves, dict):
        raise ValueError("Informe ao menos uma chave para configurar.")

    limpas: Dict[str, str] = {}
    for provedor, valor in chaves.items():
        prov = str(provedor or "").strip().lower()
        val = str(valor or "").strip()
        if not prov or not val:
            raise ValueError(f"Provedor ou chave vazia: {provedor!r}")
        limpas[prov] = val

    destino_config = Path(destino_config)
    destino_config.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino_config.with_name(destino_config.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(limpas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, destino_config)

    try:
        os.chmod(destino_config, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass

    return {
        "ok": True,
        "arquivo": str(destino_config),
        "provedores_configurados": sorted(limpas.keys()),
        "mensagem": _sanitizar_mensagem_usuario(
            "Chaves salvas localmente com segurança. Nenhum segredo foi enviado para a conversa."
        ),
    }


def validar_equipe_familias_distintas(equipe: Dict[str, str]) -> List[str]:
    """
    Exige os três papéis ('construcao', 'ataque', 'interpelacao') com famílias distintas.
    """
    papeis = ("construcao", "ataque", "interpelacao")
    familias: Dict[str, str] = {}
    for p in papeis:
        fam = str(equipe.get(p) or "").strip().lower()
        if not fam:
            raise ValueError(f"Papel obrigatório ausente na equipe: {p}")
        familias[p] = fam

    if len(set(familias.values())) != len(papeis):
        raise ValueError(
            "A equipe precisa de famílias diferentes para construcao, ataque e interpelacao."
        )
    return [f"{p}:{familias[p]}" for p in papeis]


def especificar_ideia(
    ideia: str,
    criterios_aceitacao: List[str],
    *,
    equipe: Dict[str, str],
) -> Dict[str, Any]:
    """
    Representa a saída da conversa guiada: entende, especifica e valida antes de construir.
    """
    texto_ideia = str(ideia or "").strip()
    if not texto_ideia:
        raise ValueError("A ideia não pode ser vazia.")
    criterios = [str(c).strip() for c in criterios_aceitacao if str(c).strip()]
    if not criterios:
        raise ValueError("Informe ao menos um critério de aceitação.")

    equipe_validada = validar_equipe_familias_distintas(equipe)
    return {
        "ideia": texto_ideia,
        "criterios_aceitacao": criterios,
        "equipe": equipe_validada,
        "aprovado_usuario": False,
        "mensagem": _sanitizar_mensagem_usuario(
            "Especificação pronta e validada. Aguardando sua aprovação explícita para iniciar a construção."
        ),
    }


def executar_caminho_um_clique(
    *,
    especificacao: Dict[str, Any],
    aprovado_usuario: bool,
    repositorio_usuario: str,
    disparar_ciclo: Callable[[Dict[str, Any], str], Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Só dispara a construção no repositório do próprio usuário após aprovação explícita.
    Devolve o resultado final com veredito e prova, sem a palavra proibida.
    """
    if not aprovado_usuario:
        raise PermissionError("Construção bloqueada: falta aprovação explícita do usuário.")

    repo = str(repositorio_usuario or "").strip()
    if not repo:
        raise ValueError("Repositório do usuário obrigatório.")

    resultado_ciclo = disparar_ciclo(especificacao, repo)
    veredito = str(resultado_ciclo.get("veredito") or "SEM_PROVA").strip().upper()
    prova = str(resultado_ciclo.get("prova") or "").strip()

    mensagem = _sanitizar_mensagem_usuario(
        f"Projeto executado em {repo}. Veredito: {veredito}. Prova: {prova or 'ausente'}."
    )
    return {
        "ok": veredito == "PASSOU",
        "repositorio": repo,
        "veredito": veredito,
        "prova": prova,
        "mensagem": mensagem,
    }
