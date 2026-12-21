import importlib.util
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("seguranca_enxuta", RAIZ / "prototipo" / "seguranca_enxuta.py")
se = importlib.util.module_from_spec(spec)
spec.loader.exec_module(se)

# Valores falsos montados em tempo de execução: o próprio arquivo não carrega padrão literal.
CHAVE = "AK" + "IA" + "IOSFODNN7" + "EXAMPLE"
GH = "gh" + "p_" + "aB3dE5gH7jK9mN1pQ3sT5vX7zA9cE1gI3kM5"
GH_PAT = "github" + "_pat_" + "11ABCDEFG0abcdefghijkl_mnopqrstuvwxyz"
CABECALHO = "-----BEGIN " + "RSA PRIVATE KEY" + "-----"
SENHA = "hunt" + "er2Zq9"
OTP = "48" + "2917"
CORREIO = "ana" + ":" + "s3nh4Fraca" + "@" + "exemplo.com.br"

CASOS = {
    "chave_acesso_provedor": (f"aws = {CHAVE}", CHAVE),
    "token_github": (f"GITHUB_TOKEN em uso: {GH}", GH),
    "cabecalho_chave_privada": (f"{CABECALHO}\nabc", CABECALHO),
    "atribuicao_segredo": (f'password = "{SENHA}"', SENHA),
    "codigo_uso_unico": (f"seu código de verificação é {OTP}.", OTP),
    "correio_com_senha": (f"conectar em {CORREIO} agora", "s3nh4Fraca"),
}


def tipos(texto, origem="a.txt"):
    return {a["tipo"] for a in se.varrer_texto(texto, origem)}


class TestSegurancaEnxuta(unittest.TestCase):
    def test_texto_limpo_passa(self):
        self.assertEqual(se.varrer_texto("Resultado: 3 de 3 testes verdes.\n", "r.md"), [])
        self.assertTrue(se.conferir_escrita_segura({"a.md": "limpo", "b.py": "x = 1\n"}))

    def test_cada_padrao_minimo_e_achado(self):
        for tipo, (texto, _) in CASOS.items():
            self.assertIn(tipo, tipos(texto), tipo)

    def test_token_github_pessoal_fino_tambem(self):
        self.assertIn("token_github", tipos(f"x {GH_PAT}"))

    def test_prefixos_de_provedores_de_modelo_sao_achados(self):
        falsas = ["gs" + "k_" + "aB3dE5gH7jK9mN1pQ3sT5v", "xa" + "i-" + "aB3dE5gH7jK9mN1pQ3sT5v",
                  "ppl" + "x-" + "aB3dE5gH7jK9mN1pQ3sT5v", "h" + "f_" + "aB3dE5gH7jK9mN1pQ3sT5v",
                  "r" + "8_" + "aB3dE5gH7jK9mN1pQ3sT5v", "sk-" + "or-v1-" + "aB3dE5gH7jK9mN1pQ3sT5v"]
        for chave in falsas:
            self.assertIn("chave_acesso_provedor", tipos(f"uso: {chave}"), chave[:4])
            self.assertFalse(chave in se.mascarar(f"uso: {chave}"), chave[:4])

    def test_nome_parecido_curto_nao_gera_achado_falso(self):
        for texto in ("variavel gsk_curta", "usar hf_ok aqui", "nome xai-beta", "modelo r8_x", "pplx-api"):
            self.assertEqual(se.varrer_texto(texto, "nota.md"), [], texto)

    def test_atribuicoes_de_senha_segredo_e_codigo_de_acesso(self):
        for t in (f"senha: {SENHA}", f"secret_key = '{SENHA}'", f"api_key={SENHA}", f"access_code: {SENHA}", "DB_PASSWORD=hunter"):
            self.assertIn("atribuicao_segredo", tipos(t, "app.env"), t)

    def test_valor_nunca_aparece_no_achado(self):
        for tipo, (texto, valor) in CASOS.items():
            for a in se.varrer_texto(texto, "x.txt"):
                self.assertFalse(valor in repr(a), tipo)
                self.assertFalse(valor in str(a.values()), tipo)

    def test_valor_nunca_aparece_na_mensagem_de_erro(self):
        for tipo, (texto, valor) in CASOS.items():
            with self.assertRaises(se.SegredoEncontrado) as ctx:
                se.conferir_escrita_segura({"conf.txt": texto})
            self.assertFalse(valor in str(ctx.exception), tipo)
            self.assertFalse(valor in repr(ctx.exception.achados), tipo)

    def test_mascarar_troca_valor_e_mantem_o_resto(self):
        for tipo, (texto, valor) in CASOS.items():
            m = se.mascarar(texto)
            self.assertFalse(valor in m, tipo)
            self.assertIn(se.MARCA, m, tipo)
        m = se.mascarar(f'host = "db"\npassword = "{SENHA}"\nporta = 5432\n')
        self.assertEqual(m, f'host = "db"\npassword = "{se.MARCA}"\nporta = 5432\n')
        self.assertEqual(se.mascarar("nada a esconder"), "nada a esconder")

    def test_arquivo_com_achado_recusa_nomeando_arquivo_e_tipo(self):
        with self.assertRaises(se.SegredoEncontrado) as ctx:
            se.conferir_escrita_segura({"ok.py": "x = 1", "cfg/prod.env": f"aws = {CHAVE}"})
        msg = str(ctx.exception)
        self.assertIn("cfg/prod.env", msg)
        self.assertIn("chave_acesso_provedor", msg)
        self.assertNotIn("ok.py", msg)

    def test_varrer_arquivos_devolve_achados_por_arquivo(self):
        r = se.varrer_arquivos({"a.txt": "limpo", "b.txt": f"{GH}"})
        self.assertEqual(list(r), ["b.txt"])
        self.assertEqual(r["b.txt"][0]["tipo"], "token_github")
        self.assertEqual((r["b.txt"][0]["linha"], r["b.txt"][0]["coluna"]), (1, 1))

    def test_conteudo_nao_textual_recusa(self):
        for ruim in (b"\x00\x01binario", b"\xff\xfe\xfa", 123, None, ["a"]):
            with self.assertRaises(se.ConteudoNaoTextual):
                se.varrer_arquivos({"a.bin": ruim})

    def test_bytes_utf8_textual_e_varrido(self):
        self.assertEqual(list(se.varrer_arquivos({"a.txt": f"aws = {CHAVE}".encode()})), ["a.txt"])

    def test_entrada_invalida_recusa(self):
        for ruim in (None, {}, [], "a"):
            with self.assertRaises(se.EntradaInvalida):
                se.varrer_arquivos(ruim)
        with self.assertRaises(se.EntradaInvalida):
            se.varrer_arquivos({"": "x"})
        with self.assertRaises(se.EntradaInvalida):
            se.varrer_texto("x", "")
        with self.assertRaises(se.ConteudoNaoTextual):
            se.varrer_texto(None, "a.txt")

    def test_codigo_comum_sem_segredo_nao_gera_achado_falso(self):
        limpos = [
            'password = os.environ["DB_PASS"]',
            "token = None",
            "senha = input('Senha: ')",
            "def verificar(senha: str, token: str) -> bool:",
            'secret_key = ""',
            "password: ${DB_PASS}",
            "token = get_token()",
            "conectar(senha=None)",
            "token_type = 'bearer'",
            "max_tokens = 4096",
            "if token == esperado:",
            "senha = senha_digitada",
            "total de 123456 itens processados",
            "porta 5432 e 8080",
            "https://github.com/gazzire/fusion",
            "contato: ana@exemplo.com.br",
            "# a senha vem do ambiente, nunca do arquivo",
        ]
        for linha in limpos:
            self.assertEqual(se.varrer_texto(linha, "mod.py"), [], linha)

    def test_duvida_conta_como_achado_em_config(self):
        self.assertIn("atribuicao_segredo", tipos("senha: segredo", "app.yml"))
        self.assertIn("atribuicao_segredo", tipos("password = changeme", "app.ini"))

    def test_posicao_linha_e_coluna(self):
        a = se.varrer_texto(f"linha1\n  x = {CHAVE}", "a.txt")[0]
        self.assertEqual((a["linha"], a["coluna"]), (2, 7))

    def test_seguranca_nao_escreve_nem_altera_a_entrada(self):
        arquivos = {"a.txt": f"aws = {CHAVE}"}
        copia = dict(arquivos)
        with self.assertRaises(se.SegredoEncontrado):
            se.conferir_escrita_segura(arquivos)
        se.mascarar(arquivos["a.txt"])
        self.assertEqual(arquivos, copia)

    def test_proprio_modulo_e_limpo(self):
        caminho = RAIZ / "prototipo" / "seguranca_enxuta.py"
        self.assertTrue(se.conferir_escrita_segura({caminho.name: caminho.read_text(encoding="utf-8")}))


if __name__ == "__main__":
    unittest.main()
