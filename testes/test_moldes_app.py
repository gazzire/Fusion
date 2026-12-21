import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parents[1] / 'prototipo'))
import json
import unittest

from moldes_app import adaptar_molde_para_ideia, listar_moldes, plantar_app_de_molde


class TestMoldesApp(unittest.TestCase):
    def test_um_aplicativo_exemplo_por_molde_em_ensaio(self):
        exemplos = [
            ("lista_cadastro", "Cadastro de Clientes", "Cadastrar e listar clientes da oficina.", ["telefone"]),
            ("formulario_validacao", "Solicitação de Orçamento", "Receber pedidos com validação de e-mail.", ["cidade"]),
            ("painel_indicadores", "Painel de Vendas", "Acompanhar faturamento mensal e ticket médio.", ["canal"]),
            ("agenda_lembretes", "Agenda de Consultas", "Agendar horários com lembrete automático.", ["profissional"]),
            ("catalogo_busca", "Catálogo de Peças", "Buscar peças por nome e categoria.", ["codigo"]),
            ("atendimento_faq", "Central de Ajuda", "Responder dúvidas frequentes e abrir chamados.", ["prioridade"]),
        ]
        self.assertEqual(len(listar_moldes()), 6)
        escritas = {}

        for molde_id, nome, ideia, extras in exemplos:
            spec = adaptar_molde_para_ideia(
                molde_id=molde_id,
                nome_app=nome,
                ideia_dono=ideia,
                campos_extras=extras,
            )
            self.assertFalse(spec["aprovado_dono"])
            self.assertGreaterEqual(len(spec["telas"]), 3)
            self.assertGreaterEqual(len(spec["criterios_aceitacao"]), 3)
            self.assertGreaterEqual(len(spec["conjunto_escondido"]), 2)

            plantio = plantar_app_de_molde(
                especificacao=spec,
                aprovado_dono=True,
                gravar_porteiro=lambda p, c: escritas.update({p: c}),
            )
            self.assertTrue(plantio["ok"])
            relido = json.loads(escritas[plantio["caminho"]])
            self.assertTrue(relido["aprovado_dono"])
            self.assertEqual(relido["molde_origem"], molde_id)

        self.assertEqual(len(escritas), 6)

    def test_recusa_nascer_sem_aprovacao_ou_sem_porteiro(self):
        spec = adaptar_molde_para_ideia(
            molde_id="lista_cadastro",
            nome_app="Teste",
            ideia_dono="Testar bloqueio",
        )
        with self.assertRaises(PermissionError):
            plantar_app_de_molde(
                especificacao=spec,
                aprovado_dono=False,
                gravar_porteiro=lambda p, c: None,
            )
        with self.assertRaises(PermissionError):
            plantar_app_de_molde(
                especificacao=spec,
                aprovado_dono=True,
                gravar_porteiro=None,  # type: ignore[arg-type]
            )


if __name__ == "__main__":
    unittest.main()
