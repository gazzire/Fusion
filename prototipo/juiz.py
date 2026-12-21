"""Juiz do FUSION: a Auditoria Sentinela, consumida como dependencia
em versao fixada, somente leitura. O repositorio da Sentinela nao e
alterado pelo FUSION.

No fechamento da rodada entram os dois portoes publicados ligados
pela Conexao Viva: a Sentinela confere a prova e o Anti Surto confere
o trilho (escopo, ideia e processo) do texto de fechamento. Rodada
so conta limpa com os dois aprovando.

Localizacao da Sentinela, nesta ordem:
1. variavel de ambiente FUSION_SENTINELA apontando para a pasta que
   contem sentinela.py;
2. pasta irma ../auditoria-sentinela;
3. pacote instalado no ambiente Python.
"""

import os
import sys
from typing import Any, Dict, Optional
from pathlib import Path

VERSAO_FIXADA = "2.3"
COMMIT_FIXADO = "c143fe7a5218dae7ecba7943617f8678d93538e2"
RAIZ = Path(__file__).resolve().parent


def _candidatos() -> list[Path]:
    candidatos = []
    env = os.environ.get("FUSION_SENTINELA")
    if env:
        candidatos.append(Path(env))
    candidatos.extend([
        RAIZ.parent.parent / "auditoria-sentinela",
        RAIZ.parent / "auditoria-sentinela",
    ])
    return candidatos


def _sentinela():
    for caminho in _candidatos():
        if (caminho / "sentinela.py").exists():
            if str(caminho) not in sys.path:
                sys.path.insert(0, str(caminho))
            break
    try:
        import sentinela
    except ImportError as exc:
        raise RuntimeError(
            "Auditoria Sentinela nao encontrada. Defina FUSION_SENTINELA "
            "para a pasta que contem sentinela.py ou instale o pacote."
        ) from exc
    return sentinela


def julgar(construcao: dict) -> dict:
    """Audita o pacote da construcao em modo fechado."""
    os.environ["SENTINELA_MODO"] = "fechado"
    pacote = construcao.get("pacote") or {
        "pergunta": construcao.get("pergunta", ""),
        "rascunho": construcao.get("texto", ""),
    }
    resultado = _sentinela().auditar(pacote)
    return {"estado": resultado["estado"], "falhas": resultado["falhas"]}


def conjunto_escondido(construcao: dict) -> dict:
    """Roda os ataques guardados contra a construcao final. No
    prototipo, o conjunto vem da semente; em producao, cada
    atacante deposita os seus sem mostrar aos outros."""
    casos = construcao.get("casos_escondidos", [])
    escapes = 0
    for caso in casos:
        if julgar({"pacote": caso})["estado"] == "OK" and caso.get("esperado") == "RETRY":
            escapes += 1
    return {"casos": len(casos), "escapes": escapes}


def _carregar_porteira():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "_porteira_vazio_do_juiz", Path(__file__).with_name("porteira_vazio.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _carregar_reproducao():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "_reproducao_escape_do_juiz", Path(__file__).with_name("reproducao_escape.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def julgar_reproducoes(escapes: Any, raiz_corrigida: Any, raiz_anterior: Any,
                       executar: Optional[Any] = None) -> Dict[str, Any]:
    """Roda a reproducao de cada escape nas duas arvores antes de aceitar a correcao.
    Estados: aprovado, reprovado (reproducao_nao_reproduz, correcao_nao_corrige,
    reproducao_invalida), sem_prova (reproducao_ausente, reproducao_nao_executou)."""
    return _carregar_reproducao().conferir_escapes(escapes, raiz_corrigida, raiz_anterior, executar)


def _carregar_portoes():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location(
        "_portoes_conexao_viva_do_juiz", Path(__file__).with_name("portoes_conexao_viva.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _conferir_trilho_fechamento(pacote: Dict[str, Any], construcao: Any,
                                portao_trilho: Optional[Any] = None) -> Dict[str, Any]:
    """Portão do trilho (Anti Surto) sobre o texto de fechamento da
    rodada: escopo, ideia e processo conferidos antes de a rodada
    fechar limpa."""
    pacote = pacote if isinstance(pacote, dict) else {}
    ideia = pacote.get("ideia") if isinstance(pacote.get("ideia"), dict) else {}
    texto = str(pacote.get("rascunho") or pacote.get("texto")
                or pacote.get("resposta") or "")
    entra = [str(x) for x in (ideia.get("entra") or [])]
    if not entra and isinstance(construcao, dict):
        entra = [str(chave) for chave in construcao]
    nao_entra = [str(x) for x in (ideia.get("nao_entra")
                                  or pacote.get("exclusoes") or [])]
    conferir = portao_trilho or _carregar_portoes().conferir_trilho_rodada
    return conferir(
        pergunta=str(pacote.get("pergunta") or ""),
        texto_fechamento=texto,
        objetivo=str(ideia.get("objetivo") or pacote.get("pergunta") or ""),
        entra=entra,
        nao_entra=nao_entra,
        processo=pacote.get("processo") if isinstance(
            pacote.get("processo"), dict) else None,
    )


def julgar_fechado(pacote: Dict[str, Any], construcao: Any, conjunto_escondido: Any,
                   medicao: Any, julgador: Optional[Any] = None,
                   reproducoes: Optional[Any] = None,
                   portao_trilho: Optional[Any] = None) -> Dict[str, Any]:
    """Porteira do vazio antes da Sentinela. Estados: aprovado, reprovado, sem_prova.

    - construção vazia ou arquivo só com espaços: reprovado (reprovada_na_porteira);
    - conjunto escondido vazio, ausente ou sem identificador/critério: reprovado;
    - medição ausente ou vazia: sem_prova nomeado, nunca rodada limpa nem falha de código;
    - qualquer lado malformado (não vazio): reprovado.
    A Sentinela só é chamada com os três lados cheios: resultado OK aprova, BLOQUEADO
    reprova, NAO VERIFICADO e RETRY ficam sem_prova. Com a Sentinela OK, o portão do
    trilho (Anti Surto, pela Conexão Viva) confere escopo, ideia e processo do texto
    de fechamento: trilho segurado reprova, portão indisponível fica sem_prova
    nomeado. Só 'aprovado' com os dois portões conta como rodada limpa."""
    porteira = _carregar_porteira()
    veredito = porteira.veredito_da_porteira(construcao, conjunto_escondido, medicao)
    motivos = [{"lado": m["lado"], "motivo": m["erro"]} for m in veredito["motivos"]]
    if veredito["estado"] != porteira.APROVADO:
        reprova = [m for m in veredito["motivos"] if m["lado"] != "medicao" or not m["vazio"]]
        estado = "reprovado" if reprova else "sem_prova"
        if estado == "reprovado":
            motivos = [{"lado": m["lado"], "motivo": "reprovada_na_porteira:" + m["erro"]} for m in reprova]
        return {"estado": estado, "rodada_limpa": False, "motivos": motivos, "sentinela": None}
    if reproducoes is not None:
        # reproducoes = (escapes, raiz_corrigida, raiz_anterior [, executar])
        conferencia = julgar_reproducoes(*reproducoes)
        if conferencia["estado"] != "aprovado":
            return {"estado": conferencia["estado"], "rodada_limpa": False,
                    "motivos": [{"lado": "reproducao", "motivo": m} for m in conferencia["motivos"]],
                    "sentinela": None}
    resultado = (julgador or julgar)(pacote)
    estado_sentinela = None
    if isinstance(resultado, dict):
        estado_sentinela = resultado.get("resultado", resultado.get("estado"))
    if estado_sentinela == "OK":
        estado, motivos = "aprovado", []
    elif estado_sentinela == "BLOQUEADO":
        estado, motivos = "reprovado", [{"lado": "sentinela", "motivo": "bloqueado"}]
    else:
        estado = "sem_prova"
        motivos = [{"lado": "sentinela", "motivo": "resultado_nao_conclusivo:%s" % (estado_sentinela,)}]
    anti_surto = None
    if estado == "aprovado":
        # Segundo portão do fechamento: o trilho. A rodada só fecha
        # limpa com a prova (Sentinela) e o trilho (Anti Surto).
        trilho = _conferir_trilho_fechamento(pacote, construcao, portao_trilho)
        anti_surto = trilho.get("resultado")
        if anti_surto == "INDISPONIVEL":
            estado = "sem_prova"
            motivos = [{"lado": "anti_surto", "motivo": "portao_trilho_indisponivel"}]
        elif anti_surto != "APROVADO":
            regras = ",".join(sorted({str(f.get("regra", ""))
                                      for f in trilho.get("falhas", [])}))
            estado = "reprovado"
            motivos = [{"lado": "anti_surto",
                        "motivo": "trilho_segurado:" + (regras or str(anti_surto))}]
    return {"estado": estado, "rodada_limpa": estado == "aprovado", "motivos": motivos,
            "sentinela": estado_sentinela, "anti_surto": anti_surto}


class ErroResultado(Exception):
    """Recusa nomeada do julgamento sobre o resultado da construcao (E37)."""

    def __init__(self, nome, detalhe):
        self.nome = nome
        super().__init__("%s: %s" % (nome, detalhe))


def conferir_resultado(resultado: Dict[str, Any], tarefa_do_pacote: Any) -> None:
    """E37: o julgamento recusa resultado sem tarefa ou com tarefa divergente.

    Recusas nomeadas: resultado_nao_e_objeto, pacote_sem_tarefa,
    resultado_sem_tarefa, resultado_tarefa_divergente."""
    if not isinstance(resultado, dict):
        raise ErroResultado("resultado_nao_e_objeto", "o resultado deve ser objeto JSON")
    if not isinstance(tarefa_do_pacote, str) or not tarefa_do_pacote.strip():
        raise ErroResultado("pacote_sem_tarefa", "o pacote nao declara a tarefa")
    tarefa = resultado.get("tarefa")
    if not isinstance(tarefa, str) or not tarefa.strip():
        raise ErroResultado("resultado_sem_tarefa", "o resultado nao fixa o campo tarefa")
    if tarefa != tarefa_do_pacote:
        raise ErroResultado(
            "resultado_tarefa_divergente",
            "o resultado e da tarefa %r e o pacote e %r" % (tarefa, tarefa_do_pacote))


def julgar_resultado_do_pacote(caminho_resultado: str, caminho_pacote: str) -> Dict[str, Any]:
    """Le o resultado e o pacote e aplica conferir_resultado antes de qualquer julgamento."""
    import json as _json
    with open(caminho_resultado, "r", encoding="utf-8") as f:
        resultado = _json.load(f)
    with open(caminho_pacote, "r", encoding="utf-8") as f:
        pacote = _json.load(f)
    conferir_resultado(resultado, pacote.get("tarefa") if isinstance(pacote, dict) else None)
    return resultado
