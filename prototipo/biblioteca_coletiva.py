"""
Camada Coletiva da Biblioteca — FUSION (fora do Drive pessoal de qualquer usuário).
Biblioteca padrão somente. Nenhuma peça nova além das seis.

Invariantes:
- Fichas compartilhadas por problema, com proveniência completa (origem, rodada, prova).
- Busca por problema devolve as fichas ativas com a evidência.
- Nada entra sem julgamento da Sentinela com prova executável.
- Leitura pública; escrita só pela porta do Porteiro.
- Nenhum dado pessoal do usuário entra (bloqueio determinístico de PII/caminhos pessoais/segredos).
- Ficha reprovada depois sai da busca pública com registro obrigatório do motivo.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

_PADROES_DADO_PESSOAL = (
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("cpf", re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")),
    ("telefone", re.compile(r"\b(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}-?\d{4}\b")),
    ("token_api", re.compile(r"\b(?:sk-[A-Za-z0-9_\-]{8,}|ghp_[A-Za-z0-9]{10,}|github_pat_[A-Za-z0-9_]{10,})\b")),
    ("caminho_pessoal", re.compile(r"(?:C:\\Users\\[^\\\s]+|/Users/[^/\s]+|/home/[^/\s]+|drive\.google\.com)", re.IGNORECASE)),
)


def _agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _detectar_dados_pessoais(texto: str) -> List[str]:
    achados: List[str] = []
    for nome, pat in _PADROES_DADO_PESSOAL:
        if pat.search(texto or ""):
            achados.append(nome)
    return achados


def _digest_ficha(problema: str, solucao: str, origem: str, rodada: str, prova: str) -> str:
    base = json.dumps(
        {
            "problema": problema.strip(),
            "solucao": solucao.strip(),
            "origem": origem.strip(),
            "rodada": rodada.strip(),
            "prova": prova.strip(),
        },
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(base).hexdigest()[:16]


class BibliotecaColetiva:
    """
    Armazenamento coletivo em JSON (leitura pública, escrita exclusiva pelo Porteiro).
    """

    def __init__(self, arquivo_indice: Path) -> None:
        self.arquivo_indice = Path(arquivo_indice)
        self._dados: Dict[str, Any] = {"fichas": {}, "revogacoes": []}
        if self.arquivo_indice.exists():
            self._dados = json.loads(self.arquivo_indice.read_text(encoding="utf-8"))

    def _persistir_via_porteiro(self, gravar_porteiro: Callable[[Path, str], Any]) -> None:
        if not callable(gravar_porteiro):
            raise PermissionError("Escrita na camada coletiva exige a porta do Porteiro.")
        conteudo = json.dumps(self._dados, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        # Valida JSON antes de delegar ao Porteiro
        json.loads(conteudo)
        gravar_porteiro(self.arquivo_indice, conteudo)

    def registrar_ficha(
        self,
        *,
        problema: str,
        solucao: str,
        origem: str,
        rodada: str,
        prova: str,
        sentinela_aprovou: bool,
        prova_executavel: bool,
        gravar_porteiro: Callable[[Path, str], Any],
    ) -> Dict[str, Any]:
        """
        Registra uma ficha provada na camada coletiva.
        Recusa fechada se:
        - Sentinela não aprovou ou não há prova executável;
        - Faltam campos de proveniência;
        - Houver qualquer dado pessoal, segredo ou caminho pessoal/Drive.
        """
        if not sentinela_aprovou:
            raise PermissionError("Recusa fechada: ficha sem aprovação da Sentinela.")
        if not prova_executavel:
            raise ValueError("Recusa fechada: ficha sem prova executável.")

        prob = str(problema or "").strip()
        sol = str(solucao or "").strip()
        orig = str(origem or "").strip()
        rod = str(rodada or "").strip()
        prv = str(prova or "").strip()
        if not all((prob, sol, orig, rod, prv)):
            raise ValueError("Recusa fechada: problema, solucao, origem, rodada e prova são obrigatórios.")

        texto_completo = "\n".join((prob, sol, orig, rod, prv))
        pii = _detectar_dados_pessoais(texto_completo)
        if pii:
            raise ValueError(
                f"Recusa fechada: dado pessoal/sensível detectado ({', '.join(pii)})."
            )

        ficha_id = _digest_ficha(prob, sol, orig, rod, prv)
        ficha: Dict[str, Any] = {
            "id": ficha_id,
            "problema": prob,
            "solucao": sol,
            "proveniencia": {
                "origem": orig,
                "rodada": rod,
                "prova": prv,
                "julgado_sentinela": True,
                "prova_executavel": True,
                "registrado_em": _agora_iso(),
            },
            "ativa": True,
        }
        self._dados["fichas"][ficha_id] = ficha
        self._persistir_via_porteiro(gravar_porteiro)
        return dict(ficha)

    def buscar_por_problema(self, termo: str) -> List[Dict[str, Any]]:
        """
        Leitura pública: devolve apenas fichas ativas que correspondam ao termo do problema,
        junto com a proveniência e a evidência.
        """
        consulta = str(termo or "").strip().lower()
        if not consulta:
            return []
        resultados: List[Dict[str, Any]] = []
        for ficha in self._dados.get("fichas", {}).values():
            if not ficha.get("ativa", False):
                continue
            if consulta in str(ficha.get("problema", "")).lower():
                resultados.append(dict(ficha))
        return sorted(resultados, key=lambda f: f["id"])

    def revogar_ficha(
        self,
        *,
        ficha_id: str,
        motivo: str,
        autor_julgamento: str,
        gravar_porteiro: Callable[[Path, str], Any],
    ) -> Dict[str, Any]:
        """
        Remove uma ficha reprovada depois da busca pública, mantendo registro obrigatório do motivo.
        """
        motivo_limpo = str(motivo or "").strip()
        if not motivo_limpo:
            raise ValueError("Revogação exige motivo declarado.")
        autor_limpo = str(autor_julgamento or "").strip()
        if not autor_limpo:
            raise ValueError("Revogação exige autor_julgamento declarado.")

        ficha = self._dados.get("fichas", {}).get(ficha_id)
        if not ficha:
            raise KeyError(f"Ficha não encontrada: {ficha_id!r}")

        ficha["ativa"] = False
        evento = {
            "ficha_id": ficha_id,
            "motivo": motivo_limpo,
            "autor_julgamento": autor_limpo,
            "revogado_em": _agora_iso(),
        }
        ficha["revogacao"] = evento
        self._dados.setdefault("revogacoes", []).append(evento)
        self._persistir_via_porteiro(gravar_porteiro)
        return dict(evento)


def gravador_atomico_porteiro_padrao(destino: Path, conteudo: str) -> None:
    """Auxiliar para testes/uso local quando já dentro do contexto do Porteiro."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(destino.name + f".{os.getpid()}.tmp")
    tmp.write_text(conteudo, encoding="utf-8")
    os.replace(tmp, destino)
