"""Biblioteca de skills do FUSION: empréstimo e devolução.

A Biblioteca Geral é a estante única. A executora pega a ficha emprestada
para uma rodada, usa o método e devolve com relatório de uso. O histórico
de uso fica gravado na ficha: funcionou ou falhou, onde foi aplicada e a
evidência. Empréstimo sem devolução quando a rodada fecha é atraso e vira
aviso para o dono.

Regras:
- Um empréstimo aberto por ficha por vez. Ficha emprestada não pode ser
  emprestada de novo até a devolução.
- A devolução exige resultado (funcionou ou falhou) e evidência no
  formato arquivo:linha ou comando executado.
- O histórico nunca apaga: cada devolução acrescenta um registro.
- A escolha de ficha segue a ordem de uso provado: mais acertos primeiro,
  depois mais usos, depois o código.

Endurecimento da rodada 011 (escapes E18 a E22):
- Toda escrita recarrega o arquivo antes de decidir e de gravar, de modo
  que duas instâncias sobre o mesmo arquivo não perdem escrita uma da
  outra: empréstimo concorrente da mesma ficha levanta ErroBiblioteca.
- O novo estado é montado numa cópia, gravado, e só então a memória é
  trocada. Falha de gravação deixa memória e disco como estavam, e a
  retentativa se comporta como se nada tivesse acontecido.
- Tipo de entrada e forma do arquivo são validados na entrada. Nenhuma
  exceção crua (TypeError, KeyError, JSONDecodeError) sai deste módulo:
  toda recusa vira ErroBiblioteca.
- A evidência é conferida por máquina: arquivo:linha precisa existir na
  árvore do repositório com a linha dentro do arquivo, e comando precisa
  trazer a saída registrada. Formato sozinho não vale como acerto.
- Registrar ficha existente só troca o campo informado: licença omitida
  preserva a anterior, e o histórico nunca é tocado pelo registro.

Endurecimento da rodada 012 (escapes E23 a E25, regra 21 do desenho):
- Reler antes de gravar não é trava: toda escrita roda dentro de uma
  seção crítica única (ler, decidir, gravar) sob trava exclusiva
  fcntl.flock num arquivo de trava ao lado do JSON, com prazo de
  espera; estourado o prazo, ErroBiblioteca. Sem fcntl, a escrita
  falha fechada: nunca grava sem trava.
- O arquivo temporário tem nome único por gravação (tempfile.mkstemp
  na mesma pasta), com fsync antes do os.replace e remoção em
  qualquer falha. Todo OSError de gravação e de leitura vira
  ErroBiblioteca encadeado; memória e disco seguem como estavam.
- Leitura que alimenta aviso ou decisão (atrasos, escolher) relê o
  disco antes de calcular: instância antiga enxerga empréstimo e
  acerto gravados por outra.
"""
import ast
import copy
import hashlib
import json
import os
import re
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

try:
    import fcntl
except ImportError:  # ambiente sem fcntl: escrita falha fechada
    fcntl = None

# Formato fechado da evidência, somente caracteres ASCII e fim de texto
# absoluto (\\Z, nunca $): quebra de linha final e dígito fora do ASCII
# não passam. Comando exige a saída registrada depois de "| saida:".
EVIDENCIA_RE = re.compile(
    r"^(?:[A-Za-z0-9_./-]+:[0-9]+|[A-Za-z0-9_./-]+::[A-Za-z0-9_.]+#[0-9a-f]{64}|comando:[ \t]*\S.*\|[ \t]*saida:[ \t]*\S.*)\Z",
    re.ASCII,
)
_ARQUIVO_RE = re.compile(r"^([A-Za-z0-9_./-]+):([0-9]+)\Z", re.ASCII)
_SIMBOLO_RE = re.compile(r"^([A-Za-z0-9_./-]+)::([A-Za-z0-9_.]+)#([0-9a-f]{64})\Z", re.ASCII)
_COMANDO_RE = re.compile(
    r"^comando:[ \t]*(\S.*?)[ \t]*\|[ \t]*saida:[ \t]*(\S.*)\Z", re.ASCII
)
RESULTADOS = ("funcionou", "falhou")


def _simbolos(caminho):
    """Mapa simbolo -> [(linha, impressao)], caminhada recursiva na arvore.

    Formato novo de evidencia arquivo::simbolo#impressao: a impressao e o
    sha256 da arvore do simbolo sem atributos, estavel entre versoes e
    imune a deslocamento de linha. Simbolo repetido devolve todas as
    linhas para a recusa por ambiguidade.
    """
    fonte = caminho.read_text(encoding="utf-8")
    arvore = ast.parse(fonte)
    achados = {}

    def registrar(nome, no):
        impressao = hashlib.sha256(
            ast.dump(no, include_attributes=False).encode("utf-8")
        ).hexdigest()
        achados.setdefault(nome, []).append((no.lineno, impressao))

    def caminhar(no, prefixo=""):
        for filho in ast.iter_child_nodes(no):
            if isinstance(filho, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                nome = prefixo + filho.name
                registrar(nome, filho)
                caminhar(filho, nome + ".")
            elif isinstance(filho, ast.Assign) and prefixo == "":
                for alvo in filho.targets:
                    if isinstance(alvo, ast.Name):
                        registrar(alvo.id, filho)
            elif isinstance(filho, ast.AnnAssign) and prefixo == "":
                if isinstance(filho.target, ast.Name):
                    registrar(filho.target.id, filho)
            else:
                caminhar(filho, prefixo)

    caminhar(arvore)
    return achados


class ErroBiblioteca(Exception):
    pass


def _agora():
    return datetime.now(timezone.utc).isoformat()


def _texto(valor, campo, vazio_ok=False):
    if not isinstance(valor, str) or (not vazio_ok and not valor.strip()):
        raise ErroBiblioteca(
            f"{campo} precisa ser texto{' ' if vazio_ok else ' nao vazio'}; "
            f"recebido: {type(valor).__name__}"
        )
    return valor


def _inteiro(valor, campo):
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ErroBiblioteca(
            f"{campo} precisa ser inteiro; recebido: {type(valor).__name__}"
        )
    return valor


def _validar_forma(dados, caminho):
    """Forma fechada do arquivo: objeto com fichas objeto e empréstimos
    lista, itens com as chaves usadas e tipos conferidos. Arquivo fora
    da forma levanta ErroBiblioteca, nunca exceção crua, e veneno de
    tipo gravado por fora não entra para quebrar atrasos depois."""
    if not isinstance(dados, dict):
        raise ErroBiblioteca(f"arquivo da biblioteca nao e um objeto: {caminho}")
    fichas = dados.get("fichas")
    emprestimos = dados.get("emprestimos")
    if not isinstance(fichas, dict) or not isinstance(emprestimos, list):
        raise ErroBiblioteca(
            "arquivo da biblioteca fora da forma: esperado objeto com "
            f"'fichas' objeto e 'emprestimos' lista: {caminho}"
        )
    for codigo, ficha in fichas.items():
        if not isinstance(ficha, dict):
            raise ErroBiblioteca(f"ficha {codigo} nao e um objeto")
        for campo in ("codigo", "categoria", "origem", "licenca"):
            if not isinstance(ficha.get(campo), str):
                raise ErroBiblioteca(f"ficha {codigo}: campo {campo} nao e texto")
        if ficha["codigo"] != codigo:
            raise ErroBiblioteca(f"ficha {codigo}: codigo interno diverge da chave")
        historico = ficha.get("historico")
        if not isinstance(historico, list):
            raise ErroBiblioteca(f"ficha {codigo}: historico nao e lista")
        for registro in historico:
            if not isinstance(registro, dict):
                raise ErroBiblioteca(f"ficha {codigo}: registro do historico nao e objeto")
            _texto(registro.get("executora"), "historico.executora")
            _inteiro(registro.get("rodada"), "historico.rodada")
            if registro.get("resultado") not in RESULTADOS:
                raise ErroBiblioteca(f"ficha {codigo}: resultado do historico invalido")
            _texto(registro.get("aplicacao"), "historico.aplicacao", vazio_ok=True)
            _texto(registro.get("evidencia"), "historico.evidencia")
            _texto(registro.get("instante"), "historico.instante")
    for emprestimo in emprestimos:
        if not isinstance(emprestimo, dict):
            raise ErroBiblioteca("emprestimo nao e um objeto")
        _texto(emprestimo.get("codigo"), "emprestimo.codigo")
        _texto(emprestimo.get("executora"), "emprestimo.executora")
        _inteiro(emprestimo.get("rodada"), "emprestimo.rodada")
        _texto(emprestimo.get("instante_emprestimo"), "emprestimo.instante_emprestimo")
        devolucao = emprestimo.get("devolucao", "ausente")
        if devolucao is not None:
            if not isinstance(devolucao, dict):
                raise ErroBiblioteca("devolucao nao e objeto nem nulo")
            if devolucao.get("resultado") not in RESULTADOS:
                raise ErroBiblioteca("resultado da devolucao invalido")
            _texto(devolucao.get("aplicacao"), "devolucao.aplicacao", vazio_ok=True)
            _texto(devolucao.get("evidencia"), "devolucao.evidencia")
            _texto(devolucao.get("instante_devolucao"), "devolucao.instante_devolucao")
    return dados


class Biblioteca:
    def __init__(self, caminho, raiz=None, espera_trava=5.0):
        self.caminho = caminho
        # Prazo de espera pela trava de escrita, em segundos. Quem
        # não consegue a trava dentro do prazo recusa com
        # ErroBiblioteca em vez de gravar por cima de outra escrita.
        if isinstance(espera_trava, bool) or not isinstance(
            espera_trava, (int, float)
        ) or espera_trava < 0:
            raise ErroBiblioteca(
                f"espera_trava precisa ser numero maior ou igual a zero; "
                f"recebido: {espera_trava!r}"
            )
        self.espera_trava = float(espera_trava)
        # Raiz da árvore onde a evidência arquivo:linha é conferida.
        # Configurável para teste; o padrão é a raiz do repositório,
        # um nível acima deste módulo (prototipo/).
        self.raiz = (
            Path(raiz).resolve()
            if raiz is not None
            else Path(__file__).resolve().parents[1]
        )
        self.dados = self._ler_disco()

    def _adquirir_trava(self):
        """Trava exclusiva de escrita (escape E23): fcntl.flock num
        arquivo de trava ao lado do JSON, mantido aberto durante a
        seção crítica inteira. flock separa duas instâncias no
        mesmo processo; lockf não separaria. A espera tem prazo
        (espera_trava, tentativa LOCK_NB em laço curto); estourado
        o prazo, ErroBiblioteca. Sem fcntl, falha fechado."""
        if fcntl is None:
            raise ErroBiblioteca(
                "ambiente sem fcntl: escrita recusada, nunca gravar sem trava"
            )
        pasta = os.path.dirname(self.caminho)
        try:
            if pasta:
                os.makedirs(pasta, exist_ok=True)
            descritor = os.open(
                self.caminho + ".lock", os.O_CREAT | os.O_RDWR, 0o644
            )
        except OSError as erro:
            raise ErroBiblioteca(
                f"arquivo de trava nao pode ser aberto: {erro}"
            ) from erro
        prazo = time.monotonic() + self.espera_trava
        while True:
            try:
                fcntl.flock(descritor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                return descritor
            except OSError as erro:
                if time.monotonic() >= prazo:
                    os.close(descritor)
                    raise ErroBiblioteca(
                        "trava da biblioteca ocupada por outra escrita; "
                        f"espera de {self.espera_trava} segundos estourada"
                    ) from erro
                time.sleep(0.01)

    @staticmethod
    def _soltar_trava(descritor):
        try:
            fcntl.flock(descritor, fcntl.LOCK_UN)
        except OSError:
            pass
        os.close(descritor)

    def _secao_critica(self, operacao):
        """Roda a operação de escrita inteira (ler, decidir, gravar)
        sob a trava: nenhuma outra instância lê nem grava no meio
        da janela entre a leitura e a gravação (escape E23)."""
        descritor = self._adquirir_trava()
        try:
            return operacao()
        finally:
            self._soltar_trava(descritor)

    def _ler_disco(self):
        if not os.path.exists(self.caminho):
            return {"fichas": {}, "emprestimos": []}
        try:
            with open(self.caminho, encoding="utf-8") as f:
                dados = json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError) as erro:
            raise ErroBiblioteca(
                f"arquivo da biblioteca ilegivel: {self.caminho}: {erro}"
            ) from erro
        except OSError as erro:
            raise ErroBiblioteca(
                f"arquivo da biblioteca nao pode ser lido: {self.caminho}: {erro}"
            ) from erro
        return _validar_forma(dados, self.caminho)

    def _persistir(self, novos_dados):
        """Grava o novo estado e só então troca a memória. Se a gravação
        falhar, memória e disco ficam como estavam (escape E19). O
        temporário tem nome único por gravação, com fsync antes do
        os.replace e remoção em qualquer falha; todo OSError vira
        ErroBiblioteca encadeado, nunca exceção crua (escape E24)."""
        pasta = os.path.dirname(self.caminho) or "."
        temporario = None
        try:
            os.makedirs(pasta, exist_ok=True)
            descritor, temporario = tempfile.mkstemp(
                prefix=os.path.basename(self.caminho) + ".",
                suffix=".tmp",
                dir=pasta,
            )
            os.close(descritor)
            with open(temporario, "w", encoding="utf-8") as f:
                json.dump(novos_dados, f, ensure_ascii=False, indent=2)
                f.flush()
                os.fsync(f.fileno())
            os.replace(temporario, self.caminho)
            temporario = None
        except OSError as erro:
            raise ErroBiblioteca(
                f"gravacao da biblioteca falhou: {erro}"
            ) from erro
        finally:
            if temporario is not None:
                try:
                    os.unlink(temporario)
                except OSError:
                    pass
        self.dados = novos_dados

    def _base_para_escrita(self):
        """Cópia do estado relido do disco na hora da escrita (escape
        E18): a decisão e a gravação partem do que o disco guarda
        agora, não da memória carregada no construtor, de modo que
        escrita de outra instância nunca é perdida. A memória passa a
        refletir o disco lido; a mutação vive só na cópia até persistir."""
        lido = self._ler_disco()
        self.dados = lido
        return copy.deepcopy(lido)

    @staticmethod
    def _aberto_em(dados, codigo):
        for e in dados["emprestimos"]:
            if e["codigo"] == codigo and e["devolucao"] is None:
                return e
        return None

    def registrar_ficha(self, codigo, categoria=None, origem=None, licenca=None):
        _texto(codigo, "codigo")
        if categoria is not None:
            _texto(categoria, "categoria")
        if origem is not None:
            _texto(origem, "origem", vazio_ok=True)
        if licenca is not None:
            _texto(licenca, "licenca", vazio_ok=True)
        return self._secao_critica(
            lambda: self._registrar_ficha_na_trava(
                codigo, categoria, origem, licenca
            )
        )

    def _registrar_ficha_na_trava(self, codigo, categoria, origem, licenca):
        dados = self._base_para_escrita()
        ficha = dados["fichas"].get(codigo)
        if ficha is None:
            if categoria is None:
                raise ErroBiblioteca(f"ficha nova {codigo} exige categoria")
            ficha = {
                "codigo": codigo,
                "categoria": categoria,
                "origem": origem if origem is not None else "",
                "licenca": licenca if licenca is not None else "",
                "historico": [],
            }
            dados["fichas"][codigo] = ficha
        else:
            # Só troca o campo informado (escape E22): campo omitido,
            # None, preserva o valor anterior. O histórico não é tocado.
            if categoria is not None:
                ficha["categoria"] = categoria
            if origem is not None:
                ficha["origem"] = origem
            if licenca is not None:
                ficha["licenca"] = licenca
        self._persistir(dados)
        return self.dados["fichas"][codigo]

    def _emprestimo_aberto(self, codigo):
        # Leitura que alimenta decisão relê o disco (escape E25).
        return self._aberto_em(self._ler_disco(), codigo)

    def emprestar(self, codigo, executora, rodada):
        _texto(codigo, "codigo")
        _texto(executora, "executora")
        _inteiro(rodada, "rodada")
        return self._secao_critica(
            lambda: self._emprestar_na_trava(codigo, executora, rodada)
        )

    def _emprestar_na_trava(self, codigo, executora, rodada):
        dados = self._base_para_escrita()
        if codigo not in dados["fichas"]:
            raise ErroBiblioteca(f"ficha desconhecida: {codigo}")
        aberto = self._aberto_em(dados, codigo)
        if aberto is not None:
            raise ErroBiblioteca(
                f"ficha {codigo} emprestada para {aberto['executora']} "
                f"na rodada {aberto['rodada']}"
            )
        emprestimo = {
            "codigo": codigo,
            "executora": executora,
            "rodada": rodada,
            "instante_emprestimo": _agora(),
            "devolucao": None,
        }
        dados["emprestimos"].append(emprestimo)
        self._persistir(dados)
        return self.dados["emprestimos"][-1]

    def _conferir_evidencia(self, evidencia):
        """Conferência por máquina da evidência (escape E21): formato
        fechado em ASCII com fim absoluto, arquivo e linha existentes
        na árvore, comando com saída registrada. Sem isso, a devolução
        não vale e nenhum acerto é declarado sobre o vazio."""
        _texto(evidencia, "evidencia")
        if not EVIDENCIA_RE.match(evidencia):
            raise ErroBiblioteca(
                "devolucao exige evidencia arquivo::simbolo#impressao, "
                "arquivo:linha ou comando executado com saida registrada"
            )
        comando = _COMANDO_RE.match(evidencia)
        if comando is not None:
            if not comando.group(1).strip() or not comando.group(2).strip():
                raise ErroBiblioteca(
                    "evidencia de comando exige o comando e a saida registrada"
                )
            return
        simbolo = _SIMBOLO_RE.match(evidencia)
        if simbolo is not None:
            nome, nome_simbolo, impressao = simbolo.groups()
            caminho = (self.raiz / nome).resolve()
            if not caminho.is_relative_to(self.raiz):
                raise ErroBiblioteca(f"evidencia fora da arvore do repositorio: {nome}")
            if not caminho.is_file():
                raise ErroBiblioteca(f"evidencia aponta arquivo inexistente: {nome}")
            try:
                achados = _simbolos(caminho)
            except (OSError, SyntaxError, UnicodeDecodeError) as erro:
                raise ErroBiblioteca(
                    f"evidencia nao pode ser conferida em {nome}: {erro}"
                ) from erro
            if nome_simbolo not in achados:
                raise ErroBiblioteca(
                    f"evidencia aponta simbolo inexistente: {nome}::{nome_simbolo}"
                )
            if len(achados[nome_simbolo]) > 1:
                linhas = [linha for linha, _ in achados[nome_simbolo]]
                raise ErroBiblioteca(
                    f"evidencia ambigua: simbolo {nome_simbolo} repetido em "
                    f"{nome} nas linhas {linhas}"
                )
            if achados[nome_simbolo][0][1] != impressao:
                raise ErroBiblioteca(
                    f"impressao da evidencia nao confere: {nome}::{nome_simbolo}"
                )
            return
        arquivo = _ARQUIVO_RE.match(evidencia)
        if arquivo is None:
            raise ErroBiblioteca(
                "devolucao exige evidencia arquivo::simbolo#impressao, "
                "arquivo:linha ou comando executado com saida registrada"
            )
        nome, linha = arquivo.group(1), int(arquivo.group(2))
        caminho = (self.raiz / nome).resolve()
        if not caminho.is_relative_to(self.raiz):
            raise ErroBiblioteca(f"evidencia fora da arvore do repositorio: {nome}")
        if not caminho.is_file():
            raise ErroBiblioteca(f"evidencia aponta arquivo inexistente: {nome}")
        try:
            total = len(caminho.read_text(encoding="utf-8").splitlines())
        except (OSError, UnicodeDecodeError) as erro:
            raise ErroBiblioteca(
                f"evidencia nao pode ser conferida em {nome}: {erro}"
            ) from erro
        if linha < 1 or linha > total:
            raise ErroBiblioteca(
                f"evidencia aponta linha fora do arquivo: {nome}:{linha} "
                f"(arquivo tem {total} linhas)"
            )

    def devolver(self, codigo, resultado, aplicacao, evidencia):
        _texto(codigo, "codigo")
        if resultado not in RESULTADOS:
            raise ErroBiblioteca(f"resultado invalido: {resultado}")
        _texto(aplicacao, "aplicacao", vazio_ok=True)
        self._conferir_evidencia(evidencia)
        return self._secao_critica(
            lambda: self._devolver_na_trava(
                codigo, resultado, aplicacao, evidencia
            )
        )

    def _devolver_na_trava(self, codigo, resultado, aplicacao, evidencia):
        dados = self._base_para_escrita()
        if codigo not in dados["fichas"]:
            raise ErroBiblioteca(f"ficha desconhecida: {codigo}")
        aberto = self._aberto_em(dados, codigo)
        if aberto is None:
            raise ErroBiblioteca(f"ficha {codigo} nao esta emprestada")
        aberto["devolucao"] = {
            "resultado": resultado,
            "aplicacao": aplicacao,
            "evidencia": evidencia,
            "instante_devolucao": _agora(),
        }
        dados["fichas"][codigo]["historico"].append(
            {
                "executora": aberto["executora"],
                "rodada": aberto["rodada"],
                "resultado": resultado,
                "aplicacao": aplicacao,
                "evidencia": evidencia,
                "instante": aberto["devolucao"]["instante_devolucao"],
            }
        )
        self._persistir(dados)
        return aberto

    def atrasos(self, rodada_atual):
        """Empréstimos abertos de rodadas anteriores à atual. Relê o
        disco antes de calcular (escape E25): o aviso ao dono não
        pode sumir porque esta instância nasceu antes do empréstimo
        de outra."""
        _inteiro(rodada_atual, "rodada_atual")
        self.dados = self._ler_disco()
        return [
            e
            for e in self.dados["emprestimos"]
            if e["devolucao"] is None and e["rodada"] < rodada_atual
        ]

    def escolher(self, categoria):
        """Fichas da categoria ordenadas por uso provado. Relê o disco
        antes de ordenar (escape E25): a ordem de uso provado não
        fica velha na memória desta instância."""
        _texto(categoria, "categoria", vazio_ok=True)
        self.dados = self._ler_disco()
        fichas = [
            f for f in self.dados["fichas"].values() if f["categoria"] == categoria
        ]

        def chave(f):
            acertos = sum(1 for h in f["historico"] if h["resultado"] == "funcionou")
            return (-acertos, -len(f["historico"]), f["codigo"])

        return sorted(fichas, key=chave)
