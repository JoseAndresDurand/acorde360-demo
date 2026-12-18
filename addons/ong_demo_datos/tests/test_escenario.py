from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestEscenario(TransactionCase):
    def test_fondo_principal_vigente_en_dolares(self):
        fondo = self.env.ref("ong_demo_datos.fondo_educacion_rural")
        self.assertEqual(fondo.estado, "vigente")
        self.assertEqual(fondo.currency_id, self.env.ref("base.USD"))

    def test_tres_monedas(self):
        monedas = self.env["ong.fondo"].search([]).mapped("currency_id")
        self.assertLessEqual(self.env.ref("base.USD") | self.env.ref("base.EUR") | self.env.ref("base.PEN"), monedas)
        self.assertEqual(self.env.ref("base.main_company").currency_id, self.env.ref("base.PEN"))

    def test_hay_un_fondo_por_estado(self):
        fondos = (
            self.env.ref("ong_demo_datos.fondo_educacion_rural")
            | self.env.ref("ong_demo_datos.fondo_agua_segura")
            | self.env.ref("ong_demo_datos.fondo_lectura_2025")
        )
        self.assertEqual(set(fondos.mapped("estado")), {"vigente", "borrador", "cerrado"})

    def test_saldo_del_fondo_principal(self):
        fondo = self.env.ref("ong_demo_datos.fondo_educacion_rural")
        self.assertEqual(fondo.monto_asignado, 85000)
        self.assertEqual(fondo.saldo, 15000)

    def test_pagos_en_todos_los_estados(self):
        estados = set(self.env["ong.pago"].search([]).mapped("estado"))
        self.assertEqual(estados, {"programado", "aprobado", "pagado", "enviado", "observado", "justificado"})

    def test_hay_una_justificacion_vencida(self):
        pago = self.env.ref("ong_demo_datos.pago_rio_claro_2")
        self.assertEqual(pago.fecha_limite_justificacion, fields.Date.to_date("2026-11-01"))
        self.assertIn(pago, self.env["ong.pago"].search([("plazo_vencido", "=", True)]))

    def test_enviados_con_evidencia(self):
        for pago in self.env["ong.pago"].search([("estado", "in", ("enviado", "observado", "justificado"))]):
            self.assertTrue(pago._evidencias(), f"Sin evidencia: {pago.display_name}")

    def test_siete_celulas_y_coordinacion(self):
        celulas = self.env["project.project"].search([("name", "=like", "Célula %")])
        self.assertEqual(len(celulas), 7)
        self.assertEqual(self.env.ref("ong_demo_datos.celula_rio_claro").user_id, self.env.ref("ong_demo_datos.usuario_francisco"))

    def test_beneficiarios_anonimos_por_celula(self):
        conteo = [
            self.env.ref(f"ong_demo_datos.celula_{c}").ong_beneficiario_count
            for c in ("rio_claro", "valle_alto", "las_lomas")
        ]
        self.assertEqual(conteo, [38, 33, 22])

    def test_actividades_con_monto_y_partida(self):
        actividades = self.env["project.task"].search([("ong_asignacion_id", "!=", False)])
        self.assertGreaterEqual(len(actividades), 30)
        self.assertTrue(all(actividades.mapped("ong_partida_id")))

    def test_sin_tour_ni_odoobot(self):
        admin = self.env.ref("base.user_admin")
        self.assertFalse(admin.tour_enabled)
        self.assertEqual(admin.odoobot_state, "disabled")

    def test_nombre_de_la_organizacion(self):
        self.assertEqual(self.env.ref("base.main_company").name, "Acorde360")
