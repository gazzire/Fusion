#!/usr/bin/env python3
"""Vigia local: segundo gatilho do Cao de Guarda, fora do agendamento da plataforma.

Roda na maquina do dono. Le o estado do repositorio pela interface publica do GitHub e,
havendo trabalho parado, dispara o fluxo cao-de-guarda.yml (workflow_dispatch). Quem age
continua sendo o Cao de Guarda, com os tetos dele: o vigia so o acorda.

Regras:
- o unico POST que o vigia faz e o disparo do Cao de Guarda: nunca cancela nada, nem
  trabalho em fila nem em andamento;
- tetos: os mesmos do Cao (tempo por trabalho, parada apos MAX_REDISPAROS falhas
  seguidas, espera crescente BACKOFF_MIN);
- janela de guarda: nao dispara se o Cao ja rodou ou esta na fila dentro da janela
  (inclusive pelo agendamento da plataforma), nem duas vezes na janela no mesmo processo;
- interface que nao responde: ausencia declarada, nenhum disparo com leitura pela metade;
- credencial: GITHUB_TOKEN (ou GH_TOKEN) do ambiente; nunca gravada nem impressa.

Uso: python prototipo/vigia_local.py            (uma passagem)
     python prototipo/vigia_local.py --intervalo 300   (a cada 5 minutos, ate Ctrl+C)

Saida da passagem unica: 0 decidiu (disparou ou nao, com motivo), 1 ausencia declarada ou
disparo recusado, 2 recusa de configuracao (sem credencial). Biblioteca padrao apenas.
"""
import argparse
import importlib.util
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
API = "https://api.github.com"
FLUXO_DO_CAO = "cao-de-guarda.yml"
JANELA_GUARDA_MIN = 10


class InterfaceMuda(Exception):
    """A interface nao respondeu: nada se decide sobre leitura incompleta."""


class SemCredencial(Exception):
    pass


def _abrir_padrao(metodo, url, cabecalhos, corpo):
    pedido = urllib.request.Request(url, data=corpo, method=metodo, headers=cabecalhos)
    try:
        with urllib.request.urlopen(pedido, timeout=20) as resposta:
            return resposta.status, resposta.read().decode("utf-8")
    except urllib.error.HTTPError as erro:
        return erro.code, ""


def _carregar_cao(repositorio, token):
    """O modulo do Cao de Guarda, para usar os mesmos tetos e a mesma regra de
    pendencia. Ele le o ambiente ao ser importado; o ambiente e restaurado."""
    antes = {k: os.environ.get(k) for k in ("GITHUB_REPOSITORY", "GITHUB_TOKEN")}
    os.environ.update(GITHUB_REPOSITORY=repositorio, GITHUB_TOKEN=token)
    try:
        spec = importlib.util.spec_from_file_location("_cao_do_vigia", RAIZ / "kernel/watchdog.py")
        cao = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cao)
        return cao
    finally:
        for chave, valor in antes.items():
            if valor is None:
                os.environ.pop(chave, None)
            else:
                os.environ[chave] = valor


class Vigia:
    def __init__(self, ambiente=None, abrir=None, agora=None, janela_min=JANELA_GUARDA_MIN,
                 dizer=print):
        ambiente = os.environ if ambiente is None else ambiente
        self._token = (ambiente.get("GITHUB_TOKEN") or ambiente.get("GH_TOKEN") or "").strip()
        if not self._token:
            raise SemCredencial("recusa sem_credencial: defina GITHUB_TOKEN no ambiente")
        self.repositorio = ambiente.get("GITHUB_REPOSITORY") or "gazzire/fusion"
        self.ramo_do_fluxo = ambiente.get("FUSION_VIGIA_REF") or "main"
        self.abrir = abrir or _abrir_padrao
        self.agora = agora or (lambda: datetime.now(timezone.utc))
        self.janela_min = janela_min
        self._dizer = dizer
        self._ultimo_disparo = None
        self.cao = _carregar_cao(self.repositorio, self._token)
        self.cao.gh = self._gh

    def dizer(self, linha):
        self._dizer(linha.replace(self._token, "[credencial-omitida]"))

    def _gh(self, metodo, caminho, corpo=None):
        cabecalhos = {"Accept": "application/vnd.github+json", "User-Agent": "fusion-vigia-local",
                      "Authorization": "Bearer " + self._token}
        dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
        url = "%s/repos/%s%s" % (API, self.repositorio, caminho)
        try:
            estado, texto = self.abrir(metodo, url, cabecalhos, dados)
        except OSError as erro:
            raise InterfaceMuda("%s %s: %s" % (metodo, caminho, type(erro).__name__))
        if estado == 404 and metodo == "GET" and caminho.startswith("/contents/"):
            return {"_error": "HTTP 404"}  # arquivo ausente e resposta, nao silencio
        if not 200 <= estado < 300:
            raise InterfaceMuda("%s %s: HTTP %s" % (metodo, caminho, estado))
        if not texto:
            return {"_ok": True}
        try:
            return json.loads(texto)
        except ValueError:
            raise InterfaceMuda("%s %s: resposta ilegivel" % (metodo, caminho))

    def _minutos(self, iso):
        instante = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        return (self.agora() - instante).total_seconds() / 60.0

    def motivo_de_disparo(self):
        """(motivo, detalhe). motivo None = nada a fazer (detalhe diz por que)."""
        cao = self.cao
        ramo = cao.TARGET_BRANCH
        runs = self._gh("GET", "/actions/runs?branch=%s&per_page=30" % ramo).get("workflow_runs", [])
        vivas = [r for r in runs if r.get("status") in ("in_progress", "queued", "waiting")
                 and not str(r.get("path", "")).endswith(FLUXO_DO_CAO)]
        for r in vivas:
            if r.get("status") != "in_progress":
                continue
            trabalhos = self._gh("GET", "/actions/runs/%s/jobs" % r["id"]).get("jobs", [])
            for t in trabalhos:
                if t.get("status") == "in_progress" and t.get("started_at"):
                    idade, teto = self._minutos(t["started_at"]), cao.limite_para_job(t.get("name", ""))
                    if idade > teto:
                        return "execucao_travada", "run=%s job=%s %.0fm > teto %dm" % (
                            r["id"], t.get("name", ""), idade, teto)
        if vivas:
            return None, "%d execucao(oes) viva(s) dentro do teto" % len(vivas)
        situacao = cao.situacao_do_pacote(ramo)
        if situacao and situacao["estado"] == "ausente":
            return "pacote_pendente", "tarefa %s sem resultado" % situacao["tarefa"]
        if situacao and situacao["estado"] != "resolvido":
            return None, "pendente_%s: o Cao ja declara e nao redispara; precisa de gente" % situacao["estado"]
        estado = cao.ler_estado_ciclo(ramo, cao.STATE_FILE_PATH)
        if estado in cao.ESTADOS_AGUARDANDO_ATAQUE:
            return "ataque_pendente", "estado %s sem execucao viva" % estado
        return None, "sem pendencia (estado %s)" % estado

    def guarda(self):
        """Motivo para NAO disparar agora, ou None."""
        if self._ultimo_disparo and (self.agora() - self._ultimo_disparo).total_seconds() < self.janela_min * 60:
            return "janela_de_guarda: ja disparei ha menos de %dm" % self.janela_min
        runs = self._gh("GET", "/actions/workflows/%s/runs?per_page=10" % FLUXO_DO_CAO).get("workflow_runs", [])
        if any(r.get("status") in ("in_progress", "queued", "waiting") for r in runs):
            return "janela_de_guarda: o Cao ja esta na fila ou rodando"
        falhas = 0
        for r in runs:
            if r.get("conclusion") in ("failure", "cancelled", "timed_out"):
                falhas += 1
            else:
                break
        if runs:
            desde = self._minutos(runs[0].get("updated_at") or runs[0].get("created_at"))
            if falhas >= self.cao.MAX_REDISPAROS:
                return "parada_declarada: %d falhas seguidas do Cao (teto %d)" % (falhas, self.cao.MAX_REDISPAROS)
            espera = self.janela_min
            if falhas:
                espera = max(espera, self.cao.BACKOFF_MIN[min(falhas, len(self.cao.BACKOFF_MIN)) - 1])
            if desde < espera:
                return "janela_de_guarda: o Cao rodou ha %.0fm (espera %dm)" % (desde, espera)
        return None

    def passagem(self):
        try:
            motivo, detalhe = self.motivo_de_disparo()
            if motivo is None:
                self.dizer("[VIGIA] sem disparo: %s" % detalhe)
                return 0
            impedimento = self.guarda()
            if impedimento:
                self.dizer("[VIGIA] sem disparo (%s; %s): %s" % (motivo, detalhe, impedimento))
                return 0
            # marca antes: disparo sem resposta pode ter chegado; nao duplicar
            self._ultimo_disparo = self.agora()
            self._gh("POST", "/actions/workflows/%s/dispatches" % FLUXO_DO_CAO, {"ref": self.ramo_do_fluxo})
            self.dizer("[VIGIA] disparo motivo=%s (%s) em %s" % (motivo, detalhe, self.ramo_do_fluxo))
            return 0
        except InterfaceMuda as erro:
            self.dizer("[VIGIA] ausencia declarada: interface_nao_respondeu (%s)" % erro)
            return 1
        except (KeyError, ValueError, TypeError, AttributeError) as erro:
            self.dizer("[VIGIA] ausencia declarada: resposta_inesperada (%s)" % type(erro).__name__)
            return 1


def main(argv=None, ambiente=None, abrir=None, dormir=time.sleep, dizer=print):
    ap = argparse.ArgumentParser(description="Vigia local do Cao de Guarda")
    ap.add_argument("--intervalo", type=int, default=0, help="segundos entre passagens; 0 = uma so")
    a = ap.parse_args(argv)
    try:
        vigia = Vigia(ambiente=ambiente, abrir=abrir, dizer=dizer)
    except SemCredencial as erro:
        dizer("[VIGIA] %s" % erro)
        return 2
    while True:
        codigo = vigia.passagem()
        if a.intervalo <= 0:
            return codigo
        try:
            dormir(max(a.intervalo, 60))
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    sys.exit(main())
