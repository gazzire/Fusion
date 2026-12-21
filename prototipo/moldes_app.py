"""
Moldes de Aplicativo do Gerador de Ideias — FUSION (gazzire/fusion).
Biblioteca padrão somente. Nenhuma peça nova além das seis.

Seis moldes incluídos:
1. lista_cadastro        — Lista com cadastro
2. formulario_validacao  — Formulário com validação
3. painel_indicadores    — Painel com indicadores
4. agenda_lembretes      — Agenda com lembretes
5. catalogo_busca        — Catálogo com busca
6. atendimento_faq       — Atendimento com perguntas frequentes

Invariantes:
- Cada molde traz telas, modelo de dados, critérios de aceitação executáveis
  e conjunto escondido forte.
- O gerador adapta o molde ao pedido do dono, mas aplicativo novo nunca nasce
  sem especificação aprovada pelo dono.
- Toda escrita passa exclusivamente pela porta do Porteiro.
"""
from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional, Sequence

MOLDES_APP: Dict[str, Dict[str, Any]] = {
    "lista_cadastro": {
        "id": "lista_cadastro",
        "nome": "Lista com cadastro",
        "telas": ["Lista principal com busca", "Formulário de novo item", "Edição e remoção"],
        "modelo_dados": {"Item": ["id", "titulo", "descricao", "status", "criado_em"]},
        "criterios_aceitacao": [
            {"id": "CA-01", "criterio": "Criar item válido e listar imediatamente."},
            {"id": "CA-02", "criterio": "Editar item existente preservando o id."},
            {"id": "CA-03", "criterio": "Remover item e confirmar ausência na lista."},
        ],
        "conjunto_escondido": [
            {"nome": "titulo_vazio_recusado", "esperado": "ValueError"},
            {"nome": "remocao_id_inexistente", "esperado": "KeyError"},
        ],
    },
    "formulario_validacao": {
        "id": "formulario_validacao",
        "nome": "Formulário com validação",
        "telas": ["Formulário guiado", "Resumo antes do envio", "Confirmação"],
        "modelo_dados": {"Submissao": ["id", "campos", "erros_validacao", "enviado_em"]},
        "criterios_aceitacao": [
            {"id": "CA-01", "criterio": "Recusar envio com campo obrigatório vazio."},
            {"id": "CA-02", "criterio": "Exibir erro claro por campo inválido."},
            {"id": "CA-03", "criterio": "Gravar submissão válida com recibo."},
        ],
        "conjunto_escondido": [
            {"nome": "email_malformado_recusado", "esperado": "ValueError"},
            {"nome": "campos_extras_ignorados", "esperado": "OK"},
        ],
    },
    "painel_indicadores": {
        "id": "painel_indicadores",
        "nome": "Painel com indicadores",
        "telas": ["Visão geral com KPIs", "Detalhe por período", "Filtro de categoria"],
        "modelo_dados": {"Metrica": ["id", "nome", "valor", "unidade", "periodo"]},
        "criterios_aceitacao": [
            {"id": "CA-01", "criterio": "Calcular e exibir totais e médias corretos."},
            {"id": "CA-02", "criterio": "Filtrar indicadores por período sem erro."},
            {"id": "CA-03", "criterio": "Tratar base vazia sem divisão por zero."},
        ],
        "conjunto_escondido": [
            {"nome": "base_vazia_sem_erro", "esperado": "OK"},
            {"nome": "valor_nan_recusado", "esperado": "ValueError"},
        ],
    },
    "agenda_lembretes": {
        "id": "agenda_lembretes",
        "nome": "Agenda com lembretes",
        "telas": ["Calendário / lista do dia", "Novo compromisso", "Lembretes pendentes"],
        "modelo_dados": {"Compromisso": ["id", "titulo", "inicio_iso", "lembrete_min", "concluido"]},
        "criterios_aceitacao": [
            {"id": "CA-01", "criterio": "Agendar compromisso com data e hora válidas."},
            {"id": "CA-02", "criterio": "Listar lembretes próximos em ordem cronológica."},
            {"id": "CA-03", "criterio": "Marcar compromisso como concluído."},
        ],
        "conjunto_escondido": [
            {"nome": "data_invalida_recusada", "esperado": "ValueError"},
            {"nome": "ordenacao_cronologica", "esperado": "OK"},
        ],
    },
    "catalogo_busca": {
        "id": "catalogo_busca",
        "nome": "Catálogo com busca",
        "telas": ["Grade/lista de itens", "Busca e filtros", "Detalhe do produto"],
        "modelo_dados": {"Produto": ["id", "nome", "categoria", "preco", "disponivel"]},
        "criterios_aceitacao": [
            {"id": "CA-01", "criterio": "Buscar item por texto ignorando maiúsculas."},
            {"id": "CA-02", "criterio": "Filtrar por categoria e disponibilidade."},
            {"id": "CA-03", "criterio": "Exibir detalhe completo ao selecionar item."},
        ],
        "conjunto_escondido": [
            {"nome": "busca_sem_resultados_lista_vazia", "esperado": "OK"},
            {"nome": "preco_negativo_recusado", "esperado": "ValueError"},
        ],
    },
    "atendimento_faq": {
        "id": "atendimento_faq",
        "nome": "Atendimento com perguntas frequentes",
        "telas": ["Busca de perguntas frequentes", "Resposta com passo a passo", "Abrir chamado"],
        "modelo_dados": {
            "Pergunta": ["id", "pergunta", "resposta", "tags"],
            "Chamado": ["id", "assunto", "descricao", "status"],
        },
        "criterios_aceitacao": [
            {"id": "CA-01", "criterio": "Encontrar resposta relevante por palavra-chave."},
            {"id": "CA-02", "criterio": "Registrar chamado quando FAQ não resolver."},
            {"id": "CA-03", "criterio": "Listar chamados abertos com status claro."},
        ],
        "conjunto_escondido": [
            {"nome": "chamado_sem_descricao_recusado", "esperado": "ValueError"},
            {"nome": "pergunta_inexistente_sugere_chamado", "esperado": "OK"},
        ],
    },
}


def listar_moldes() -> List[str]:
    return sorted(MOLDES_APP.keys())


def adaptar_molde_para_ideia(
    *,
    molde_id: str,
    nome_app: str,
    ideia_dono: str,
    campos_extras: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Usa um molde como ponto de partida da descoberta e adapta ao pedido do dono.
    Sai com aprovado_dono=False (nunca nasce sem aprovação explícita).
    """
    if molde_id not in MOLDES_APP:
        raise KeyError(f"Molde desconhecido: {molde_id!r}. Disponíveis: {', '.join(listar_moldes())}")

    nome = str(nome_app or "").strip()
    ideia = str(ideia_dono or "").strip()
    if not nome or not ideia:
        raise ValueError("nome_app e ideia_dono são obrigatórios.")

    base = MOLDES_APP[molde_id]
    modelo = {k: list(v) for k, v in base["modelo_dados"].items()}
    if campos_extras:
        primeira_entidade = next(iter(modelo.keys()))
        for campo in campos_extras:
            c = str(campo).strip()
            if c and c not in modelo[primeira_entidade]:
                modelo[primeira_entidade].append(c)

    return {
        "molde_origem": molde_id,
        "nome_app": nome,
        "ideia_dono": ideia,
        "aprovado_dono": False,
        "telas": list(base["telas"]),
        "modelo_dados": modelo,
        "criterios_aceitacao": [dict(c) for c in base["criterios_aceitacao"]],
        "conjunto_escondido": [dict(e) for e in base["conjunto_escondido"]],
    }


def plantar_app_de_molde(
    *,
    especificacao: Dict[str, Any],
    aprovado_dono: bool,
    gravar_porteiro: Callable[[str, str], Any],
    pasta_base: str = "ideias_moldes",
) -> Dict[str, Any]:
    """
    Planta o pacote da primeira rodada a partir de um molde adaptado.
    Exige aprovação explícita do dono e escrita pelo Porteiro.
    """
    if not aprovado_dono:
        raise PermissionError(
            "Recusa fechada: aplicativo baseado em molde nunca nasce sem especificação aprovada."
        )
    if not callable(gravar_porteiro):
        raise PermissionError("Escrita do pacote do molde exige a porta do Porteiro.")

    pacote = dict(especificacao)
    pacote["aprovado_dono"] = True
    slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in str(pacote.get("nome_app", "app"))).strip("-")
    caminho = f"{pasta_base.strip('/')}/{pacote['molde_origem']}/{slug}/pacote-001.json"

    payload = json.dumps(pacote, ensure_ascii=False, indent=2) + "\n"
    json.loads(payload)
    gravar_porteiro(caminho, payload)
    return {
        "ok": True,
        "caminho": caminho,
        "pacote": pacote,
    }
