"""
Motor de Condução do Muse — FUSION (gazzire/fusion).
Biblioteca padrão somente. Nenhuma peça nova além das seis.

Estados da condução (ordem estrita):
  descoberta -> especificacao -> aprovacao -> plantio -> acompanhamento -> veredito -> entrega

Invariantes:
- Sem construção/plantio sem aprovação explícita do dono (aprovado_dono=True).
- Sem pronto/entrega sem prova (veredito == 'PASSOU' e prova não vazia).
- Sem entrega sem os dois portões publicados: o Anti Surto confere o
  trilho (escopo, ideia e processo) e a Sentinela confere a prova,
  ligados pela Conexão Viva; VOLTA segura a entrega no estado veredito.
- Apenas duas notificações ao dono: INÍCIO (plantio) e FIM (entrega).
- Acompanhamento traduzido para linguagem comum a cada escrita do ciclo.
- Toda escrita passa exclusivamente pela porta do Porteiro.
- Estado com dono único: o motor mantém apenas o estado de condução do Muse
  e nunca sobrescreve o estado oficial do juiz.
- A palavra proibida ('cartão' / 'cartao') nunca aparece para o dono.
"""
from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional, Sequence

ESTADOS = (
    "descoberta",
    "especificacao",
    "aprovacao",
    "plantio",
    "acompanhamento",
    "veredito",
    "entrega",
)

TRANSICOES_VALIDAS = {
    "descoberta": "especificacao",
    "especificacao": "aprovacao",
    "aprovacao": "plantio",
    "plantio": "acompanhamento",
    "acompanhamento": "veredito",
    "veredito": "entrega",
}

_TRADUCAO_EVENTOS = {
    "construcao_iniciada": "O sistema começou a construir o aplicativo conforme o combinado.",
    "ataque_executado": "A verificação procurou falhas e comportamentos inesperados no aplicativo.",
    "interpelacao_feita": "As decisões de construção foram revisadas contra a especificação aprovada.",
    "julgamento_fechado": "A avaliação final foi concluída com base nas provas coletadas.",
}


def _sanitizar_dono(texto: str) -> str:
    limpo = str(texto or "")
    for termo in ("cartão", "cartao", "Cartão", "Cartao", "CARTÃO", "CARTAO"):
        limpo = limpo.replace(termo, "ajuste manual")
    return limpo


def _traduzir_evento_para_dono(evento_tipo: str, detalhe: str = "") -> str:
    base = _TRADUCAO_EVENTOS.get(
        str(evento_tipo or "").strip().lower(),
        "O ciclo registrou um avanço na construção do aplicativo.",
    )
    det = _sanitizar_dono(detalhe).strip()
    return f"{base} ({det})" if det else base


def _carregar_portoes():
    """Carrega o irmão portoes_conexao_viva pelo arquivo, robusto sob
    python -I e sob carregamento por especificação."""
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location(
        "_portoes_conexao_viva_do_motor",
        Path(__file__).with_name("portoes_conexao_viva.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


class MotorConducaoMuse:
    """
    Controlador de estados do Muse para conduzir uma ideia do dono
    do padrão APP BUILDER v1.0 até a entrega com prova.
    """

    def __init__(
        self,
        *,
        ideia_id: str,
        titulo_app: str,
        gravar_porteiro: Callable[[str, str], Any],
        pasta_base: str = "muse/conducoes",
        conferir_portoes: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = None,
    ) -> None:
        if not callable(gravar_porteiro):
            raise PermissionError("Escrita do motor do Muse exige a porta do Porteiro.")
        self._conferir_portoes = conferir_portoes
        self.ideia_id = str(ideia_id or "").strip() or "ideia-sem-id"
        self.titulo_app = _sanitizar_dono(titulo_app).strip() or "Aplicativo"
        self._gravar_porteiro = gravar_porteiro
        self._pasta_base = pasta_base.strip("/")

        self.estado: str = "descoberta"
        self.especificacao: Optional[Dict[str, Any]] = None
        self.aprovado_dono: bool = False
        self.pacote_plantado: Optional[Dict[str, Any]] = None
        self.linha_tempo_dono: List[str] = []
        self.notificacoes_dono: List[Dict[str, str]] = []
        self.veredito: Optional[str] = None
        self.prova: str = ""
        self.custo_medido: Dict[str, Any] = {}
        self.sem_prova: List[str] = []
        self.instrucoes_uso: List[str] = []
        self.relatorio_final: Optional[Dict[str, Any]] = None
        self.portoes_veredito: Optional[Dict[str, Any]] = None

    def _emitir_notificacao_dono(self, momento: str, mensagem: str) -> None:
        if momento not in ("inicio", "fim"):
            raise ValueError("Só duas notificações são permitidas ao dono: 'inicio' e 'fim'.")
        if any(n["momento"] == momento for n in self.notificacoes_dono):
            return
        self.notificacoes_dono.append(
            {"momento": momento, "mensagem": _sanitizar_dono(mensagem)}
        )

    def _persistir_estado(self) -> str:
        caminho = f"{self._pasta_base}/{self.ideia_id}/conducao.json"
        retrato = {
            "ideia_id": self.ideia_id,
            "titulo_app": self.titulo_app,
            "estado": self.estado,
            "aprovado_dono": self.aprovado_dono,
            "veredito": self.veredito,
            "notificacoes_dono": list(self.notificacoes_dono),
            "linha_tempo_dono": list(self.linha_tempo_dono),
            "portoes": (
                {
                    "resultado": self.portoes_veredito.get("resultado"),
                    "portao_que_segurou": self.portoes_veredito.get(
                        "portao_que_segurou"),
                }
                if self.portoes_veredito else None
            ),
        }
        payload = json.dumps(retrato, ensure_ascii=False, indent=2) + "\n"
        json.loads(payload)
        self._gravar_porteiro(caminho, payload)
        return caminho

    def _exigir_estado(self, esperado: str) -> None:
        if self.estado != esperado:
            raise ValueError(
                f"Transição inválida: estado atual é {self.estado!r}, esperado {esperado!r}."
            )

    def registrar_especificacao(self, especificacao: Dict[str, Any]) -> Dict[str, Any]:
        self._exigir_estado("descoberta")
        if not isinstance(especificacao, dict) or not especificacao:
            raise ValueError("Especificação APP BUILDER v1.0 inválida ou vazia.")
        self.especificacao = dict(especificacao)
        self.estado = "especificacao"
        self._persistir_estado()
        return {"estado": self.estado}

    def solicitar_aprovacao(self) -> Dict[str, Any]:
        self._exigir_estado("especificacao")
        if not self.especificacao:
            raise ValueError("Não há especificação para submeter à aprovação.")
        self.estado = "aprovacao"
        self._persistir_estado()
        return {"estado": self.estado, "aguardando_dono": True}

    def registrar_aprovacao_dono(self, aprovado: bool) -> Dict[str, Any]:
        self._exigir_estado("aprovacao")
        self.aprovado_dono = bool(aprovado)
        self._persistir_estado()
        return {"estado": self.estado, "aprovado_dono": self.aprovado_dono}

    def plantar_no_ciclo(self, pacote: Dict[str, Any]) -> Dict[str, Any]:
        self._exigir_estado("aprovacao")
        if not self.aprovado_dono:
            raise PermissionError(
                "Recusa fechada: sem construção ou plantio sem aprovação explícita do dono."
            )
        self.pacote_plantado = dict(pacote or {})
        self.estado = "plantio"
        self._emitir_notificacao_dono(
            "inicio",
            f"Iniciamos a construção de '{self.titulo_app}' conforme a especificação aprovada.",
        )
        self._persistir_estado()
        return {"estado": self.estado, "notificacoes": len(self.notificacoes_dono)}

    def iniciar_acompanhamento(self) -> Dict[str, Any]:
        self._exigir_estado("plantio")
        self.estado = "acompanhamento"
        self._persistir_estado()
        return {"estado": self.estado}

    def registrar_evento_ciclo(self, evento_tipo: str, detalhe: str = "") -> str:
        self._exigir_estado("acompanhamento")
        frase = _traduzir_evento_para_dono(evento_tipo, detalhe)
        self.linha_tempo_dono.append(frase)
        self._persistir_estado()
        return frase

    def registrar_veredito(
        self,
        *,
        veredito: str,
        prova: str,
        custo_medido: Dict[str, Any],
        sem_prova: Optional[Sequence[str]] = None,
    ) -> Dict[str, Any]:
        self._exigir_estado("acompanhamento")
        ver = str(veredito or "SEM_PROVA").strip().upper()
        if ver not in ("PASSOU", "FALHOU", "SEM_PROVA"):
            ver = "SEM_PROVA"

        self.veredito = ver
        self.prova = _sanitizar_dono(prova).strip()
        self.custo_medido = {
            "total_fichas": custo_medido.get("total_fichas"),
            "total_custo_usd": custo_medido.get("total_custo_usd"),
            "medicao_completa": bool(custo_medido.get("medicao_completa", False)),
        }
        self.sem_prova = [_sanitizar_dono(x).strip() for x in (sem_prova or ()) if str(x).strip()]
        self.estado = "veredito"
        self._persistir_estado()
        return {"estado": self.estado, "veredito": self.veredito}

    def entregar_ao_dono(self, *, instrucoes_uso: Sequence[str]) -> Dict[str, Any]:
        self._exigir_estado("veredito")
        if self.veredito != "PASSOU" or not self.prova:
            raise ValueError(
                "Recusa fechada: não é permitido declarar pronto ou entregar sem veredito PASSOU e prova."
            )

        self.instrucoes_uso = [_sanitizar_dono(i).strip() for i in instrucoes_uso if str(i).strip()]

        # Dois portões publicados, ligados pela Conexão Viva: o Anti
        # Surto confere o trilho e a Sentinela confere a prova. VOLTA
        # segura a entrega aqui, no estado veredito, sem notificação
        # de fim e sem relatório de pronto.
        portoes = _carregar_portoes()
        pacote_portoes = portoes.montar_pacote_entrega(
            titulo=self.titulo_app,
            prova=self.prova,
            custo_medido=self.custo_medido,
            instrucoes_uso=self.instrucoes_uso,
            especificacao=self.especificacao,
        )
        conferir = self._conferir_portoes or portoes.conferir_dois_portoes
        self.portoes_veredito = conferir(pacote_portoes)
        if self.portoes_veredito.get("resultado") != "SAIU":
            portao = self.portoes_veredito.get("portao_que_segurou") or "portoes"
            self._persistir_estado()
            raise ValueError(
                "Recusa fechada dos portões: %s segurou a entrega; "
                "o aplicativo não sai do trilho nem sem prova." % portao
            )

        self.estado = "entrega"
        self._emitir_notificacao_dono(
            "fim",
            f"'{self.titulo_app}' foi concluído com prova e está pronto para uso.",
        )

        self.relatorio_final = {
            "ideia_id": self.ideia_id,
            "titulo_app": self.titulo_app,
            "estado": "PRONTO_COM_PROVA",
            "veredito": self.veredito,
            "prova": self.prova,
            "custo_medido": self.custo_medido,
            "sem_prova": self.sem_prova,
            "instrucoes_uso": self.instrucoes_uso,
            "linha_tempo_dono": list(self.linha_tempo_dono),
            "notificacoes_dono": list(self.notificacoes_dono),
            "portoes": {
                "resultado": self.portoes_veredito.get("resultado"),
                "portao_que_segurou": self.portoes_veredito.get(
                    "portao_que_segurou"),
                "versoes": self.portoes_veredito.get("versoes", {}),
            },
        }

        caminho_relatorio = f"{self._pasta_base}/{self.ideia_id}/relatorio-final.json"
        payload = json.dumps(self.relatorio_final, ensure_ascii=False, indent=2) + "\n"
        json.loads(payload)
        self._gravar_porteiro(caminho_relatorio, payload)
        self._persistir_estado()
        return {
            "ok": True,
            "caminho_relatorio": caminho_relatorio,
            "relatorio": self.relatorio_final,
        }
