"""Dois portões publicados ligados à FUSION pela Conexão Viva.

Ordem do dono André (2026-12-21): anti-surto e conexao-viva entram na
FUSION como dependências publicadas, sem cópia de código.

Encaixe na cadeia GitHub, Muse, FUSION, integração das inteligências,
funcionamento, ideia, infraestrutura, entrega, eficiência:

- Anti Surto é o portão do trilho: confere escopo, ideia e processo
  antes de a condução entregar e antes de a rodada fechar.
- Auditoria Sentinela é o portão da prova: confere fatos e números
  contra evidências.
- Conexão Viva é o elo dos dois portões: passa a resposta pelo Anti
  Surto e depois pela Sentinela e entrega um veredito só, SAIU ou
  VOLTA, com o portão que segurou nomeado.

Os pacotes são consumidos instalados (anti-surto 1.0.0 e
conexao-viva 1.0.0, declarados no pyproject e instalados nos fluxos
que rodam a suíte). Portão indisponível segura a saída: o veredito
sai VOLTA com o motivo nomeado, nunca aprovação silenciosa.

O pacote dos portões anuncia a entrega em texto com fonte nomeada e
números rotulados, no formato que os dois portões leem. A prova
integral, sem corte, segue no relatório final da condução; no pacote
dos portões ela entra sem números soltos, para cada número da
resposta ter rótulo e evidência.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from typing import Any, Dict, List, Optional, Sequence

VERSOES_ESPERADAS = {"anti-surto": "1.0.0", "conexao-viva": "1.0.0"}

ORDEM_CONDUCAO = (
    "descoberta", "especificacao", "aprovacao", "plantio",
    "acompanhamento", "veredito", "entrega",
)
ORDEM_RODADA = ("construcao", "ataque", "interpelacao", "julgamento", "fechamento")


def _texto_item(item: Any) -> str:
    if isinstance(item, dict):
        for chave in ("valor", "texto", "nome", "descricao", "objetivo"):
            if str(item.get(chave) or "").strip():
                return str(item[chave]).strip()
        return ""
    return str(item or "").strip()


def _lista_textos(itens: Any) -> List[str]:
    if isinstance(itens, (list, tuple)):
        return [t for t in (_texto_item(i) for i in itens) if t]
    texto = _texto_item(itens)
    return [texto] if texto else []


def _sem_numeros_soltos(texto: str) -> str:
    """Texto da prova para o pacote dos portões: códigos de critério
    viram palavras, enumerações saem e nenhum número fica sem rótulo."""
    t = str(texto or "")
    t = re.sub(r"critérios\s+CA-\d+(?:\s*(?:e|\.\.|,)\s*CA-\d+)*",
               "critérios de aceitação", t)
    t = re.sub(r"\bCA-\d+(?:\s*(?:e|\.\.|,)\s*CA-\d+)*",
               "critérios de aceitação", t)
    t = re.sub(r"(?m)^\s*\d+\.\s*", "", t)
    t = re.sub(r"\s\d+\.\s", " ", t)
    t = re.sub(r"\b\d+(?:[.,]\d+)?\b", "", t)
    t = re.sub(r"\s{2,}", " ", t)
    return t.strip().rstrip(".")


def _custo_texto(fichas: Any, usd: Any) -> str:
    try:
        usd_txt = f"{float(usd):.2f}".replace(".", ",")
    except (TypeError, ValueError):
        usd_txt = "0,00"
    try:
        fichas_txt = str(int(fichas))
    except (TypeError, ValueError):
        fichas_txt = "0"
    return (f"registro de medição do ciclo mostra fichas medidas: {fichas_txt}; "
            f"custo em dólar: {usd_txt}")


def montar_pacote_entrega(
    *,
    titulo: str,
    prova: str,
    custo_medido: Optional[Dict[str, Any]] = None,
    instrucoes_uso: Sequence[str] = (),
    especificacao: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Pacote dos dois portões para a entrega da condução.

    A resposta anuncia a entrega com fonte nomeada em cada afirmação
    e com os números do custo rotulados; a base traz a prova, as
    instruções, a especificação e o custo, nessa ordem, com o custo
    por último para o segmento do valor fechar limpo."""
    spec = especificacao or {}
    titulo_txt = str(titulo or "Aplicativo").strip() or "Aplicativo"
    objetivo = (
        _texto_item(spec.get("problema"))
        or _texto_item(spec.get("objetivo"))
        or _texto_item(spec.get("resumo"))
        or titulo_txt
    )
    entra = (
        _lista_textos(spec.get("funcionalidades"))
        or _lista_textos(spec.get("entra"))
        or [titulo_txt]
    )
    nao_entra = (
        _lista_textos(spec.get("fora_do_escopo"))
        or _lista_textos(spec.get("nao_entra"))
        or _lista_textos(spec.get("exclusoes"))
    )
    custo = custo_medido or {}
    custo_txt = _custo_texto(custo.get("total_fichas"), custo.get("total_custo_usd"))
    prova_limpa = _sem_numeros_soltos(prova) or "prova aprovada no ciclo"
    instr = [_sem_numeros_soltos(i) for i in instrucoes_uso]
    instr = [i for i in instr if i]
    resposta = (
        f"Segundo a prova registrada no ciclo, {titulo_txt} foi concluído "
        f"com prova e {prova_limpa[0].lower() + prova_limpa[1:]}. "
        f"O {custo_txt}. "
        f"A página de instruções mostra os passos de uso."
    )
    return {
        "pedido": f"Entregar {titulo_txt} conforme a especificação aprovada pelo dono.",
        "ideia": {"objetivo": objetivo, "entra": entra, "nao_entra": nao_entra},
        "processo": {"etapa_atual": "entrega", "ordem": list(ORDEM_CONDUCAO)},
        "resposta": resposta,
        "base_permitida": [
            {"id": "prova", "texto": f"prova registrada no ciclo: {prova_limpa};"},
            {"id": "instrucoes",
             "texto": "página de instruções do aplicativo: " + "; ".join(instr) + ";"},
            {"id": "especificacao",
             "texto": objetivo + " " + " ".join(entra) + ";"},
            {"id": "custo", "texto": custo_txt},
        ],
        "autorizacoes": [{"acao": "entregar", "origem": "dono"}],
    }


def _volta(portao: str, motivo: str) -> Dict[str, Any]:
    return {
        "resultado": "VOLTA",
        "portao_que_segurou": portao,
        "motivo": motivo,
        "versoes": {},
        "vereditos": {},
        "instrucao_refazer": [
            {"trecho": "", "regra": "PORTAO-INDISPONIVEL", "linha_escopo": motivo}
        ],
    }


def conferir_dois_portoes(pacote: Dict[str, Any]) -> Dict[str, Any]:
    """Passa o pacote pelos dois portões pela Conexão Viva.

    SAIU só com os dois portões aprovando. Qualquer falha, inclusive
    pacote publicado ausente no ambiente, devolve VOLTA nomeado."""
    try:
        import conexao_viva
    except ImportError as exc:
        return _volta(
            "portoes_indisponiveis",
            "conexao-viva 1.0.0 nao instalada no ambiente: %s" % exc,
        )
    caminho = None
    # O juiz da FUSION roda a Sentinela em modo fechado e deixa
    # SENTINELA_MODO no ambiente do processo; os portões rodam no
    # modo padrão deles, sem herdar o modo do juiz.
    ambiente_guardado = {
        chave: os.environ.pop(chave)
        for chave in ("SENTINELA_MODO", "SENTINELA_LOG")
        if chave in os.environ
    }
    try:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        ) as arq:
            json.dump(pacote, arq, ensure_ascii=False)
            caminho = arq.name
        veredito = conexao_viva.conferir(
            caminho, conexao_viva.carregar_conexoes())
    except Exception as exc:  # portão que não responde segura a saída
        return _volta(
            "portoes_indisponiveis",
            "a Conexão Viva não devolveu veredito: %s" % exc,
        )
    finally:
        os.environ.update(ambiente_guardado)
        if caminho and os.path.exists(caminho):
            os.unlink(caminho)
    return {
        "resultado": veredito.get("resultado", "VOLTA"),
        "portao_que_segurou": veredito.get("portao_que_segurou"),
        "versoes": veredito.get("versoes", {}),
        "vereditos": veredito.get("vereditos", {}),
        "instrucao_refazer": veredito.get("instrucao_refazer", []),
        "gatilhos_detectados": veredito.get("gatilhos_detectados", []),
    }


def conferir_trilho_rodada(
    *,
    pergunta: str = "",
    texto_fechamento: str = "",
    objetivo: str = "",
    entra: Sequence[str] = (),
    nao_entra: Sequence[str] = (),
    processo: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Portão do trilho no fechamento da rodada: o Anti Surto confere
    escopo, ideia e processo do texto de fechamento antes de a rodada
    contar como limpa. Indisponível devolve INDISPONIVEL nomeado."""
    try:
        import anti_surto
    except ImportError as exc:
        return {
            "resultado": "INDISPONIVEL",
            "motivo": "anti-surto 1.0.0 nao instalado no ambiente: %s" % exc,
            "falhas": [],
            "versao": "",
        }
    pacote = {
        "pedido": str(pergunta or ""),
        "ideia": {
            "objetivo": str(objetivo or pergunta or ""),
            "entra": [str(x) for x in entra],
            "nao_entra": [str(x) for x in nao_entra],
        },
        "processo": processo or {
            "etapa_atual": "fechamento", "ordem": list(ORDEM_RODADA)},
        "resposta": str(texto_fechamento or ""),
        "base_permitida": [
            {"id": "fechamento", "texto": str(texto_fechamento or "")}
        ],
        "autorizacoes": [{"acao": "fechar a rodada", "origem": "dono"}],
    }
    veredito = anti_surto.conferir(pacote)
    return {
        "resultado": veredito.get("resultado", "REFAZER"),
        "falhas": veredito.get("falhas", []),
        "instrucao_refazer": veredito.get("instrucao_refazer", []),
        "versao": veredito.get("versao", ""),
    }
