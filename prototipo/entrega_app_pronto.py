"""
Entrega do Aplicativo Pronto ao Dono — FUSION (gazzire/fusion).
Biblioteca padrão somente. Nenhuma peça nova além das seis.

Invariantes:
- Só empacota entrega aprovada quando veredito == 'PASSOU' (nunca pronto sem prova).
- Traz instruções de uso em linguagem comum, resumo do que foi construído com provas,
  custo medido da construção, lista explícita do que ficou sem prova e caminho para
  pedir mudanças (nova rodada com especificação atualizada e aprovação do dono).
- Toda escrita passa exclusivamente pela porta do Porteiro.
- A palavra proibida ('cartão' / 'cartao') nunca aparece nas mensagens ao usuário.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Callable, Dict, List, Optional, Sequence


def _sanitizar_texto_usuario(texto: str) -> str:
    proibidas = ("cartão", "cartao", "Cartão", "Cartao", "CARTÃO", "CARTAO")
    limpo = str(texto or "")
    for termo in proibidas:
        limpo = limpo.replace(termo, "intervenção manual")
    return limpo


def empacotar_entrega_app(
    *,
    nome_app: str,
    slug: str,
    veredito: str,
    resumo_construido: Sequence[str],
    provas: Sequence[str],
    custo_medido: Dict[str, Any],
    instrucoes_uso: Sequence[str],
    pendencias_sem_prova: Optional[Sequence[str]] = None,
    gravar_porteiro: Callable[[str, str], Any],
    pasta_entregas: str = "entregas",
) -> Dict[str, Any]:
    """
    Empacota a entrega ao dono após o fechamento do veredito.
    Recusa fechada se:
    - veredito != 'PASSOU' (nunca declara pronto sem prova);
    - provas vazias;
    - gravar_porteiro ausente.
    """
    if not callable(gravar_porteiro):
        raise PermissionError("Escrita da entrega exige a porta do Porteiro.")

    ver = str(veredito or "SEM_PROVA").strip().upper()
    if ver != "PASSOU":
        raise ValueError(
            f"Recusa fechada: não é permitido empacotar como pronto com veredito={ver!r}."
        )

    lista_provas = [_sanitizar_texto_usuario(p).strip() for p in provas if str(p).strip()]
    if not lista_provas:
        raise ValueError("Recusa fechada: entrega exige ao menos uma prova registrada.")

    nome_limpo = _sanitizar_texto_usuario(nome_app).strip()
    slug_limpo = str(slug or "").strip() or "app"
    resumo_limpo = [_sanitizar_texto_usuario(r).strip() for r in resumo_construido if str(r).strip()]
    instrucoes_limpas = [_sanitizar_texto_usuario(i).strip() for i in instrucoes_uso if str(i).strip()]
    sem_prova_limpas = [_sanitizar_texto_usuario(s).strip() for s in (pendencias_sem_prova or ()) if str(s).strip()]

    custo_formatado = {
        "total_fichas": custo_medido.get("total_fichas"),
        "total_custo_usd": custo_medido.get("total_custo_usd"),
        "medicao_completa": bool(custo_medido.get("medicao_completa", False)),
    }

    mensagem_dono = _sanitizar_texto_usuario(
        f"Aplicativo '{nome_limpo}' pronto e aprovado com prova."
        + (
            f" Itens ainda sem prova: {len(sem_prova_limpas)}."
            if sem_prova_limpas
            else " Todos os itens declarados têm prova registrada."
        )
    )

    pacote_entrega: Dict[str, Any] = {
        "nome_app": nome_limpo,
        "slug": slug_limpo,
        "veredito": "PASSOU",
        "estado_entrega": "PRONTO_COM_PROVA",
        "mensagem_dono": mensagem_dono,
        "instrucoes_uso": instrucoes_limpas,
        "resumo_construido": resumo_limpo,
        "provas": lista_provas,
        "custo_medido": custo_formatado,
        "sem_prova": sem_prova_limpas,
        "caminho_mudancas": {
            "como_pedir": "Envie a mudança desejada em linguagem comum para abrir uma nova rodada.",
            "exige_spec_atualizada": True,
            "exige_aprovacao_dono": True,
        },
    }

    caminho_saida = f"{pasta_entregas.strip('/')}/{slug_limpo}/entrega-v1.json"
    conteudo = json.dumps(pacote_entrega, ensure_ascii=False, indent=2) + "\n"
    json.loads(conteudo)
    gravar_porteiro(caminho_saida, conteudo)

    return {
        "ok": True,
        "caminho_entrega": caminho_saida,
        "entrega": pacote_entrega,
    }


def abrir_pedido_mudanca(
    *,
    entrega_atual: Dict[str, Any],
    pedido_dono: str,
    rodada_anterior: int,
    aprovacao_dono: bool,
    gravar_porteiro: Callable[[str, str], Any],
    pasta_entregas: str = "entregas",
) -> Dict[str, Any]:
    """
    Transforma um pedido de mudança do dono em uma nova rodada com especificação
    atualizada e trava de aprovação explícita.
    """
    if not callable(gravar_porteiro):
        raise PermissionError("Escrita do pedido de mudança exige a porta do Porteiro.")
    if not aprovacao_dono:
        raise PermissionError(
            "Recusa fechada: nova rodada de mudança exige aprovação explícita do dono."
        )

    texto_pedido = _sanitizar_texto_usuario(pedido_dono).strip()
    if not texto_pedido:
        raise ValueError("Descrição da mudança não pode ser vazia.")

    slug_limpo = str(entrega_atual.get("slug") or "app").strip()
    nova_rodada = int(rodada_anterior) + 1
    digest = hashlib.sha256(f"{slug_limpo}:{nova_rodada}:{texto_pedido}".encode("utf-8")).hexdigest()[:10]

    solicitacao = {
        "mudanca_id": f"mudanca-{slug_limpo}-r{nova_rodada:03d}-{digest}",
        "slug": slug_limpo,
        "rodada_nova": nova_rodada,
        "pedido_dono": texto_pedido,
        "especificacao_atualizada": True,
        "aprovado_dono": True,
        "mensagem_dono": _sanitizar_texto_usuario(
            f"Mudança registrada para a rodada {nova_rodada} com especificação atualizada."
        ),
    }

    caminho = f"{pasta_entregas.strip('/')}/{slug_limpo}/mudanca-rodada-{nova_rodada:03d}.json"
    conteudo = json.dumps(solicitacao, ensure_ascii=False, indent=2) + "\n"
    json.loads(conteudo)
    gravar_porteiro(caminho, conteudo)
    return {
        "ok": True,
        "caminho_mudanca": caminho,
        "solicitacao": solicitacao,
    }
