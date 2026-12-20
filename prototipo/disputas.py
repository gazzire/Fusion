#!/usr/bin/env python3
# prototipo/disputas.py
# FUSION | Registro de disputas
# Regras 14, 16, 19: nenhuma exceção crua, temporário não sobra, disco intacto

import os
import json
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, asdict
from datetime import datetime
import sys

# Importa o coletor de símbolos do kernel
sys.path.insert(0, str(Path(__file__).parent.parent / "kernel"))
from evidence import coletar_simbolos, impressao_simbolo, verificar_evidencia


class ErroDisputa(Exception):
    """Erro controlado de disputas."""
    pass


class ErroValidacao(ErroDisputa):
    """Erro de validação."""
    pass


class ErroPersistencia(ErroDisputa):
    """Erro de persistência encadeado."""
    def __init__(self, mensagem: str, causa: Exception):
        super().__init__(f"{mensagem}: {causa}")
        self.causa = causa


@dataclass
class Disputa:
    """Registro de disputa."""
    id: str
    titulo: str
    estado: str  # aberta, fechada, estacionada
    evidencia: str  # arquivo:linha ou formato novo
    lado: str  # claude, muse, sentinela, gemini
    criado_em: str
    atualizado_em: str
    resolucao: Optional[str] = None
    reproducao: Optional[str] = None
    dissenso: Optional[str] = None

    def para_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @staticmethod
    def de_dict(d: Dict[str, Any]) -> 'Disputa':
        return Disputa(**d)


class Disputas:
    """Gerenciador de disputas."""
    
    def __init__(self, raiz: str):
        self.raiz = Path(raiz).resolve()
        self.arquivo = self.raiz / "disputas.json"
        self._inicializar()
    
    def _inicializar(self):
        """Cria arquivo se não existe."""
        self.raiz.mkdir(parents=True, exist_ok=True)
        if not self.arquivo.exists():
            self.arquivo.write_text("[]", encoding="utf-8")
    
    def _normalizar_texto(self, texto: str) -> str:
        """Normaliza texto substituindo surrogates isolados por U+FFFD."""
        if not isinstance(texto, str):
            raise ErroValidacao(f"Texto deve ser string, recebeu {type(texto).__name__}")
        resultado = []
        i = 0
        while i < len(texto):
            char = texto[i]
            code = ord(char)
            if 0xD800 <= code <= 0xDBFF:  # High surrogate
                if i + 1 < len(texto):
                    next_char = texto[i + 1]
                    next_code = ord(next_char)
                    if 0xDC00 <= next_code <= 0xDFFF:  # Low surrogate - par válido
                        resultado.append(char)
                        resultado.append(next_char)
                        i += 2
                        continue
                resultado.append('\ufffd')
            elif 0xDC00 <= code <= 0xDFFF:  # Low surrogate isolado
                resultado.append('\ufffd')
            else:
                resultado.append(char)
            i += 1
        return ''.join(resultado)
    
    def _validar_campos_obrigatorios(self, dados: Dict[str, Any], campos: List[str]):
        """Valida campos obrigatórios."""
        for campo in campos:
            if campo not in dados or not dados[campo]:
                raise ErroValidacao(f"Campo obrigatório ausente ou vazio: {campo}")
    
    def _carregar_json(self) -> List[Dict[str, Any]]:
        """Carrega JSON com tratamento de erro."""
        try:
            conteudo = self.arquivo.read_text(encoding="utf-8")
            return json.loads(conteudo) if conteudo.strip() else []
        except (json.JSONDecodeError, OSError) as e:
            raise ErroPersistencia("Falha ao ler disputas.json", e)
    
    def _persistir(self, dados: List[Dict[str, Any]]):
        """Persiste dados em JSON atômico com normalização."""
        dados_normalizados = []
        for item in dados:
            item_norm = {}
            for k, v in item.items():
                if isinstance(v, str):
                    item_norm[k] = self._normalizar_texto(v)
                else:
                    item_norm[k] = v
            dados_normalizados.append(item_norm)
        
        temp_arquivo = None
        try:
            with tempfile.NamedTemporaryFile(
                mode='w',
                encoding='utf-8',
                dir=self.arquivo.parent,
                delete=False,
                suffix='.tmp'
            ) as f:
                temp_arquivo = Path(f.name)
                json.dump(dados_normalizados, f, ensure_ascii=False, indent=2)
            temp_arquivo.replace(self.arquivo)
        except (OSError, UnicodeError, TypeError, ValueError) as e:
            if temp_arquivo and temp_arquivo.exists():
                try:
                    temp_arquivo.unlink()
                except OSError:
                    pass
            raise ErroPersistencia("Falha ao gravar disputas.json", e)
    
    def _validar_evidencia(self, evidencia: str) -> bool:
        """Valida evidência: caminho dentro da raiz e linha existente."""
        if not evidencia or ':' not in evidencia:
            return False
        
        try:
            caminho_str, linha_str = evidencia.rsplit(':', 1)
            linha = int(linha_str)
        except ValueError:
            return False
        
        caminho = Path(caminho_str)
        if not caminho.is_absolute():
            caminho = (self.raiz / caminho).resolve()
        else:
            caminho = caminho.resolve()
        
        # Verifica se está dentro da raiz (realpath para resolver symlinks)
        try:
            caminho_real = caminho.resolve(strict=False)
            raiz_real = self.raiz.resolve()
            caminho_real.relative_to(raiz_real)
        except (ValueError, OSError):
            return False
        
        if not caminho.exists() or not caminho.is_file():
            return False
        
        # Verifica linha
        try:
            linhas = caminho.read_text(encoding='utf-8').splitlines()
            if linha < 1 or linha > len(linhas):
                return False
        except (OSError, UnicodeError):
            return False
        
        return True
    
    def _validar_evidencia_nova(self, evidencia: str) -> bool:
        """Valida evidência no formato novo (impressão de símbolo)."""
        # Formato novo: simbolo::impressao
        if '::' not in evidencia:
            return False
        simbolo, impressao = evidencia.split('::', 1)
        if not simbolo or not impressao:
            return False
        # Verifica se a impressão é válida (hex de 64 chars)
        if len(impressao) != 64 or not all(c in '0123456789abcdef' for c in impressao.lower()):
            return False
        return True
    
    def abrir(self, id_disputa: str, titulo: str, evidencia: str, lado: str) -> Disputa:
        """Abre nova disputa."""
        self._validar_campos_obrigatorios({
            "id_disputa": id_disputa, "titulo": titulo, "evidencia": evidencia, "lado": lado
        }, ["id_disputa", "titulo", "evidencia", "lado"])
        
        # Normaliza
        id_disputa = self._normalizar_texto(id_disputa)
        titulo = self._normalizar_texto(titulo)
        evidencia = self._normalizar_texto(evidencia)
        lado = self._normalizar_texto(lado)
        
        # Valida evidência (formato antigo ou novo)
        valida = self._validar_evidencia(evidencia) or self._validar_evidencia_nova(evidencia)
        if not valida:
            raise ErroValidacao(f"Evidência inválida ou fora da árvore: {evidencia}")
        
        disputas = self._carregar_json()
        
        # Verifica duplicata
        for d in disputas:
            if d["id"] == id_disputa:
                raise ErroDisputa(f"Disputa {id_disputa} já existe")
        
        agora = datetime.now().isoformat()
        disputa = Disputa(
            id=id_disputa,
            titulo=titulo,
            estado="aberta",
            evidencia=evidencia,
            lado=lado,
            criado_em=agora,
            atualizado_em=agora
        )
        disputas.append(disputa.para_dict())
        self._persistir(disputas)
        return disputa
    
    def fechar(self, id_disputa: str, resolucao: str, reproducao: str = "") -> Disputa:
        """Fecha disputa com resolução e reprodução."""
        id_disputa = self._normalizar_texto(id_disputa)
        resolucao = self._normalizar_texto(resolucao)
        reproducao = self._normalizar_texto(reproducao) if reproducao else ""
        
        disputas = self._carregar_json()
        for d in disputas:
            if d["id"] == id_disputa:
                if d["estado"] != "aberta":
                    raise ErroDisputa(f"Disputa {id_disputa} não está aberta")
                d["estado"] = "fechada"
                d["resolucao"] = resolucao
                d["reproducao"] = reproducao
                d["atualizado_em"] = datetime.now().isoformat()
                self._persistir(disputas)
                return Disputa.de_dict(d)
        raise ErroDisputa(f"Disputa {id_disputa} não encontrada")
    
    def estacionar(self, id_disputa: str, motivo: str) -> Disputa:
        """Estaciona disputa (fora do escopo)."""
        id_disputa = self._normalizar_texto(id_disputa)
        motivo = self._normalizar_texto(motivo)
        
        disputas = self._carregar_json()
        for d in disputas:
            if d["id"] == id_disputa:
                if d["estado"] != "aberta":
                    raise ErroDisputa(f"Disputa {id_disputa} não está aberta")
                d["estado"] = "estacionada"
                d["resolucao"] = motivo
                d["atualizado_em"] = datetime.now().isoformat()
                self._persistir(disputas)
                return Disputa.de_dict(d)
        raise ErroDisputa(f"Disputa {id_disputa} não encontrada")
    
    def registrar_dissenso(self, id_disputa: str, dissenso: str) -> Disputa:
        """Registra dissenso do lado que perdeu."""
        id_disputa = self._normalizar_texto(id_disputa)
        dissenso = self._normalizar_texto(dissenso)
        
        disputas = self._carregar_json()
        for d in disputas:
            if d["id"] == id_disputa:
                d["dissenso"] = dissenso
                d["atualizado_em"] = datetime.now().isoformat()
                self._persistir(disputas)
                return Disputa.de_dict(d)
        raise ErroDisputa(f"Disputa {id_disputa} não encontrada")
    
    def consultar(self, id_disputa: str) -> Optional[Disputa]:
        """Consulta disputa por ID."""
        id_disputa = self._normalizar_texto(id_disputa)
        disputas = self._carregar_json()
        for d in disputas:
            if d["id"] == id_disputa:
                return Disputa.de_dict(d)
        return None
    
    def listar(self, estado: Optional[str] = None) -> List[Disputa]:
        """Lista disputas, opcionalmente filtradas por estado."""
        disputas = self._carregar_json()
        resultado = [Disputa.de_dict(d) for d in disputas]
        if estado:
            resultado = [d for d in resultado if d.estado == estado]
        return resultado
    
    def verificar_evidencia(self, evidencia: str) -> bool:
        """Verifica evidência usando o kernel (formato novo)."""
        return verificar_evidencia(self.raiz, evidencia)


def criar_disputas(raiz: str) -> Disputas:
    """Factory para criar disputas."""
    return Disputas(raiz)


if __name__ == "__main__":
    # Teste rápido
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        disp = criar_disputas(tmp)
        # Cria arquivo de teste
        test_file = Path(tmp) / "teste.py"
        test_file.write_text("def foo():\n    pass\n", encoding="utf-8")
        
        # Teste formato antigo
        disp.abrir("DISP-1", "Teste", "teste.py:1", "muse")
        print("Formato antigo OK")
        
        # Teste formato novo
        simbolos = coletar_simbolos(str(test_file))
        if simbolos:
            imp = impressao_simbolo(simbolos[0])
            disp.abrir("DISP-2", "Teste novo", f"{simbolos[0].nome}::{imp}", "muse")
            print("Formato novo OK")
        
        # Teste evidência inválida
        try:
            disp.abrir("DISP-3", "Invalido", "/etc/hostname:1", "muse")
        except ErroValidacao as e:
            print(f"Fora da raiz recusado: {e}")
        
        try:
            disp.abrir("DISP-4", "Invalido", "teste.py:99999", "muse")
        except ErroValidacao as e:
            print(f"Linha inexistente recusada: {e}")
        
        print("OK")
