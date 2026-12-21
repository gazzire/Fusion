"""Aceitação da correção completa, itens 2,3,4,5,6,8,9,10,11,12,13,14.

Itens 1 (paralelo por arquivo) e 7 (custo medido) são do Gemini;
aqui só os encaixes nomeados são conferidos como presentes nos módulos.
"""
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


class TestItem2Evento(unittest.TestCase):
    def test_evento_e_rede_de_seguranca(self):
        from prototipo.disparo_evento import (
            evento_de_pacote, evento_de_construcao,
            rede_de_seguranca_deve_disparar)
        ev = evento_de_pacote("rodada-022", "abc123")
        self.assertEqual(ev["event_type"], "fusion-pacote-entrou")
        self.assertEqual(ev["client_payload"]["tarefa"], "rodada-022")
        ev2 = evento_de_construcao("rodada-022", "def456")
        self.assertEqual(ev2["event_type"], "fusion-construcao-gravada")
        self.assertFalse(rede_de_seguranca_deve_disparar(30, True))
        self.assertFalse(rede_de_seguranca_deve_disparar(5, False))
        self.assertTrue(rede_de_seguranca_deve_disparar(15, False))

    def test_fluxos_escutam_eventos(self):
        gov = (RAIZ / ".github/workflows/governanta.yml").read_text(encoding="utf-8")
        ata = (RAIZ / ".github/workflows/claude-ataca.yml").read_text(encoding="utf-8")
        self.assertIn("fusion-pacote-entrou", gov)
        self.assertIn("fusion-construcao-gravada", ata)


class TestItem3Cota(unittest.TestCase):
    def test_cota_recusa_esgotado_e_pago_so_com_prova(self):
        from prototipo.cota_modelos import LivroDeCota, filtrar_por_cota
        livro = LivroDeCota({"groq": {"por_minuto": 1, "por_dia": 10},
                             "mistral": {"por_minuto": 30, "por_dia": 10},
                             "openrouter": {"por_minuto": 20, "por_dia": 10}})
        livro.registrar_consumo("groq", 1000)
        ok, motivo = livro.permite("groq", 1010)
        self.assertFalse(ok)
        self.assertIn("cota_por_minuto_esgotada", motivo)
        cadeia = [{"provedor": "groq", "nome": "llama"},
                  {"provedor": "mistral", "nome": "mistral-small"},
                  {"provedor": "openrouter", "nome": "glm-pago", "pago": True}]
        permitidos, recusados, prova = filtrar_por_cota(cadeia, livro, 1010)
        self.assertEqual([m["nome"] for m in permitidos], ["mistral-small"])
        self.assertIsNone(prova)
        livro.registrar_consumo("mistral", 1010)
        livro.limites["mistral"]["por_minuto"] = 1
        permitidos, recusados, prova = filtrar_por_cota(cadeia, livro, 1011)
        self.assertEqual([m["nome"] for m in permitidos], ["glm-pago"])
        self.assertIsNotNone(prova)
        self.assertEqual(len(prova["esgotamento_gratuito"]), 2)


class TestItem4Incremental(unittest.TestCase):
    def test_selecao_por_mudanca_e_suite_no_final(self):
        from prototipo.teste_incremental import selecionar_testes
        sel, inteira = selecionar_testes(RAIZ, ["prototipo/disparo_evento.py"])
        self.assertFalse(inteira)
        self.assertIn("test_correcao_completa_itens.py", sel)
        sel, inteira = selecionar_testes(RAIZ, ["prototipo/disparo_evento.py"],
                                         julgamento_final=True)
        self.assertTrue(inteira)
        self.assertGreater(len(sel), 10)
        sel, inteira = selecionar_testes(RAIZ, ["prototipo/modulo_sem_teste_xyz.py"])
        self.assertTrue(inteira)


class TestItem5Contexto(unittest.TestCase):
    def test_reaproveita_so_com_impressao_igual(self):
        from prototipo.contexto_reaproveitado import CofreDeContexto
        cofre = CofreDeContexto()
        cofre.guardar("plano", "prototipo/x.py", "codigo v1", {"plano": [1, 2]})
        reg, motivo = cofre.reaproveitar("plano", "prototipo/x.py", "codigo v1")
        self.assertEqual(reg, {"plano": [1, 2]})
        reg, motivo = cofre.reaproveitar("plano", "prototipo/x.py", "codigo v2")
        self.assertIsNone(reg)
        self.assertEqual(motivo, "impressao_diferente_reconstruir")


class TestItem6EstadoDonoUnico(unittest.TestCase):
    def test_so_dono_grava_outros_propoem(self):
        from prototipo.estado_dono_unico import (
            gravar_estado, propor_estado, aplicar_propostas,
            EscritaDeEstadoRecusada)
        novo = gravar_estado("juiz", {"a": 1}, {"a": 2})
        self.assertEqual(novo, {"a": 2})
        with self.assertRaises(EscritaDeEstadoRecusada):
            gravar_estado("governanta", {"a": 1}, {"a": 2})
        proposta = propor_estado("governanta", {"b": 3}, "construcao_gravada")
        estado, aplicadas = aplicar_propostas({"a": 2}, [proposta])
        self.assertEqual(estado, {"a": 2, "b": 3})
        self.assertTrue(aplicadas[0]["aplicada"])


class TestItem8Paridade(unittest.TestCase):
    def _passagem(self, tempo_s, tempo_p, veredito="aprovado", falhas=()):
        return ({"construcao": "c1", "veredito": veredito,
                 "falhas_confirmadas": list(falhas), "tempo_ms": tempo_s},
                {"construcao": "c1", "veredito": veredito,
                 "falhas_confirmadas": list(falhas), "tempo_ms": tempo_p})

    def test_tres_passagens_baixam_teto(self):
        from prototipo.paridade_juiz import avaliar_paridade
        r = avaliar_paridade([self._passagem(1000, 300)] * 3)
        self.assertTrue(r["paridade_provada"])
        self.assertEqual(r["teto_recomendado"], 45)

    def test_divergencia_mantem_teto(self):
        from prototipo.paridade_juiz import avaliar_paridade
        passagens = [self._passagem(1000, 300)] * 2 + [
            ({"construcao": "c1", "veredito": "aprovado",
              "falhas_confirmadas": [], "tempo_ms": 1000},
             {"construcao": "c1", "veredito": "reprovado",
              "falhas_confirmadas": ["x"], "tempo_ms": 300})]
        r = avaliar_paridade(passagens)
        self.assertFalse(r["paridade_provada"])
        self.assertEqual(r["teto_recomendado"], 150)


class TestItem9Descoberta(unittest.TestCase):
    def test_inferido_nunca_nasce_confirmado(self):
        from prototipo.descoberta_conferencia import RegistroDescoberta, INFERIDO
        reg = RegistroDescoberta()
        reg.registrar("prazo", "30 dias", "inferencia")
        self.assertEqual(reg.estado("prazo"), INFERIDO)
        pode, pendencias = reg.pode_aprovar()
        self.assertFalse(pode)
        reg.confirmar("prazo")
        pode, _ = reg.pode_aprovar()
        self.assertTrue(pode)

    def test_contradicao_pausa_com_duas_versoes(self):
        from prototipo.descoberta_conferencia import RegistroDescoberta, CONFLITO
        reg = RegistroDescoberta()
        reg.registrar("valor", "100", "usuario")
        req = reg.registrar("valor", "200", "usuario")
        self.assertEqual(req["estado"], CONFLITO)
        self.assertEqual(req["versoes"], ["100", "200"])
        pode, pendencias = reg.pode_aprovar()
        self.assertFalse(pode)
        reg.resolver_conflito("valor", "200")
        pode, _ = reg.pode_aprovar()
        self.assertTrue(pode)


class TestItem10ConjuntoForte(unittest.TestCase):
    def test_conjunto_fraco_recusado_forte_nasce(self):
        from prototipo.conjunto_forte import nascer_conjunto
        criterios = ["grava", "julga", "entrega"]
        conjunto, motivos = nascer_conjunto(
            [{"id": "c1", "criterio": "grava"}], criterios)
        self.assertIsNone(conjunto)
        self.assertTrue(any("criterio_sem_caso" in m for m in motivos))
        casos = [{"id": f"c{i}", "criterio": c} for i, c in enumerate(criterios)]
        conjunto, motivos = nascer_conjunto(casos, criterios)
        self.assertIsNotNone(conjunto)
        self.assertEqual(motivos, [])


class TestItem11Interpelacao(unittest.TestCase):
    def test_cabeca_mudou_tenta_de_novo_e_grava(self):
        from prototipo.interpelacao_sem_perda import gravar_sem_perda
        cabecas = iter(["nova", "nova"])
        gravadas = []
        r = gravar_sem_perda(
            {"perguntas": ["q1"]}, "velha",
            ler_cabeca=lambda: next(cabecas),
            gravar=lambda i, c: gravadas.append(c) or True)
        self.assertTrue(r["gravada"])
        self.assertEqual(r["cabeca"], "nova")
        self.assertEqual(r["tentativas"][0]["resultado"], "cabeca_mudou")

    def test_ausencia_declarada_nunca_silencio(self):
        from prototipo.interpelacao_sem_perda import gravar_sem_perda
        r = gravar_sem_perda({"perguntas": []}, "c1",
                             ler_cabeca=lambda: "c1",
                             gravar=lambda i, c: False)
        self.assertFalse(r["gravada"])
        self.assertTrue(r["ausencia"]["declarada"])


class TestItem12Pacote(unittest.TestCase):
    def test_versao_subida_e_motor_no_pacote(self):
        import gift_fusion
        from gift_fusion import motor
        self.assertEqual(gift_fusion.__version__, "0.2.0")
        self.assertTrue(hasattr(motor, "__name__"))
        pyproject = (RAIZ / "pyproject.toml").read_text(encoding="utf-8")
        self.assertIn('version = "0.2.0"', pyproject)


class TestItem13SemEspera(unittest.TestCase):
    def test_rota_interna_substitui_envio_de_robo(self):
        from prototipo.disparo_interno import rota_de_disparo, conferir_sem_espera
        r = rota_de_disparo("synchronize")
        self.assertEqual(r["rota"], "repository_dispatch")
        self.assertFalse(r["espera_humana"])
        prova = conferir_sem_espera(
            [{"rota": "repository_dispatch", "esperou_humano": False}] * 3)
        self.assertTrue(prova["provado"])


class TestItem14Autorreparo(unittest.TestCase):
    def test_falha_vira_pacote_e_disjuntor_impede_laco(self):
        from prototipo.autorreparo_infra import pacote_de_falha
        pacote, motivo = pacote_de_falha("teto_estourado", "governanta", 1000, [])
        self.assertEqual(pacote["tarefa"], "autorreparo-teto_estourado")
        gerados = [(pacote["assinatura"], 1000)]
        pacote2, motivo2 = pacote_de_falha(
            "teto_estourado", "governanta", 2000, gerados)
        self.assertIsNone(pacote2)
        self.assertIn("disjuntor", motivo2)
        pacote3, _ = pacote_de_falha("falha_inventada", "x", 1000, [])
        self.assertIsNone(pacote3)


if __name__ == "__main__":
    unittest.main()
