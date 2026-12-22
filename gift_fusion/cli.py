"""Gift FUSION command line entry point."""

import importlib.util
import json
import sys
from pathlib import Path


def _carregar_funcao(arquivo: Path, nome: str):
    from .motor import FuncaoInvalida

    if not arquivo.is_file():
        raise FuncaoInvalida(f"falta o arquivo {arquivo.name} na pasta da ideia")
    spec = importlib.util.spec_from_file_location(f"ciclo_{arquivo.stem}", arquivo)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    funcao = getattr(modulo, nome, None)
    if not callable(funcao):
        raise FuncaoInvalida(f"{arquivo.name} precisa definir a função {nome}")
    return funcao


def _cmd_nova_ideia(args):
    from . import motor

    if len(args) < 2:
        print("Uso: fusion nova-ideia <pasta> \"<ideia>\"", file=sys.stderr)
        return 2
    motor.criar_ideia(args[0], " ".join(args[1:]))
    print(f"Ideia criada na pasta {args[0]}. Veja o ponto com: fusion estado {args[0]}")
    return 0


def _cmd_estado(args):
    from . import motor

    print(motor.resumo(args[0] if args else ".")["texto"])
    return 0


def _cmd_rodada(args):
    from . import motor

    args = list(args)
    pasta = Path(args.pop(0) if args and not args[0].startswith("--") else ".")
    motor.ler_estado(pasta)
    ciclo = pasta / "ciclo"
    construtor = _carregar_funcao(ciclo / "construtor.py", "construir")
    julgador = _carregar_funcao(ciclo / "julgador.py", "julgar")
    arquivo_escopo = pasta / "escopo.json"
    if not arquivo_escopo.is_file():
        raise motor.EscopoNaoDeclarado("declare o escopo em escopo.json antes de rodar")
    try:
        escopo = json.loads(arquivo_escopo.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise motor.EscopoNaoDeclarado("o escopo.json está ilegível") from exc
    conjunto, impressao = None, None
    resto = args
    while resto:
        opcao = resto.pop(0)
        if opcao not in ("--conjunto", "--impressao") or not resto:
            print("Uso: fusion rodada [pasta] [--conjunto <arquivo>] [--impressao <sha256>]", file=sys.stderr)
            return 2
        valor = resto.pop(0)
        if opcao == "--conjunto":
            conjunto = Path(valor)
        else:
            impressao = valor
    if conjunto is not None:
        from . import conjunto_escondido as conjunto_mod

        try:
            conjunto.resolve().relative_to(pasta.resolve())
        except ValueError:
            pass
        else:
            raise conjunto_mod.CaminhoDentroDaIdeia("o conjunto escondido não pode ficar dentro da pasta da ideia")
    from . import skills

    fichas, aviso = skills.da_ideia(motor.ler_estado(pasta))
    if aviso:
        print(aviso, file=sys.stderr)
    registro = motor.executar_rodada(pasta, construtor, julgador, escopo=escopo, indice_fichas=fichas or None,
                                     conjunto=conjunto, impressao_conjunto=impressao)
    if registro["fichas"]:
        print(f"Skills usadas: {', '.join(registro['fichas'])}.")
    if registro["veredito"] == motor.APROVADO:
        try:
            skills.registrar_acerto(registro["fichas"])
        except skills.SkillsErro as exc:  # a rodada já fechou; a contagem é só um extra
            print(f"Aviso: {exc}", file=sys.stderr)
    print(f"Rodada {registro['numero']} fechada: {registro['veredito']}.")
    print(motor.resumo(pasta)["texto"])
    return 0


def _cmd_skills(args):
    from . import skills

    if args == ["--atualizar"]:
        print(f"{skills.atualizar()} skills baixadas e conferidas.")
        return 0
    if args and args[0].startswith("--"):
        print("Uso: fusion skills [\"<o que você quer criar>\"] | fusion skills --atualizar", file=sys.stderr)
        return 2
    fichas, aviso = skills.carregar()
    if aviso:
        print(aviso, file=sys.stderr)
    if not args:
        for f in sorted(fichas, key=lambda f: (f.get("area", ""), f["id"])):
            print(f"{f['id']}  {f.get('area', '')}: {f['titulo']}")
        print(f"{len(fichas)} skills. Para ver as que servem à sua ideia: fusion skills \"<ideia>\"")
        return 0
    escolhidas = skills.escolher(" ".join(args), fichas)
    if not escolhidas:
        print("Nenhuma skill desse assunto ainda. A ideia pode seguir sem elas.")
    for f in escolhidas:
        print(f"\n{f['id']}  {f['titulo']}")
        for n, passo in enumerate(f["passos"], 1):
            print(f"  {n}. {passo}")
        if f.get("cuidado"):
            print(f"  Cuidado: {f['cuidado']}")
        print(f"  Origem: {f.get('origem', '')} ({f.get('licenca', '')})")
    return 0


COMANDOS = {"skills": _cmd_skills, "nova-ideia": _cmd_nova_ideia, "estado": _cmd_estado, "rodada": _cmd_rodada}


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help", "help"):
        print("Gift FUSION: divergent rounds between artificial intelligences, judged by executable proof.")
        print("Commands: plant <seed.yaml> | status | merge <run_id> | nova-ideia <pasta> <ideia> | estado [pasta] | rodada [pasta] | skills [ideia]")
        return 0
    if args[0] == "status":
        print("No run found in this folder yet. Plant a seed first: fusion plant seed.yaml")
        return 0
    comando = COMANDOS.get(args[0])
    if comando is None:
        print(f"Unknown command: {args[0]}")
        return 2
    from .motor import ERROS_CONHECIDOS

    try:
        return comando(args[1:])
    except ERROS_CONHECIDOS as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    except Exception:
        print("Erro: o motor encontrou um problema inesperado e parou.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
