"""
Modo de Análise de Aplicativo Já Desenvolvido — FUSION (gazzire/fusion).
Biblioteca padrão somente. Nenhuma peça nova além das seis.

Fluxo:
1. O dono aponta um aplicativo existente (diretório/código).
2. A FUSION lê em modo somente-leitura (com hash SHA-256 de integridade).
3. Extrai funcionalidades e critérios que o aplicativo deveria cumprir.
4. Ataca o código com provas executáveis, interpela as decisões de desenho e
   julga com a Sentinela.
5. Emite o relatório de análise com: problemas um a um, prova que os confirma,
   gravidade, correção proposta e custo medido da análise.
6. Correção só entra com aprovação explícita do dono, virando rodada de
   construção com a especificação atualizada.

Invariantes:
- Leitura sem escrita no aplicativo analisado (integridade verificada por hash).
- Toda escrita do ciclo passa exclusivamente pela porta do Porteiro.
- Estado com dono único: só o juiz grava o estado oficial.
"""
from __future__ import annotations

import ast
import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

GRAVIDADES_VALIDAS = ("critica", "alta", "media", "baixa")


def _sha256_bytes(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()


def ler_snapshot_somente_leitura(raiz_app: Path, extensoes: Sequence[str] = (".py",)) -> Dict[str, Any]:
    """
    Lê os arquivos do aplicativo existente sem alterar nenhum byte.
    Devolve o conteúdo em memória e o hash SHA-256 individual e global.
    """
    raiz = Path(raiz_app)
    if not raiz.exists() or not raiz.is_dir():
        raise FileNotFoundError(f"Diretório do aplicativo não encontrado: {raiz}")

    exts = {str(e).lower() for e in extensoes}
    arquivos: Dict[str, str] = {}
    hashes: Dict[str, str] = {}

    for caminho in sorted(raiz.rglob("*")):
        if not caminho.is_file():
            continue
        if caminho.suffix.lower() not in exts:
            continue
        rel = caminho.relative_to(raiz).as_posix()
        bruto = caminho.read_bytes()
        hashes[rel] = _sha256_bytes(bruto)
        arquivos[rel] = bruto.decode("utf-8", errors="replace")

    digest_global = _sha256_bytes(
        json.dumps(hashes, sort_keys=True, ensure_ascii=False).encode("utf-8")
    )
    return {
        "raiz": str(raiz),
        "arquivos": arquivos,
        "hashes": hashes,
        "digest_global": digest_global,
    }


def extrair_funcionalidades_e_criterios(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extrai funções/classes públicas usando ast (biblioteca padrão) e gera
    os critérios verificáveis que o aplicativo deveria cumprir.
    """
    funcionalidades: List[Dict[str, Any]] = []
    criterios: List[Dict[str, Any]] = []
    erros_sintaxe: List[Dict[str, str]] = []
    idx_ca = 1

    for rel, codigo in sorted(snapshot.get("arquivos", {}).items()):
        try:
            arvore = ast.parse(codigo, filename=rel)
        except SyntaxError as exc:
            erros_sintaxe.append({"arquivo": rel, "erro": f"SyntaxError linha {exc.lineno}: {exc.msg}"})
            continue

        for node in arvore.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                funcionalidades.append({"arquivo": rel, "tipo": "funcao", "nome": node.name})
                criterios.append(
                    {
                        "id": f"CA-{idx_ca:02d}",
                        "origem": f"{rel}:{node.name}",
                        "criterio": f"A função '{node.name}' em '{rel}' deve tratar entradas inválidas sem falha silenciosa.",
                    }
                )
                idx_ca += 1
            elif isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                funcionalidades.append({"arquivo": rel, "tipo": "classe", "nome": node.name})
                criterios.append(
                    {
                        "id": f"CA-{idx_ca:02d}",
                        "origem": f"{rel}:{node.name}",
                        "criterio": f"A classe '{node.name}' em '{rel}' deve manter invariantes explícitas e testáveis.",
                    }
                )
                idx_ca += 1

    return {
        "funcionalidades": funcionalidades,
        "criterios": criterios,
        "erros_sintaxe": erros_sintaxe,
    }


def _normalizar_problema(item: Dict[str, Any], idx: int) -> Dict[str, Any]:
    grav = str(item.get("gravidade") or "media").strip().lower()
    if grav not in GRAVIDADES_VALIDAS:
        grav = "media"
    prova = str(item.get("prova") or "").strip()
    if not prova:
        raise ValueError(f"Problema {idx} sem prova que o confirme (afirme só o que tiver prova).")
    return {
        "id": str(item.get("id") or f"PROB-{idx:02d}"),
        "titulo": str(item.get("titulo") or f"Problema {idx}").strip(),
        "arquivo": str(item.get("arquivo") or "").strip(),
        "gravidade": grav,
        "prova": prova,
        "correcao_proposta": str(item.get("correcao_proposta") or "").strip(),
    }


def executar_analise_app_existente(
    *,
    nome_app: str,
    raiz_app: Path,
    atacar: Callable[[Dict[str, Any], Dict[str, Any]], List[Dict[str, Any]]],
    interpelar: Callable[[Dict[str, Any], Dict[str, Any], List[Dict[str, Any]]], List[Dict[str, Any]]],
    julgar_sentinela: Callable[[Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]]], Dict[str, Any]],
    custo_medido: Dict[str, Any],
    gravar_porteiro: Callable[[str, str], Any],
    pasta_relatorios: str = "analises",
) -> Dict[str, Any]:
    """
    Executa a análise completa sem alterar o aplicativo apontado.
    Verifica integridade SHA-256 do diretório antes e depois da análise.
    Grava o relatório exclusivamente pela porta do Porteiro.
    """
    if not callable(gravar_porteiro):
        raise PermissionError("Escrita do relatório de análise exige a porta do Porteiro.")

    t0 = time.perf_counter()
    snap_antes = ler_snapshot_somente_leitura(raiz_app)
    extracao = extrair_funcionalidades_e_criterios(snap_antes)

    achados_brutos = list(atacar(snap_antes, extracao) or [])
    problemas = [_normalizar_problema(p, i) for i, p in enumerate(achados_brutos, start=1)]

    interpelacoes = list(interpelar(snap_antes, extracao, problemas) or [])
    julgamento = julgar_sentinela(snap_antes, problemas, interpelacoes) or {}

    snap_depois = ler_snapshot_somente_leitura(raiz_app)
    if snap_depois["digest_global"] != snap_antes["digest_global"]:
        raise RuntimeError(
            "Violação de somente-leitura: o diretório do aplicativo analisado foi alterado durante a análise."
        )

    veredito = str(julgamento.get("veredito") or "SEM_PROVA").strip().upper()
    if veredito not in ("PASSOU", "FALHOU", "SEM_PROVA"):
        veredito = "SEM_PROVA"

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in str(nome_app).strip()).strip("-") or "app"

    relatorio = {
        "nome_app": str(nome_app).strip(),
        "slug": slug,
        "somente_leitura_preservado": True,
        "digest_snapshot": snap_antes["digest_global"],
        "veredito_sentinela": veredito,
        "funcionalidades": extracao["funcionalidades"],
        "criterios": extracao["criterios"],
        "erros_sintaxe": extracao["erros_sintaxe"],
        "problemas": problemas,
        "interpelacoes": interpelacoes,
        "custo_medido": {
            "total_fichas": custo_medido.get("total_fichas"),
            "total_custo_usd": custo_medido.get("total_custo_usd"),
            "medicao_completa": bool(custo_medido.get("medicao_completa", False)),
        },
        "elapsed_ms": elapsed_ms,
        "correcoes_aplicadas_automaticamente": False,
    }

    caminho_relatorio = f"{pasta_relatorios.strip('/')}/{slug}/relatorio-analise.json"
    conteudo = json.dumps(relatorio, ensure_ascii=False, indent=2) + "\n"
    json.loads(conteudo)
    gravar_porteiro(caminho_relatorio, conteudo)
    return {
        "ok": True,
        "caminho_relatorio": caminho_relatorio,
        "relatorio": relatorio,
    }


def aprovar_correcao_para_rodada(
    *,
    relatorio_analise: Dict[str, Any],
    problemas_aprovados_ids: Sequence[str],
    aprovado_dono: bool,
    gravar_porteiro: Callable[[str, str], Any],
    pasta_rodadas: str = "rodadas_correcao",
) -> Dict[str, Any]:
    """
    Transforma correções selecionadas do relatório em uma nova rodada de construção
    com a especificação atualizada. Recusa fechada sem aprovação explícita do dono.
    """
    if not aprovado_dono:
        raise PermissionError(
            "Recusa fechada: correção só entra com aprovação explícita do dono."
        )
    if not callable(gravar_porteiro):
        raise PermissionError("Escrita da rodada de correção exige a porta do Porteiro.")

    ids_alvo = {str(i).strip() for i in problemas_aprovados_ids if str(i).strip()}
    if not ids_alvo:
        raise ValueError("Selecione ao menos um problema aprovado para corrigir.")

    disponiveis = {p["id"]: p for p in relatorio_analise.get("problemas", [])}
    desconhecidos = sorted(ids_alvo - set(disponiveis.keys()))
    if desconhecidos:
        raise KeyError(f"Problema(s) não encontrado(s) no relatório: {', '.join(desconhecidos)}")

    selecionados = [disponiveis[i] for i in sorted(ids_alvo)]
    slug = str(relatorio_analise.get("slug") or "app").strip()
    pacote = {
        "tipo": "rodada_correcao_de_analise",
        "slug": slug,
        "aprovado_dono": True,
        "digest_origem": relatorio_analise.get("digest_snapshot"),
        "problemas_aprovados": selecionados,
        "especificacao_atualizada": True,
    }

    caminho = f"{pasta_rodadas.strip('/')}/{slug}/pacote-correcao.json"
    conteudo = json.dumps(pacote, ensure_ascii=False, indent=2) + "\n"
    json.loads(conteudo)
    gravar_porteiro(caminho, conteudo)
    return {
        "ok": True,
        "caminho_pacote": caminho,
        "pacote": pacote,
    }
