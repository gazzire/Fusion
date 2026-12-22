"""Conversa com as inteligências do usuário, com as chaves do ambiente dele.

Cada provedor tem uma família. Quem testa nunca é da família de quem constrói:
o mesmo modelo repete o próprio erro. Só entram modelos gratuitos e o Claude da
assinatura do usuário (pelo comando claude). Biblioteca padrão somente.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

_OPENROUTER = "https://openrouter.ai/api/v1/chat/completions"
_GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
# (nome, família, variável da chave, endereço, modelo)
PROVEDORES = [
    ("mistral-codestral", "mistral", "MISTRAL_API_KEY", "https://api.mistral.ai/v1/chat/completions", "codestral-latest"),
    ("mistral-small", "mistral", "MISTRAL_API_KEY", "https://api.mistral.ai/v1/chat/completions", "mistral-small-latest"),
    ("gemini-flash-lite", "google", "GEMINI_API_KEY", _GEMINI, "gemini-3.5-flash-lite"),
    ("groq-gpt-oss", "openai", "GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
    ("openrouter-glm", "z-ai", "OPENROUTER_API_KEY", _OPENROUTER, "z-ai/glm-5.3:free"),
    ("openrouter-nemotron", "nvidia", "OPENROUTER_API_KEY", _OPENROUTER, "nvidia/nemotron-3-ultra-550b-a55b:free"),
    ("openrouter-gemma", "google", "OPENROUTER_API_KEY", _OPENROUTER, "google/gemma-4-31b-it:free"),
    ("claude", "anthropic", "CLAUDE_CODE_OAUTH_TOKEN", "", ""),
]
ORDEM = {
    "especifica": ["mistral", "openai", "z-ai", "nvidia", "google", "anthropic"],
    "revisa": ["anthropic", "google", "nvidia", "z-ai", "openai", "mistral"],
    "constroi": ["mistral", "openai", "z-ai", "nvidia", "google", "anthropic"],
    "testa": ["anthropic", "google", "openai", "nvidia", "z-ai", "mistral"],
}
# Tela bonita e que funciona pede o construtor mais forte; quem testa continua sendo de outra família.
ORDEM_WEB = dict(ORDEM, constroi=["anthropic", "mistral", "z-ai", "nvidia", "google", "openai"],
                 testa=["nvidia", "z-ai", "google", "openai", "mistral", "anthropic"])
OPOSTOS = {"constroi": "testa", "testa": "constroi"}
MAX_SAIDA = 16000
SAIDA_CURTA = {"groq-gpt-oss": 5000}  # o limite gratuito dele por minuto conta o tamanho pedido


class SemInteligencia(Exception):
    """Nenhuma inteligência do papel respondeu. Não é defeito do projeto."""


class Equipe:
    """Escolhe quem responde em cada papel e mede chamadas, fichas e tempo."""

    def __init__(self, ambiente=None, abrir=urllib.request.urlopen, max_chamadas=40, avisar=print):
        self.ambiente = dict(os.environ if ambiente is None else ambiente)
        self.abrir, self.max_chamadas, self.avisar = abrir, max_chamadas, avisar
        self.ordem = ORDEM
        self.provedores = list(PROVEDORES)
        self.familia = {}
        self.chamadas = []
        self.fora = set()

    def disponiveis(self, papel):
        outras = {self.familia.get(OPOSTOS.get(papel))} - {None}
        lista = [p for p in self.provedores if self.ambiente.get(p[2]) and p[0] not in self.fora and p[1] not in outras
                 and (p[0] != "claude" or shutil.which("claude", path=self.ambiente.get("PATH")))]
        preferida = self.familia.get(papel)
        ordem = self.ordem.get(papel, ORDEM["constroi"])
        # família nova entra no fim, antes só da última da lista
        return sorted(lista, key=lambda p: (p[1] != preferida, ordem.index(p[1]) if p[1] in ordem else len(ordem) - 1.5))

    def renovar_gratuitos(self):
        """O OpenRouter tira e põe modelos gratuitos toda semana. Usa os que existem hoje."""
        if not self.ambiente.get("OPENROUTER_API_KEY"):
            return
        try:
            with self.abrir(urllib.request.Request("https://openrouter.ai/api/v1/models", headers={"User-Agent": "gift-fusion/0.2"}), timeout=20) as r:
                lista = json.loads(r.read().decode("utf-8"))["data"]
            livres = {m["id"]: m for m in lista if str(m.get("id", "")).endswith(":free") and (m.get("context_length") or 0) >= 60000
                      and ((m.get("top_provider") or {}).get("max_completion_tokens") or 32000) >= 8000
                      and "text" in ((m.get("architecture") or {}).get("output_modalities") or ["text"])}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return
        if not livres:
            return
        fixos = [p for p in self.provedores if p[2] != "OPENROUTER_API_KEY" or p[4] in livres]
        ja = {p[4] for p in fixos}
        donos = {"mistralai": "mistral", "meta-llama": "meta"}
        novos = []
        for m in sorted(livres.values(), key=lambda m: -(m.get("created") or 0)):
            dono = m["id"].split("/")[0]
            familia = donos.get(dono, dono)
            if m["id"] not in ja and familia != "openrouter" and familia not in {p[1] for p in novos} and len(novos) < 5:
                novos.append((m["id"][:-5], familia, "OPENROUTER_API_KEY", _OPENROUTER, m["id"]))
        self.provedores = fixos + novos

    def conferir(self):
        """Precisa de duas famílias antes de gastar qualquer chamada."""
        self.renovar_gratuitos()
        familias = {p[1] for p in self.disponiveis("")}
        if len(familias) < 2:
            raise SemInteligencia(
                "preciso de chaves de duas famílias diferentes. Achei: %s. Defina duas destas: %s" % (
                    ", ".join(sorted(familias)) or "nenhuma",
                    ", ".join(dict.fromkeys(p[2] for p in PROVEDORES))))
        return familias

    def pedir(self, papel, sistema, pedido, validar):
        """Devolve validar(texto). Resposta fora do formato passa para o próximo."""
        erros = []
        for tentativa in range(2):
            for p in self.disponiveis(papel):
                if len(self.chamadas) >= self.max_chamadas:
                    raise SemInteligencia("limite de %d chamadas atingido" % self.max_chamadas)
                inicio = time.monotonic()
                registro = {"papel": papel, "quem": p[0], "ok": False, "fichas": 0}
                self.chamadas.append(registro)
                try:
                    texto, registro["fichas"] = self._chamar(p, sistema, pedido)
                    resultado = validar(texto)
                    registro["ok"] = True
                    self.familia[papel] = p[1]
                    return resultado
                except urllib.error.HTTPError as exc:
                    erros.append("%s: HTTP %d" % (p[0], exc.code))
                    if exc.code in (400, 401, 402, 403, 404, 413):
                        self.fora.add(p[0])
                except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.SubprocessError) as exc:
                    erros.append("%s: %s" % (p[0], str(exc)[:120] or type(exc).__name__))
                finally:
                    registro["segundos"] = round(time.monotonic() - inicio, 1)
                self.avisar("   %s não serviu (%s)" % (p[0], erros[-1].split(": ", 1)[1][:80]))
        raise SemInteligencia("ninguém respondeu no papel %r: %s" % (papel, "; ".join(erros[-6:]) or "sem chave"))

    def _chamar(self, p, sistema, pedido):
        nome, _, chave, endereco, modelo = p
        if nome == "claude":
            ambiente = {k: self.ambiente[k] for k in ("PATH", "HOME", "CLAUDE_CODE_OAUTH_TOKEN") if k in self.ambiente}
            with tempfile.TemporaryDirectory() as vazia:
                r = subprocess.run(["claude", "-p", "--output-format", "json", "--tools", "", "--setting-sources", "",
                                    "--strict-mcp-config", "--no-session-persistence",
                                    "--system-prompt", sistema], input=pedido, capture_output=True, text=True,
                                   timeout=420, env=ambiente, cwd=vazia)
            if r.returncode:
                raise ValueError("claude saiu com %d: %s" % (r.returncode, (r.stderr or r.stdout)[-160:]))
            dados = json.loads(r.stdout)
            uso = dados.get("usage") or {}
            return dados["result"], int(uso.get("input_tokens", 0)) + int(uso.get("output_tokens", 0))
        corpo = {"model": modelo, "max_tokens": SAIDA_CURTA.get(nome, MAX_SAIDA), "temperature": 0.2,
                 "messages": [{"role": "system", "content": sistema}, {"role": "user", "content": pedido}]}
        req = urllib.request.Request(endereco, data=json.dumps(corpo).encode("utf-8"), headers={
            "Authorization": "Bearer " + self.ambiente[chave], "Content-Type": "application/json",
            "User-Agent": "gift-fusion/0.2"})
        with self.abrir(req, timeout=240) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))
        escolha = dados["choices"][0]
        if escolha.get("finish_reason") == "length":
            raise ValueError("resposta cortada no limite de tamanho")
        texto = escolha["message"]["content"]
        if not isinstance(texto, str) or not texto.strip():
            raise ValueError("resposta vazia")
        return texto, int((dados.get("usage") or {}).get("total_tokens") or 0)
