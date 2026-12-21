"""
Gerador de Ideias — FUSION (gazzire/fusion).
Biblioteca padrão somente. Nenhuma peça nova além das seis.

Fluxo:
1. O dono escreve a ideia do aplicativo em linguagem comum.
2. O gerador conduz a descoberta no padrão APP BUILDER v1.0, marcando cada item
   como: confirmado, inferido, pendente ou conflito.
3. Com aprovação explícita do dono (aprovado_dono=True), o gerador planta a ideia:
   cria o pacote da primeira rodada com:
   - especificação estruturada
   - critérios de aceitação executáveis por funcionalidade
   - conjunto escondido forte (recusa conjunto vazio)
   - escopo positivo de arquivos
4. O ciclo constrói, ataca, interpela e julga até o veredito com prova.
5. O dono recebe o aplicativo pronto com as instruções de uso.

Invariantes:
- Aplicativo novo nunca nasce sem especificação aprovada pelo dono.
- Toda escrita passa exclusivamente pela porta do Porteiro.
- Estado com dono único: só o juiz grava o estado oficial.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import PurePosixPath
from typing import Any, Callable, Dict, List, Optional, Sequence

STATUS_ITEM_VALIDOS = ("confirmado", "inferido", "pendente", "conflito")


def _carregar_irmao(nome: str):
    """Carrega modulo irmao de prototipo/ sob pacote, pasta ou python -I."""
    try:
        return __import__(f"prototipo.{nome}", fromlist=[nome])
    except ImportError:
        pass
    try:
        return __import__(nome)
    except ImportError:
        pass
    import importlib.util as _ilu
    import sys as _sys
    from pathlib import Path as _Path

    _spec = _ilu.spec_from_file_location(nome, _Path(__file__).resolve().parent / f"{nome}.py")
    _mod = _ilu.module_from_spec(_spec)
    _sys.modules.setdefault(nome, _mod)
    _spec.loader.exec_module(_mod)
    return _mod



def _slug_app(nome: str) -> str:
    base = "".join(ch.lower() if ch.isalnum() else "-" for ch in str(nome or "").strip())
    limpo = "-".join(parte for parte in base.split("-") if parte)
    return limpo or "app-sem-nome"


def _normalizar_caminho_relativo(caminho: str) -> str:
    limpo = str(caminho or "").replace("\\", "/").strip()
    if (
        not limpo
        or limpo.startswith("/")
        or (len(limpo) >= 2 and limpo[1] == ":")
        or ".." in PurePosixPath(limpo).parts
    ):
        raise ValueError(f"Caminho inválido no escopo positivo: {caminho!r}")
    return str(PurePosixPath(limpo))


def _item_spec(conteudo: Any, status: str) -> Dict[str, Any]:
    st = str(status or "").strip().lower()
    if st not in STATUS_ITEM_VALIDOS:
        raise ValueError(f"Status inválido no APP BUILDER v1.0: {status!r}")
    return {"valor": conteudo, "status": st}


def conduzir_descoberta_app_builder(
    *,
    nome_app: str,
    ideia_texto: str,
    funcionalidades_confirmadas: Sequence[str],
    publico_alvo: Optional[str] = None,
    duvidas_pendentes: Optional[Sequence[str]] = None,
    conflitos: Optional[Sequence[str]] = None,
    fora_do_escopo: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Traduz a ideia do dono em uma especificação APP BUILDER v1.0 completa,
    com cada item explicitamente marcado como confirmado, inferido, pendente ou conflito.
    """
    nome = str(nome_app or "").strip()
    ideia = str(ideia_texto or "").strip()
    if not nome or not ideia:
        raise ValueError("nome_app e ideia_texto são obrigatórios.")

    funcs = [str(f).strip() for f in funcionalidades_confirmadas if str(f).strip()]
    if not funcs:
        raise ValueError("Informe ao menos uma funcionalidade confirmada.")

    publico = str(publico_alvo or "").strip()
    status_publico = "confirmado" if publico else "inferido"
    if not publico:
        publico = "Usuário final que precisa executar o fluxo principal com simplicidade."

    pendentes = [str(p).strip() for p in (duvidas_pendentes or ()) if str(p).strip()]
    conflitos_lista = [str(c).strip() for c in (conflitos or ()) if str(c).strip()]
    fora = [str(x).strip() for x in (fora_do_escopo or ("Integrações externas não solicitadas",)) if str(x).strip()]

    conferencia = _carregar_irmao("descoberta_conferencia")
    registro = conferencia.RegistroDescoberta()
    registro.registrar("problema", ideia, "usuario")
    registro.registrar("usuario", publico, "usuario" if status_publico == "confirmado" else "inferencia")
    for f in funcs:
        registro.registrar(f"funcionalidade:{f}", f, "usuario")
    for c in conflitos_lista:
        registro.registrar(f"conflito:{c}", c, "usuario")
        registro.registrar(f"conflito:{c}", c + " (versao divergente)", "usuario")
    pode, pendencias_conf = registro.pode_aprovar()

    especificacao: Dict[str, Any] = {
        "padrao": "APP BUILDER v1.0",
        "nome_app": nome,
        "slug": _slug_app(nome),
        "aprovado_dono": False,
        "problema": _item_spec(ideia, "confirmado"),
        "usuario": _item_spec(publico, status_publico),
        "funcionalidades": [_item_spec(f, "confirmado") for f in funcs],
        "telas": [
            _item_spec("Tela principal com lista e ação primária", "inferido"),
            _item_spec("Tela de criação/edição com validação", "inferido"),
        ],
        "fluxo_principal": _item_spec(
            "Abrir -> Executar ação principal -> Validar critério -> Salvar estado local",
            "inferido",
        ),
        "fora_do_escopo": [_item_spec(x, "confirmado") for x in fora],
        "pendentes": [_item_spec(p, "pendente") for p in pendentes],
        "conflitos": [_item_spec(c, "conflito") for c in conflitos_lista],
        "conferencia_descoberta": {
            "pode_aprovar": pode,
            "pendencias": pendencias_conf,
        },
    }
    return especificacao


def descoberta_a_partir_de_molde(
    *,
    molde_id: str,
    nome_app: str,
    ideia_texto: str,
    campos_extras: Optional[Sequence[str]] = None,
    publico_alvo: Optional[str] = None,
    duvidas_pendentes: Optional[Sequence[str]] = None,
    conflitos: Optional[Sequence[str]] = None,
    fora_do_escopo: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Ponto de partida da descoberta: adapta um molde ao pedido do dono e
    devolve a especificacao APP BUILDER v1.0 enriquecida com as telas, o
    modelo de dados e o conjunto escondido do molde. Sai sem aprovacao:
    aplicativo novo nunca nasce sem especificacao aprovada pelo dono.
    """
    moldes = _carregar_irmao("moldes_app")
    adaptado = moldes.adaptar_molde_para_ideia(
        molde_id=molde_id,
        nome_app=nome_app,
        ideia_dono=ideia_texto,
        campos_extras=campos_extras,
    )
    funcionalidades = [c["criterio"] for c in adaptado["criterios_aceitacao"]]
    especificacao = conduzir_descoberta_app_builder(
        nome_app=nome_app,
        ideia_texto=ideia_texto,
        funcionalidades_confirmadas=funcionalidades,
        publico_alvo=publico_alvo,
        duvidas_pendentes=duvidas_pendentes,
        conflitos=conflitos,
        fora_do_escopo=fora_do_escopo,
    )
    especificacao["molde_origem"] = adaptado["molde_origem"]
    especificacao["telas"] = [_item_spec(t, "inferido") for t in adaptado["telas"]]
    especificacao["modelo_dados"] = adaptado["modelo_dados"]
    especificacao["conjunto_escondido_sugerido"] = adaptado["conjunto_escondido"]
    return especificacao


def gerar_criterios_aceitacao(especificacao: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Gera critérios de aceitação executáveis para cada funcionalidade confirmada."""
    criterios: List[Dict[str, Any]] = []
    for idx, item in enumerate(especificacao.get("funcionalidades", []), start=1):
        desc = str(item.get("valor") or "").strip()
        if not desc:
            continue
        criterios.append(
            {
                "id": f"CA-{idx:02d}",
                "funcionalidade": desc,
                "criterio": f"Executar '{desc}' deve concluir sem erro e produzir estado verificável.",
                "executavel": True,
                "status_spec": item.get("status", "confirmado"),
            }
        )
    return criterios


def plantar_ideia_app(
    *,
    especificacao: Dict[str, Any],
    aprovado_dono: bool,
    escopo_positivo: Sequence[str],
    conjunto_escondido: Sequence[Dict[str, Any]],
    gravar_porteiro: Callable[[str, str], Any],
    pasta_base: str = "ideias",
) -> Dict[str, Any]:
    """
    Planta o pacote da primeira rodada para construção pela FUSION.
    Recusa fechada se:
    - aprovado_dono != True (aplicativo novo nunca nasce sem especificação aprovada);
    - escopo_positivo vazio ou com caminho inválido;
    - conjunto_escondido vazio;
    - callback gravar_porteiro ausente.
    """
    if not aprovado_dono:
        raise PermissionError(
            "Recusa fechada: aplicativo novo nunca nasce sem especificação aprovada pelo dono."
        )
    if not callable(gravar_porteiro):
        raise PermissionError("Escrita da ideia exige a porta do Porteiro.")

    escopo_limpo = sorted({_normalizar_caminho_relativo(c) for c in escopo_positivo if str(c).strip()})
    if not escopo_limpo:
        raise ValueError("Escopo positivo não pode ser vazio.")

    escondidos = list(conjunto_escondido or [])
    if not escondidos:
        raise ValueError("Conjunto escondido não pode ser vazio.")

    conferencia = _carregar_irmao("descoberta_conferencia")
    registro = conferencia.RegistroDescoberta()
    for c in especificacao.get("conflitos") or []:
        valor = c.get("valor") if isinstance(c, dict) else str(c)
        registro.registrar(f"conflito:{valor}", valor, "usuario")
        registro.registrar(f"conflito:{valor}", str(valor) + " (versao divergente)", "usuario")
    pode, pendencias_conf = registro.pode_aprovar()
    if not pode:
        raise ValueError(
            "Especificação com conflito sem resolução não nasce: "
            + ", ".join(pendencias_conf))

    spec_aprovada = dict(especificacao)
    spec_aprovada["aprovado_dono"] = True
    criterios = gerar_criterios_aceitacao(spec_aprovada)
    if not criterios:
        raise ValueError("Especificação sem critérios de aceitação executáveis.")

    forte_mod = _carregar_irmao("conjunto_forte")
    ids_criterios = [c["id"] for c in criterios]
    casos = []
    for i, caso in enumerate(escondidos):
        caso = dict(caso)
        caso.setdefault("id", f"HE-{i + 1:02d}")
        if caso.get("criterio") not in ids_criterios:
            caso["criterio"] = ids_criterios[i % len(ids_criterios)]
        casos.append(caso)
    cobertos = {c["criterio"] for c in casos}
    for cid in ids_criterios:
        if cid not in cobertos:
            casos.append({"id": f"HE-{cid}", "criterio": cid,
                          "origem": "especificacao_aprovada"})
    conjunto_forte, motivos_forte = forte_mod.nascer_conjunto(casos, ids_criterios)
    if conjunto_forte is None:
        raise ValueError(
            "Conjunto escondido fraco não nasce: " + ", ".join(motivos_forte))
    escondidos = conjunto_forte["casos"]

    slug = str(spec_aprovada.get("slug") or _slug_app(spec_aprovada.get("nome_app", "app")))
    digest = hashlib.sha256(
        json.dumps(spec_aprovada, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:12]

    pacote = {
        "pacote_id": f"ideia-{slug}-{digest}",
        "rodada": 1,
        "slug": slug,
        "especificacao": spec_aprovada,
        "criterios_aceitacao": criterios,
        "conjunto_escondido": escondidos,
        "escopo_positivo": escopo_limpo,
        "instrucoes_uso": [
            f"1. Abra o diretório do aplicativo '{spec_aprovada.get('nome_app')}'.",
            "2. Execute os testes de aceitação (CA-01 em diante) para validar as funcionalidades.",
            "3. Consulte o veredito e a prova emitidos pelo juiz ao final do ciclo.",
        ],
    }

    caminho_pacote = f"{pasta_base.strip('/')}/{slug}/pacote-rodada-001.json"
    conteudo = json.dumps(pacote, ensure_ascii=False, indent=2) + "\n"
    json.loads(conteudo)
    gravar_porteiro(caminho_pacote, conteudo)
    return {
        "ok": True,
        "caminho_pacote": caminho_pacote,
        "pacote": pacote,
    }


def executar_ciclo_ideia_ensaio(
    *,
    pacote: Dict[str, Any],
    construir: Callable[[Dict[str, Any]], Dict[str, Any]],
    atacar: Callable[[Dict[str, Any], Dict[str, Any]], List[str]],
    interpelar: Callable[[Dict[str, Any], List[str]], Dict[str, Any]],
    julgar: Callable[[Dict[str, Any], Dict[str, Any], List[str], Dict[str, Any]], Dict[str, Any]],
    gravar_porteiro: Callable[[str, str], Any],
    custo_medido: Optional[Dict[str, Any]] = None,
    pendencias_sem_prova: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Executa o ciclo completo da ideia em ensaio:
    construir -> atacar -> interpelar -> julgar -> devolver aplicativo pronto com instruções.
    """
    if not callable(gravar_porteiro):
        raise PermissionError("Escrita do resultado do ciclo exige a porta do Porteiro.")

    artefato = construir(pacote) or {}
    achados_ataque = list(atacar(pacote, artefato) or [])
    resposta_interpelacao = interpelar(pacote, achados_ataque) or {}
    veredito_juiz = julgar(pacote, artefato, achados_ataque, resposta_interpelacao) or {}

    veredito = str(veredito_juiz.get("veredito") or "SEM_PROVA").strip().upper()
    if veredito not in ("PASSOU", "FALHOU", "SEM_PROVA"):
        veredito = "SEM_PROVA"

    slug = str(pacote.get("slug") or "app")
    resultado = {
        "pacote_id": pacote.get("pacote_id"),
        "slug": slug,
        "veredito": veredito,
        "prova": str(veredito_juiz.get("prova") or ""),
        "achados_ataque": achados_ataque,
        "interpelacao": resposta_interpelacao,
        "instrucoes_uso": list(pacote.get("instrucoes_uso") or []),
    }

    entrega = None
    if veredito == "PASSOU":
        modulo_entrega = _carregar_irmao("entrega_app_pronto")
        spec = pacote.get("especificacao") or {}
        provas = [resultado["prova"]] if resultado["prova"] else [
            f"{c['id']} aprovado" for c in pacote.get("criterios_aceitacao", [])
        ]
        empacotada = modulo_entrega.empacotar_entrega_app(
            nome_app=str(spec.get("nome_app") or slug),
            slug=slug,
            veredito=veredito,
            resumo_construido=[c["funcionalidade"] for c in pacote.get("criterios_aceitacao", [])],
            provas=provas,
            custo_medido=dict(custo_medido or {}),
            instrucoes_uso=resultado["instrucoes_uso"],
            pendencias_sem_prova=pendencias_sem_prova,
            gravar_porteiro=gravar_porteiro,
        )
        entrega = empacotada["entrega"]
    resultado["entrega"] = entrega

    caminho_veredito = f"ideias/{slug}/veredito-rodada-001.json"
    payload = json.dumps(resultado, ensure_ascii=False, indent=2) + "\n"
    json.loads(payload)
    gravar_porteiro(caminho_veredito, payload)
    return resultado


def analisar_app_existente(
    *,
    nome_app: str,
    raiz_app: Any,
    atacar: Callable[[Dict[str, Any], Dict[str, Any]], List[Dict[str, Any]]],
    interpelar: Callable[[Dict[str, Any], Dict[str, Any], List[Dict[str, Any]]], List[Dict[str, Any]]],
    julgar_sentinela: Callable[[Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]]], Dict[str, Any]],
    custo_medido: Dict[str, Any],
    gravar_porteiro: Callable[[str, str], Any],
) -> Dict[str, Any]:
    """
    Modo de análise do gerador de ideias: lê um aplicativo já desenvolvido
    sem escrever nele, ataca com provas executáveis, interpela, julga com a
    Sentinela e grava o relatório de análise pelo Porteiro.
    """
    modulo = _carregar_irmao("analisador_app_existente")
    return modulo.executar_analise_app_existente(
        nome_app=nome_app,
        raiz_app=raiz_app,
        atacar=atacar,
        interpelar=interpelar,
        julgar_sentinela=julgar_sentinela,
        custo_medido=custo_medido,
        gravar_porteiro=gravar_porteiro,
    )


def aprovar_correcao_e_plantar(
    *,
    relatorio_analise: Dict[str, Any],
    problemas_aprovados_ids: Sequence[str],
    aprovado_dono: bool,
    gravar_porteiro: Callable[[str, str], Any],
) -> Dict[str, Any]:
    """
    Correção de análise só com aprovação explícita do dono: grava o pacote
    da rodada de correção pelo Porteiro e planta a ideia de correção com a
    especificação atualizada a partir dos problemas aprovados.
    """
    modulo = _carregar_irmao("analisador_app_existente")
    rodada = modulo.aprovar_correcao_para_rodada(
        relatorio_analise=relatorio_analise,
        problemas_aprovados_ids=problemas_aprovados_ids,
        aprovado_dono=aprovado_dono,
        gravar_porteiro=gravar_porteiro,
    )
    problemas = rodada["pacote"]["problemas_aprovados"]
    funcionalidades = [
        {
            "valor": f"Corrigir {p['id']}: {p['titulo']}. {p['correcao_proposta'] or 'Eliminar o problema provado.'}",
            "status": "confirmado",
            "prova_origem": p["prova"],
            "arquivo": p["arquivo"],
        }
        for p in problemas
    ] + [
        {"valor": "Correção provada pelo teste que reproduz cada problema",
         "status": "confirmado", "prova_origem": "criterio_de_correcao", "arquivo": ""},
        {"valor": "Sem regressão: a suíte existente continua verde",
         "status": "confirmado", "prova_origem": "criterio_de_correcao", "arquivo": ""},
    ]
    escopo = sorted({p["arquivo"] for p in problemas if p["arquivo"]}) or ["app.py"]
    conjunto_escondido = [
        {"id": f"HE-{i:02d}", "prova_origem": p["prova"], "problema": p["id"]}
        for i, p in enumerate(problemas, start=1)
    ]
    especificacao = {
        "nome_app": relatorio_analise.get("nome_app") or rodada["pacote"]["slug"],
        "slug": rodada["pacote"]["slug"],
        "origem": "analise_de_app_existente",
        "digest_origem": relatorio_analise.get("digest_snapshot"),
        "funcionalidades": funcionalidades,
    }
    plantio = plantar_ideia_app(
        especificacao=especificacao,
        aprovado_dono=aprovado_dono,
        escopo_positivo=escopo,
        conjunto_escondido=conjunto_escondido,
        gravar_porteiro=gravar_porteiro,
    )
    return {"rodada_correcao": rodada, "plantio": plantio}


def conduzir_ideia_com_motor(
    *,
    especificacao: Dict[str, Any],
    aprovado_dono: bool,
    escopo_positivo: Sequence[str],
    conjunto_escondido: Sequence[Dict[str, Any]],
    construir: Callable[[Dict[str, Any]], Dict[str, Any]],
    atacar: Callable[[Dict[str, Any], Dict[str, Any]], List[str]],
    interpelar: Callable[[Dict[str, Any], List[str]], Dict[str, Any]],
    julgar: Callable[[Dict[str, Any], Dict[str, Any], List[str], Dict[str, Any]], Dict[str, Any]],
    gravar_porteiro: Callable[[str, str], Any],
    custo_medido: Optional[Dict[str, Any]] = None,
    pendencias_sem_prova: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """
    Condução completa da ideia pelo motor do Muse, a peça central:
    descoberta -> especificacao -> aprovacao -> plantio -> acompanhamento
    -> veredito -> entrega. O motor conduz os estados e emite só as duas
    notificações ao dono (início e fim); o gerador planta a ideia aprovada
    com plantar_ideia_app; o ciclo em ensaio constrói, ataca, interpela e
    julga; a entrega sai do motor com o veredito e a prova, e só sai com
    veredito PASSOU e prova não vazia. Sem aprovação do dono, o plantio é
    recusado pelo motor antes de qualquer pacote ser gravado.
    """
    motor_mod = _carregar_irmao("motor_conducao_muse")
    nome_app = str(especificacao.get("nome_app") or "Aplicativo")
    slug = str(especificacao.get("slug") or _slug_app(nome_app))
    motor = motor_mod.MotorConducaoMuse(
        ideia_id=f"ideia-{slug}",
        titulo_app=nome_app,
        gravar_porteiro=gravar_porteiro,
    )
    motor.registrar_especificacao(especificacao)
    motor.solicitar_aprovacao()
    motor.registrar_aprovacao_dono(bool(aprovado_dono))
    if not aprovado_dono:
        # Recusa fechada do motor: nenhum pacote é plantado sem aprovação.
        motor.plantar_no_ciclo({})

    plantio = plantar_ideia_app(
        especificacao=especificacao,
        aprovado_dono=aprovado_dono,
        escopo_positivo=escopo_positivo,
        conjunto_escondido=conjunto_escondido,
        gravar_porteiro=gravar_porteiro,
    )
    pacote = plantio["pacote"]
    motor.plantar_no_ciclo(pacote)
    motor.iniciar_acompanhamento()
    motor.registrar_evento_ciclo("construcao_iniciada")
    resultado = executar_ciclo_ideia_ensaio(
        pacote=pacote,
        construir=construir,
        atacar=atacar,
        interpelar=interpelar,
        julgar=julgar,
        gravar_porteiro=gravar_porteiro,
        custo_medido=custo_medido,
        pendencias_sem_prova=pendencias_sem_prova,
    )
    motor.registrar_evento_ciclo("julgamento_fechado")
    motor.registrar_veredito(
        veredito=resultado["veredito"],
        prova=resultado["prova"],
        custo_medido=dict(custo_medido or {}),
        sem_prova=pendencias_sem_prova,
    )
    entrega_motor = None
    portoes_segurou = None
    if resultado["veredito"] == "PASSOU" and resultado["prova"]:
        try:
            entrega_motor = motor.entregar_ao_dono(
                instrucoes_uso=resultado["instrucoes_uso"]
            )
        except ValueError as exc:
            # Portão segurou a entrega: a condução para no veredito,
            # sem notificação de fim, com o motivo nomeado.
            portoes_segurou = str(exc)
    return {
        "motor": motor,
        "estado_motor": motor.estado,
        "plantio": plantio,
        "resultado_ciclo": resultado,
        "entrega_motor": entrega_motor,
        "portoes": motor.portoes_veredito,
        "portoes_segurou": portoes_segurou,
        "notificacoes_dono": list(motor.notificacoes_dono),
    }
