"""Comando fusion: do pedido ao programa testado. Liga quando você manda e termina sozinho."""

import sys
from pathlib import Path

AJUDA = """Gift FUSION: uma inteligência constrói, outra tenta quebrar, e o computador decide rodando os testes.

  fusion                         conversa: pergunta a ideia, mostra a especificação e pede sua aprovação
  fusion criar "<ideia>"         o mesmo, já com a ideia
      --pasta <pasta>            onde entregar (padrão: aqui)
      --aprovar                  aprova a especificação sem perguntar
      --tipo web|programa        site e aplicativo, ou programa de terminal (padrão: web, se houver navegador)
  fusion skills ["<ideia>"]      métodos prontos que acompanham o app (--atualizar baixa os novos)
  fusion pedir <arquivo> <texto> escreve a especificação num arquivo; fusion criar --conversa <arquivo> constrói
  fusion instalar                põe o botão de start no seu repositório do GitHub

Chaves, no seu ambiente, de pelo menos duas famílias:
  MISTRAL_API_KEY, GEMINI_API_KEY, GROQ_API_KEY, OPENROUTER_API_KEY, CLAUDE_CODE_OAUTH_TOKEN"""


def _cmd_criar(args):
    from . import fabrica

    pasta, aprovado, tipo, conversa, partes = ".", False, "", "", []
    args = list(args)
    while args:
        a = args.pop(0)
        if a == "--aprovar":
            aprovado = True
        elif a == "--pasta" and args:
            pasta = args.pop(0)
        elif a == "--tipo" and args and args[0] in fabrica.OFICINAS:
            tipo = args.pop(0)
        elif a == "--conversa" and args:
            conversa = args.pop(0)
        elif a.startswith("--"):
            print(AJUDA, file=sys.stderr)
            return 2
        else:
            partes.append(a)
    if conversa:
        rel = fabrica.construir_aprovado(conversa, pasta)
    else:
        rel = fabrica.conversar(" ".join(partes), pasta, aprovado, tipo)
    if rel is None:
        return 0
    return {fabrica.PRONTO: 0, fabrica.REPROVADO: 1}.get(rel["veredito"], 3)


def _cmd_pedir(args):
    """Usado pelo botão do GitHub: escreve a especificação num arquivo, para a pessoa aprovar."""
    from . import fabrica

    if len(args) < 2:
        print("Uso: fusion pedir <arquivo> <texto> [web|programa]", file=sys.stderr)
        return 2
    tipo = args[2] if len(args) > 2 and args[2] in fabrica.OFICINAS else ""
    print(fabrica.pedir_por_escrito(args[0], args[1], tipo)["nome"])
    return 0


def _cmd_skills(args):
    from . import skills

    if args == ["--atualizar"]:
        print(f"{skills.atualizar()} skills baixadas e conferidas.")
        return 0
    if args and args[0].startswith("--"):
        print('Uso: fusion skills ["<o que você quer criar>"] | fusion skills --atualizar', file=sys.stderr)
        return 2
    fichas, aviso = skills.carregar()
    if aviso:
        print(aviso, file=sys.stderr)
    if not args:
        for f in sorted(fichas, key=lambda f: (f.get("area", ""), f["id"])):
            print(f"{f['id']}  {f.get('area', '')}: {f['titulo']}")
        print(f'{len(fichas)} skills. Para ver as que servem à sua ideia: fusion skills "<ideia>"')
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


def _cmd_instalar(args):
    if not Path(".git").is_dir():
        print("Rode dentro da pasta do seu repositório (não achei .git aqui).", file=sys.stderr)
        return 1
    destino = Path(".github/workflows/fusion.yml")
    if destino.exists():
        print(f"{destino} já existe. Nada foi mudado.")
        return 0
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(Path(__file__).with_name("fluxo.yml").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"""Criado {destino}. Falta:
  1. Enviar esse arquivo para o GitHub (git add, commit e push na branch principal).
  2. Em Settings, Secrets and variables, Actions, criar as suas chaves com os nomes de: fusion --help
  3. Dar o start em Actions, Gift FUSION, Run workflow, escrevendo a ideia.""")
    return 0


COMANDOS = {"criar": _cmd_criar, "pedir": _cmd_pedir, "skills": _cmd_skills, "instalar": _cmd_instalar}


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in ("-h", "--help", "help", "ajuda"):
        print(AJUDA)
        return 0
    from .biblioteca_ponte import PonteErro
    from .fabrica import FabricaErro
    from .modelos import SemInteligencia
    from .web import SemNavegador

    try:
        if not args:
            return _cmd_criar([])
        comando = COMANDOS.get(args[0])
        if comando is None:
            print(f"Não conheço o comando {args[0]!r}.\n\n{AJUDA}", file=sys.stderr)
            return 2
        return comando(args[1:])
    except (SemInteligencia, SemNavegador, FabricaErro, PonteErro) as exc:
        print(f"Parei: {exc}", file=sys.stderr)
        return 3
    except (EOFError, KeyboardInterrupt):
        print("\nEncerrado por você. Nada mais vai rodar.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
