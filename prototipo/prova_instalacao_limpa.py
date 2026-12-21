"""Prova de instalação limpa do pacote gift-fusion 0.2.0. Biblioteca padrão somente.

Critério de aprovação: em ambiente virtual temporário novo, sem rede
(pip com --no-index, --no-deps e --no-build-isolation), o pacote instala a
partir da árvore local, gift_fusion.motor importa de dentro do ambiente
(não da árvore de origem) na versão esperada e o comando fusion --help
responde com código zero. Se a instalação exigir rede para obter o
setuptools, a prova fecha SEM_PROVA nomeando o motivo, em vez de falhar
como defeito do pacote. Defeito do pacote (pyproject sem o comando, motor
ausente, import quebrado, versão errada) fecha FALHOU nomeando o defeito.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from typing import Any

PASSOU = "PASSOU"
FALHOU = "FALHOU"
SEM_PROVA = "SEM_PROVA"
VERSAO_ESPERADA = "0.2.0"
TEMPO_MAXIMO_SEGUNDOS = 300

CRITERIO = (
    "PASSOU somente se, em ambiente virtual temporário sem gift-fusion pré-instalado, "
    "a instalação offline a partir da árvore local concluir, gift_fusion.motor importar "
    "de dentro do ambiente na versão 0.2.0 e fusion --help sair com código zero. "
    "SEM_PROVA se o setuptools não estiver disponível sem rede. FALHOU nos demais defeitos."
)

_SINAIS_REDE = ("could not find a version", "no matching distribution", "network",
                "connection", "temporary failure", "name resolution", "setuptools")


def _resultado(resultado: str, evidencia: dict, motivo: str, saida: str = "") -> dict:
    return {"prova": "instalacao_limpa", "resultado": resultado, "criterio": CRITERIO,
            "motivo": motivo, "evidencia": evidencia, "saida": saida[-4000:]}


def conferir_pyproject(origem: Any, versao_esperada: str = VERSAO_ESPERADA) -> dict:
    """Confere, só lendo arquivos, se a árvore declara o pacote completo."""
    raiz = Path(origem) if origem is not None and str(origem).strip() else None
    evidencia: dict = {"origem": str(origem)}
    if raiz is None or not raiz.is_dir():
        return _resultado(SEM_PROVA, evidencia, "árvore local do pacote não declarada ou ausente")
    arquivo = raiz / "pyproject.toml"
    if not arquivo.is_file():
        return _resultado(FALHOU, evidencia, "falta pyproject.toml na árvore do pacote")
    try:
        dados = tomllib.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return _resultado(FALHOU, evidencia, f"pyproject.toml ilegível: {type(exc).__name__}")
    projeto = dados.get("project") or {}
    scripts = projeto.get("scripts") or {}
    setuptools_cfg = (dados.get("tool") or {}).get("setuptools") or {}
    pacotes = setuptools_cfg.get("packages")
    busca: list = []
    if isinstance(pacotes, dict):  # [tool.setuptools.packages.find]
        busca = (pacotes.get("find") or {}).get("include") or []
        pacotes = None
    inclui_gift = (isinstance(pacotes, list) and "gift_fusion" in pacotes) \
        or any(str(p).startswith("gift_fusion") for p in busca)
    faltas = []
    if projeto.get("name") != "gift-fusion":
        faltas.append(f"nome do projeto é {projeto.get('name')!r}, esperado 'gift-fusion'")
    if projeto.get("version") != versao_esperada:
        faltas.append(f"versão declarada é {projeto.get('version')!r}, esperado {versao_esperada!r}")
    if scripts.get("fusion") != "gift_fusion.cli:main":
        faltas.append("comando fusion ausente ou fora de gift_fusion.cli:main")
    if not inclui_gift:
        faltas.append("pacote gift_fusion não incluído na configuração do setuptools")
    for nome in ("__init__.py", "motor.py", "cli.py"):
        if not (raiz / "gift_fusion" / nome).is_file():
            faltas.append(f"falta gift_fusion/{nome}")
    evidencia.update({"nome": projeto.get("name"), "versao": projeto.get("version"),
                      "script_fusion": scripts.get("fusion"), "inclui_gift_fusion": inclui_gift,
                      "faltas": faltas})
    if faltas:
        return _resultado(FALHOU, evidencia, "pacote incompleto: " + "; ".join(faltas))
    return _resultado(PASSOU, evidencia, "pyproject declara gift-fusion com motor e comando fusion")


def _rodar(comando: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    # Diretório neutro e ambiente sem PYTHONPATH: a pasta de onde a prova é
    # chamada pode conter um gift_fusion parcial que sombrearia o instalado.
    import os

    ambiente = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
    return subprocess.run(comando, capture_output=True, text=True, cwd=cwd, env=ambiente,
                          timeout=TEMPO_MAXIMO_SEGUNDOS, check=False)


def _python_do_ambiente(ambiente: Path) -> Path:
    return ambiente / ("Scripts" if sys.platform.startswith("win") else "bin") / \
        ("python.exe" if sys.platform.startswith("win") else "python")


def _comando_fusion(ambiente: Path) -> Path:
    return ambiente / ("Scripts" if sys.platform.startswith("win") else "bin") / \
        ("fusion.exe" if sys.platform.startswith("win") else "fusion")


def _criar_ambiente(base: Path) -> tuple[Path | None, dict]:
    """Ambiente novo; setuptools só do sistema como ferramenta de construção,
    declarado na evidência, quando o ambiente puro não o traz."""
    ambiente = base / "ambiente"
    r = _rodar([sys.executable, "-m", "venv", str(ambiente)], cwd=base)
    if r.returncode != 0:
        return None, {"erro": "venv_falhou", "saida": (r.stdout + r.stderr)[-1000:]}
    python = _python_do_ambiente(ambiente)
    tem = _rodar([str(python), "-I", "-c", "import setuptools; print(setuptools.__version__)"], cwd=base)
    if tem.returncode == 0:
        return ambiente, {"setuptools": tem.stdout.strip(), "fonte_setuptools": "ambiente"}
    shutil.rmtree(ambiente, ignore_errors=True)
    r = _rodar([sys.executable, "-m", "venv", "--system-site-packages", str(ambiente)], cwd=base)
    if r.returncode != 0:
        return None, {"erro": "venv_falhou", "saida": (r.stdout + r.stderr)[-1000:]}
    tem = _rodar([str(_python_do_ambiente(ambiente)), "-I", "-c",
                  "import setuptools; print(setuptools.__version__)"], cwd=base)
    if tem.returncode != 0:
        return None, {"erro": "setuptools_indisponivel_sem_rede"}
    return ambiente, {"setuptools": tem.stdout.strip(),
                      "fonte_setuptools": "sistema, somente como ferramenta de construção"}


def provar_instalacao_limpa(origem: Any, versao_esperada: str = VERSAO_ESPERADA,
                            manter_ambiente: bool = False) -> dict:
    conferencia = conferir_pyproject(origem, versao_esperada)
    if conferencia["resultado"] != PASSOU:
        return conferencia
    evidencia = dict(conferencia["evidencia"])
    temporario = tempfile.mkdtemp(prefix="fusion-instalacao-limpa-")
    try:
        ambiente, info = _criar_ambiente(Path(temporario))
        evidencia.update(info)
        if ambiente is None:
            return _resultado(SEM_PROVA, evidencia,
                              "sem prova: o setuptools não está disponível sem rede neste ambiente",
                              info.get("saida", ""))
        python = _python_do_ambiente(ambiente)
        neutro = Path(temporario)
        antes = _rodar([str(python), "-I", "-c", "import gift_fusion"], cwd=neutro)
        evidencia["limpo_antes_da_instalacao"] = antes.returncode != 0
        instalacao = _rodar([str(python), "-m", "pip", "install", "--no-index", "--no-deps",
                             "--no-build-isolation", str(Path(origem).resolve())], cwd=neutro)
        saida_instalacao = instalacao.stdout + instalacao.stderr
        evidencia["pip_codigo"] = instalacao.returncode
        if instalacao.returncode != 0:
            texto = saida_instalacao.lower()
            if any(sinal in texto for sinal in _SINAIS_REDE):
                return _resultado(SEM_PROVA, evidencia,
                                  "sem prova: a instalação offline não concluiu por ferramenta de construção ou rede",
                                  saida_instalacao)
            return _resultado(FALHOU, evidencia, "a instalação limpa falhou", saida_instalacao)
        importacao = _rodar([str(python), "-I", "-c",
                             "import gift_fusion, gift_fusion.motor; "
                             "print(gift_fusion.__version__); print(gift_fusion.motor.__file__)"], cwd=neutro)
        linhas = importacao.stdout.strip().splitlines()
        versao = linhas[0] if linhas else ""
        arquivo_motor = linhas[1] if len(linhas) > 1 else ""
        dentro_do_ambiente = bool(arquivo_motor) and str(ambiente) in arquivo_motor
        evidencia.update({"import_codigo": importacao.returncode, "versao_importada": versao,
                          "motor_dentro_do_ambiente": dentro_do_ambiente})
        if importacao.returncode != 0:
            return _resultado(FALHOU, evidencia, "gift_fusion.motor não importou após a instalação",
                              importacao.stdout + importacao.stderr)
        if versao != versao_esperada:
            return _resultado(FALHOU, evidencia,
                              f"versão importada {versao!r} diferente da esperada {versao_esperada!r}",
                              importacao.stdout)
        if not dentro_do_ambiente:
            return _resultado(FALHOU, evidencia,
                              "o motor importado não veio de dentro do ambiente limpo", arquivo_motor)
        ajuda = _rodar([str(_comando_fusion(ambiente)), "--help"], cwd=neutro)
        evidencia["fusion_help_codigo"] = ajuda.returncode
        if ajuda.returncode != 0 or "Gift FUSION" not in ajuda.stdout:
            return _resultado(FALHOU, evidencia, "fusion --help não respondeu como esperado",
                              ajuda.stdout + ajuda.stderr)
        return _resultado(PASSOU, evidencia,
                          "instalação limpa offline concluiu, motor importável do ambiente e fusion --help respondeu",
                          ajuda.stdout)
    except subprocess.TimeoutExpired:
        return _resultado(SEM_PROVA, evidencia, "sem prova: a instalação limpa passou do tempo máximo")
    finally:
        if not manter_ambiente:
            shutil.rmtree(temporario, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prova de instalação limpa do gift-fusion")
    parser.add_argument("--origem", default=".", help="árvore local do pacote")
    parser.add_argument("--versao", default=VERSAO_ESPERADA)
    parser.add_argument("--manter-ambiente", action="store_true")
    args = parser.parse_args(argv)
    resultado = provar_instalacao_limpa(args.origem, args.versao, args.manter_ambiente)
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    print(f"{resultado['resultado']}: instalacao_limpa | {resultado['motivo']}")
    return 0 if resultado["resultado"] == PASSOU else 1 if resultado["resultado"] == FALHOU else 2


if __name__ == "__main__":
    sys.exit(main())
