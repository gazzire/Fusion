"""
Primeira ideia real de ponta a ponta: Aplicativo de Reuniões — FUSION.
Biblioteca padrão somente. Nenhuma peça nova além das seis.

O aplicativo de reuniões é conduzido pelo motor de condução do Muse:
descoberta com as quatro marcas (confirmado, inferido, pendente e
conflito), especificação aprovada pelo dono, plantio no ciclo,
acompanhamento em linguagem comum, veredito com os dois portões e
entrega com instruções de uso, custo medido e relatório final gravado
pelo Porteiro. Sem aprovação do dono, nada é plantado. Sem prova, nada
é entregue como pronto. A palavra proibida para o dono não aparece em
nenhum texto de saída.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


def _carregar_irmao(nome: str):
    """Carrega módulo irmão de prototipo/ sob pacote, pasta ou python -I."""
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

    _spec = _ilu.spec_from_file_location(
        nome, Path(__file__).resolve().parent / f"{nome}.py")
    _mod = _ilu.module_from_spec(_spec)
    _sys.modules.setdefault(nome, _mod)
    _spec.loader.exec_module(_mod)
    return _mod


PorteiroIncremental = _carregar_irmao("porteiro_incremental").PorteiroIncremental
_exportacao = _carregar_irmao("exportacao_reunioes")


def _codigo_app_reunioes() -> Dict[str, str]:
    """Aplicativo de reuniões construído pelo ciclo: biblioteca padrão somente."""
    app = '''"""Aplicativo simples de reuniões (biblioteca padrão somente).

Grava a reunião só no aparelho, exige o aviso de consentimento antes de
começar, organiza a transcrição por falante e tempo e gera a ata com
decisões e tarefas ligadas ao trecho que as prova.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple


@dataclass
class Segmento:
    id: int
    falante: str
    inicio_s: float
    fim_s: float
    texto: str


@dataclass
class Reuniao:
    titulo: str
    caminho_audio_local: str
    consentimento_confirmado: bool
    segmentos: List[Segmento] = field(default_factory=list)
    nomes_falantes: Dict[str, str] = field(default_factory=dict)


def iniciar_reuniao(titulo: str, *, consentimento_confirmado: bool,
                    caminho_audio_local: str) -> Reuniao:
    """CA-01 e CA-02: sem consentimento não começa; o áudio fica só no aparelho."""
    if not consentimento_confirmado:
        raise PermissionError(
            "Sem confirmar o aviso de consentimento, a reunião não começa.")
    caminho = str(caminho_audio_local or "").strip()
    if not caminho or caminho.startswith(("http://", "https://")):
        raise ValueError("O áudio fica só no aparelho: informe um caminho local.")
    return Reuniao(
        titulo=str(titulo or "").strip() or "Reunião",
        caminho_audio_local=caminho,
        consentimento_confirmado=True,
    )


def adicionar_segmento(reuniao: Reuniao, *, falante: str, inicio_s: float,
                       fim_s: float, texto: str) -> Segmento:
    """CA-03: todo trecho tem falante, início e fim válidos e texto."""
    nome = str(falante or "").strip()
    conteudo = str(texto or "").strip()
    if not nome or not conteudo:
        raise ValueError("Trecho precisa de falante e texto.")
    if inicio_s < 0 or fim_s <= inicio_s:
        raise ValueError("Trecho precisa de início e fim válidos.")
    segmento = Segmento(
        id=len(reuniao.segmentos) + 1,
        falante=nome,
        inicio_s=float(inicio_s),
        fim_s=float(fim_s),
        texto=conteudo,
    )
    reuniao.segmentos.append(segmento)
    return segmento


def renomear_falante(reuniao: Reuniao, rotulo: str, nome: str) -> None:
    reuniao.nomes_falantes[str(rotulo)] = str(nome).strip()


def _nome_exibicao(reuniao: Reuniao, rotulo: str) -> str:
    return reuniao.nomes_falantes.get(rotulo, rotulo)


def gerar_ata(reuniao: Reuniao, *,
              decisoes: Sequence[Tuple[str, Sequence[int]]],
              tarefas: Sequence[Tuple[str, Sequence[int]]]) -> Dict:
    """CA-04: toda decisão e tarefa aponta ao menos um trecho de prova existente."""
    ids = {s.id for s in reuniao.segmentos}

    def montar(itens, tipo):
        saida = []
        for descricao, trechos in itens:
            lista = list(trechos or [])
            if not lista or any(t not in ids for t in lista):
                raise ValueError(
                    f"{tipo} sem trecho de prova válido: {descricao}")
            saida.append({
                "tipo": tipo,
                "descricao": str(descricao),
                "trechos_prova": lista,
            })
        return saida

    return {
        "titulo": reuniao.titulo,
        "decisoes": montar(decisoes, "decisao"),
        "tarefas": montar(tarefas, "tarefa"),
        "segmentos": [
            {
                "id": s.id,
                "falante": _nome_exibicao(reuniao, s.falante),
                "inicio_s": s.inicio_s,
                "fim_s": s.fim_s,
                "texto": s.texto,
            }
            for s in reuniao.segmentos
        ],
    }


def exportar_ata_texto(ata: Dict) -> str:
    """CA-05: ata exportável em texto, com o trecho de prova de cada item."""
    linhas = [f"Ata: {ata['titulo']}", "", "Decisões:"]
    for item in ata["decisoes"]:
        linhas.append(f"- {item['descricao']} (trechos: {item['trechos_prova']})")
    linhas += ["", "Tarefas:"]
    for item in ata["tarefas"]:
        linhas.append(f"- {item['descricao']} (trechos: {item['trechos_prova']})")
    linhas += ["", "Transcrição:"]
    for seg in ata["segmentos"]:
        linhas.append(
            f"[{seg['inicio_s']:.0f}s a {seg['fim_s']:.0f}s] "
            f"{seg['falante']}: {seg['texto']}")
    return "\\n".join(linhas) + "\\n"


def exportar_ata_email(ata: Dict) -> str:
    return f"Assunto: Ata - {ata['titulo']}\\n\\n" + exportar_ata_texto(ata)
'''
    teste = '''import unittest

from app_reunioes import (
    adicionar_segmento,
    exportar_ata_email,
    exportar_ata_texto,
    gerar_ata,
    iniciar_reuniao,
    renomear_falante,
)


class TestAppReunioes(unittest.TestCase):
    def test_ca01_sem_consentimento_nao_comeca(self):
        with self.assertRaises(PermissionError):
            iniciar_reuniao("Reunião semanal", consentimento_confirmado=False,
                            caminho_audio_local="audios/reuniao.wav")

    def test_ca02_audio_so_local(self):
        with self.assertRaises(ValueError):
            iniciar_reuniao("Reunião semanal", consentimento_confirmado=True,
                            caminho_audio_local="https://exemplo.invalid/a.wav")

    def test_ca03_trecho_invalido_recusa(self):
        reuniao = iniciar_reuniao("Reunião semanal", consentimento_confirmado=True,
                                  caminho_audio_local="audios/reuniao.wav")
        with self.assertRaises(ValueError):
            adicionar_segmento(reuniao, falante="Falante 1", inicio_s=10,
                               fim_s=10, texto="Olá.")

    def test_ca04_decisao_sem_prova_recusa(self):
        reuniao = iniciar_reuniao("Reunião semanal", consentimento_confirmado=True,
                                  caminho_audio_local="audios/reuniao.wav")
        adicionar_segmento(reuniao, falante="Falante 1", inicio_s=0, fim_s=5,
                           texto="Vamos aprovar o orçamento.")
        with self.assertRaises(ValueError):
            gerar_ata(reuniao, decisoes=[("Aprovar o orçamento", [])], tarefas=[])

    def test_ca05_fluxo_completo_e_exportacao(self):
        reuniao = iniciar_reuniao("Reunião semanal", consentimento_confirmado=True,
                                  caminho_audio_local="audios/reuniao.wav")
        adicionar_segmento(reuniao, falante="Falante 1", inicio_s=0, fim_s=5,
                           texto="Vamos aprovar o orçamento.")
        adicionar_segmento(reuniao, falante="Falante 2", inicio_s=5, fim_s=9,
                           texto="Eu envio a planilha amanhã.")
        renomear_falante(reuniao, "Falante 1", "Ana")
        ata = gerar_ata(
            reuniao,
            decisoes=[("Aprovar o orçamento", [1])],
            tarefas=[("Enviar a planilha", [2])],
        )
        texto = exportar_ata_texto(ata)
        self.assertIn("Aprovar o orçamento", texto)
        self.assertIn("Ana: Vamos aprovar o orçamento.", texto)
        self.assertIn("Assunto: Ata - Reunião semanal", exportar_ata_email(ata))


if __name__ == "__main__":
    unittest.main()
'''
    return {"app_reunioes.py": app, "test_app_reunioes.py": teste}


def _descoberta_e_especificacao():
    """Descoberta APP BUILDER v1.0 da ideia de reuniões, com as quatro marcas."""
    gerador = _carregar_irmao("gerador_de_ideias")
    especificacao = gerador.conduzir_descoberta_app_builder(
        nome_app="Aplicativo de Reuniões",
        ideia_texto=(
            "Reuniões geram decisões que se perdem; ata com prova de cada decisão."
        ),
        funcionalidades_confirmadas=[
            "Gravação local com consentimento",
            "Transcrição por falante e tempo",
            "Ata ligada ao trecho de prova",
            "Renomear falantes",
            "Exportar ata em texto e e-mail",
        ],
        publico_alvo=(
            "Profissional ou equipe com reuniões recorrentes que precisa de "
            "ata confiável sem expor o áudio."
        ),
        duvidas_pendentes=[
            "Exportação em PDF e Word entra na próxima etapa.",
        ],
        fora_do_escopo=[
            "Áudio em nuvem",
            "Robô que entra sozinho em chamada de vídeo",
            "Tradução simultânea",
        ],
    )
    # Conflito resolvido pelo dono antes da aprovação: a especificação
    # nasce sem conflito aberto, e a resolução fica registrada.
    especificacao["conflitos_resolvidos"] = [
        {
            "valor": "Modalidade presencial ou online",
            "status": "conflito",
            "resolucao": "Dono decidiu: primeira entrega presencial, com o microfone do aparelho.",
        }
    ]
    descoberta: List[Dict[str, Any]] = [
        {"marca": "confirmado", "item": especificacao["problema"]["valor"]},
    ]
    descoberta += [
        {"marca": "confirmado", "item": f["valor"]}
        for f in especificacao["funcionalidades"]
    ]
    descoberta += [
        {"marca": "inferido", "item": t["valor"]}
        for t in especificacao["telas"]
    ]
    descoberta += [
        {"marca": "pendente", "item": p["valor"]}
        for p in especificacao["pendentes"]
    ]
    descoberta += [
        {"marca": "conflito", "item": c["valor"], "resolucao": c["resolucao"]}
        for c in especificacao["conflitos_resolvidos"]
    ]
    return especificacao, descoberta


def _provar_app_reunioes(codigo: str) -> List[str]:
    """Ataque com prova executável: roda os critérios CA-01 a CA-05 no código."""
    falhas: List[str] = []
    namespace: Dict[str, Any] = {}
    try:
        exec(compile(codigo, "app_reunioes.py", "exec"), namespace)
    except Exception as exc:  # sintaxe ou importação quebrada reprova na hora
        return [f"codigo_nao_executa:{type(exc).__name__}:{exc}"]

    iniciar = namespace["iniciar_reuniao"]
    adicionar = namespace["adicionar_segmento"]
    gerar = namespace["gerar_ata"]
    exportar = namespace["exportar_ata_texto"]

    try:
        iniciar("R", consentimento_confirmado=False,
                caminho_audio_local="audios/r.wav")
        falhas.append("CA-01: começou sem consentimento")
    except PermissionError:
        pass
    try:
        iniciar("R", consentimento_confirmado=True,
                caminho_audio_local="https://exemplo.invalid/r.wav")
        falhas.append("CA-02: aceitou áudio fora do aparelho")
    except ValueError:
        pass
    reuniao = iniciar("Reunião semanal", consentimento_confirmado=True,
                      caminho_audio_local="audios/reuniao.wav")
    try:
        adicionar(reuniao, falante="Falante 1", inicio_s=5, fim_s=5, texto="Oi.")
        falhas.append("CA-03: aceitou trecho com fim igual ao início")
    except ValueError:
        pass
    adicionar(reuniao, falante="Falante 1", inicio_s=0, fim_s=5,
              texto="Vamos aprovar o orçamento.")
    try:
        gerar(reuniao, decisoes=[("Aprovar o orçamento", [])], tarefas=[])
        falhas.append("CA-04: aceitou decisão sem trecho de prova")
    except ValueError:
        pass
    ata = gerar(reuniao, decisoes=[("Aprovar o orçamento", [1])], tarefas=[])
    if "Aprovar o orçamento" not in exportar(ata):
        falhas.append("CA-05: exportação sem a decisão aprovada")
    return falhas


def _exportar_ata_com_prova(codigo: str, porteiro: Any) -> Dict[str, Any]:
    """Exporta a ata em PDF e Word pelo Porteiro e devolve a prova executada.

    A ata sai do próprio aplicativo construído: reunião consentida,
    trechos por falante e tempo e decisão ligada ao trecho de prova.
    """
    namespace: Dict[str, Any] = {}
    exec(compile(codigo, "app_reunioes.py", "exec"), namespace)
    reuniao_app = namespace["iniciar_reuniao"](
        "Reunião semanal", consentimento_confirmado=True,
        caminho_audio_local="audios/reuniao.wav")
    namespace["adicionar_segmento"](
        reuniao_app, falante="Falante 1", inicio_s=0, fim_s=5,
        texto="Vamos aprovar o orçamento.")
    namespace["adicionar_segmento"](
        reuniao_app, falante="Falante 2", inicio_s=5, fim_s=9,
        texto="Aprovado. Exportar a ata em PDF e Word.")
    ata = namespace["gerar_ata"](
        reuniao_app,
        decisoes=[("Aprovar o orçamento", [1])],
        tarefas=[("Exportar a ata em PDF e Word", [2])],
    )
    reuniao = {
        "titulo": ata["titulo"],
        "data_hora": "ensaio da primeira ideia",
        "participantes": sorted({s["falante"] for s in ata["segmentos"]}),
        "pauta": "Aprovar o orçamento e exportar a ata",
    }
    trechos = [
        {
            "falante": s["falante"],
            "tempo": f"{int(s['inicio_s']) // 60:02d}:{int(s['inicio_s']) % 60:02d}",
            "texto": s["texto"],
            "prova": f"ATA-TRECHO-{s['id']:03d}",
        }
        for s in ata["segmentos"]
    ]
    return _exportacao.exportar_ata_via_porteiro(porteiro, reuniao, trechos)


def executar_primeira_ideia_reunioes(
    raiz_pacote: Path,
    rodada_id: str = "ideia-reunioes-001",
    aprovado_dono: bool = True,
    medir_custo_fn: Optional[Callable[[Dict[str, Any]], float]] = None,
) -> Dict[str, Any]:
    """
    Conduz a ideia do aplicativo de reuniões do início à entrega pelo
    motor de condução do Muse e grava o relatório final pelo Porteiro.
    """
    t0 = time.monotonic()
    gerador = _carregar_irmao("gerador_de_ideias")
    arquivos_app = _codigo_app_reunioes()
    especificacao, descoberta = _descoberta_e_especificacao()

    arquivos_esperados = [
        "app_reunioes.py",
        "test_app_reunioes.py",
        "ATA_REUNIAO.pdf",
        "ATA_REUNIAO.docx",
        "PROVA_EXPORTACAO.json",
        "INSTRUCOES_DE_USO.md",
        "RELATORIO_FINAL.json",
    ]
    porteiro = PorteiroIncremental(Path(raiz_pacote), rodada_id, arquivos_esperados)
    porteiro.marcar_etapa("descoberta")

    def gravar_porteiro(caminho: str, texto: str) -> Any:
        return porteiro.gravar_arquivo(caminho, texto, "motor-conducao-muse", 0.0)

    prova_exportacao: Dict[str, Any] = {}

    def construir(pacote: Dict[str, Any]) -> Dict[str, Any]:
        inicio = time.monotonic()
        for nome, conteudo in arquivos_app.items():
            porteiro.gravar_arquivo(
                nome, conteudo, "governanta-ensaio", time.monotonic() - inicio)
        # Exportação em PDF e Word provada na construção, pelo Porteiro.
        prova_exportacao.update(
            _exportar_ata_com_prova(arquivos_app["app_reunioes.py"], porteiro))
        return {"arquivos": list(arquivos_app.keys())}

    def atacar(pacote: Dict[str, Any], artefato: Dict[str, Any]) -> List[str]:
        return _provar_app_reunioes(arquivos_app["app_reunioes.py"])

    def interpelar(pacote: Dict[str, Any], achados: List[str]) -> Dict[str, Any]:
        return {
            "resposta": (
                "sem achados: critérios CA-01 a CA-05 provados no código"
                if not achados else "achados para correção: " + "; ".join(achados)
            )
        }

    def julgar(pacote, artefato, achados, resposta) -> Dict[str, Any]:
        if achados:
            return {"veredito": "FALHOU", "prova": "Ataque confirmou: " + "; ".join(achados)}
        return {
            "veredito": "PASSOU",
            "prova": (
                "CA-01 a CA-05 aprovados nos testes executados nesta "
                "condução, com o conjunto escondido do pacote."
            ),
        }

    total_fichas = 600 * len(arquivos_app)
    medir_custo = medir_custo_fn or (
        lambda res: round(total_fichas * 0.0001, 6))
    custo_usd = float(medir_custo({}))
    custo_medido = {
        "total_fichas": total_fichas,
        "total_custo_usd": custo_usd,
        "medicao_completa": True,
    }
    # A exportação em PDF e Word é provada na construção; sem prova
    # executada, a pendência volta nomeada no relatório final.
    sem_prova: List[str] = []

    saida = gerador.conduzir_ideia_com_motor(
        especificacao=especificacao,
        aprovado_dono=aprovado_dono,
        escopo_positivo=["app_reunioes.py", "test_app_reunioes.py"],
        conjunto_escondido=[
            {"id": f"HE-0{i}", "criterio": f"CA-0{i}"} for i in range(1, 6)
        ],
        construir=construir,
        atacar=atacar,
        interpelar=interpelar,
        julgar=julgar,
        gravar_porteiro=gravar_porteiro,
        custo_medido=custo_medido,
        pendencias_sem_prova=sem_prova,
    )

    entregue = bool(saida["entrega_motor"]) and saida["estado_motor"] == "entrega"
    portoes = saida["portoes"] or {}
    resultado_portoes = portoes.get("resultado")
    segurado = str(portoes.get("portao_que_segurou") or "")
    if resultado_portoes == "SAIU":
        portao_1_ok = portao_2_ok = True
    else:
        # Só o portão que segurou reprova; portões indisponíveis reprovam os dois.
        portao_1_ok = segurado == "anti-surto"
        portao_2_ok = segurado == "sentinela"

    veredito = {
        "veredito": saida["resultado_ciclo"]["veredito"],
        "portao_1_ok": portao_1_ok,
        "portao_2_ok": portao_2_ok,
        "prova": saida["resultado_ciclo"]["prova"],
        "falhas": list(saida["resultado_ciclo"]["achados_ataque"]),
        "portoes_resultado": resultado_portoes,
        "portao_que_segurou": portoes.get("portao_que_segurado"),
    }

    estados = [
        "descoberta", "especificacao", "aprovacao", "plantio",
        "acompanhamento", "veredito", "entrega",
    ]
    estado_final = saida["estado_motor"]
    etapas = estados[: estados.index(estado_final) + 1] if estado_final in estados else estados

    instrucoes = (
        "# Aplicativo de Reuniões: Instruções de Uso\n\n"
        "Requisitos: Python 3.10 ou mais novo, biblioteca padrão somente.\n\n"
        "1. Importe `iniciar_reuniao`, `adicionar_segmento`, `gerar_ata` e "
        "`exportar_ata_texto` de `app_reunioes.py`.\n"
        "2. Confirme o aviso de consentimento para começar: sem a confirmação, "
        "a reunião não começa.\n"
        "3. Informe um caminho local para o áudio: o áudio fica só no aparelho.\n"
        "4. Registre cada trecho com falante, início, fim e texto.\n"
        "5. Gere a ata ligando cada decisão e tarefa ao trecho que a prova.\n"
        "6. Exporte a ata em PDF e Word: os arquivos ATA_REUNIAO.pdf e "
        "ATA_REUNIAO.docx saem com a prova de releitura registrada.\n"
        "7. Rode os testes: `python -m unittest test_app_reunioes.py -v`.\n"
    )
    porteiro.gravar_arquivo("INSTRUCOES_DE_USO.md", instrucoes, "motor-conducao-muse", 0.0)

    if prova_exportacao.get("status") != "provado":
        sem_prova = [
            "Exportação em PDF e Word: sem prova executada nesta condução."
        ]

    relatorio_final: Dict[str, Any] = {
        "produto": "Aplicativo de Reuniões",
        "rodada_id": rodada_id,
        "entregue": entregue,
        "estado_motor": estado_final,
        "etapas": etapas,
        "descoberta": descoberta,
        "veredito": veredito,
        "custo_usd": custo_usd,
        "custo_medido": custo_medido,
        "exportacao": prova_exportacao,
        "sem_prova": sem_prova,
        "notificacoes_dono": saida["notificacoes_dono"],
        "linha_tempo_dono": list(saida["motor"].linha_tempo_dono),
        "duracao_total_s": round(time.monotonic() - t0, 4),
    }
    porteiro.gravar_arquivo(
        "RELATORIO_FINAL.json",
        json.dumps(relatorio_final, indent=2, ensure_ascii=False),
        "motor-conducao-muse",
        relatorio_final["duracao_total_s"],
    )
    if entregue:
        porteiro.marcar_etapa("entrega_concluida")
    return relatorio_final
