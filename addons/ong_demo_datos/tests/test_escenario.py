from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestEscenario(TransactionCase):
    def test_fondo_principal_vigente_en_dolares(self):
        fondo = self.env.ref("ong_demo_datos.fondo_educacion_rural")
        self.assertEqual(fondo.estado, "vigente")
        self.assertEqual(fondo.currency_id, self.env.ref("base.USD"))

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
        pagos = self.env["ong.pago"].search([("fondo_id", "=", self.env.ref("ong_demo_datos.fondo_educacion_rural").id)])
        self.assertEqual(set(pagos.mapped("estado")), {"programado", "aprobado", "pagado", "justificado"})

    def test_hay_una_justificacion_vencida(self):
        pago = self.env.ref("ong_demo_datos.pago_rio_claro_2")
        self.assertEqual(pago.fecha_limite_justificacion, fields.Date.to_date("2026-11-01"))
        vencidos = self.env["ong.pago"].search(
            [("estado", "=", "pagado"), ("fecha_limite_justificacion", "<", fields.Date.today())]
        )
        self.assertIn(pago, vencidos)

    def test_sin_tour_de_bienvenida(self):
        self.assertFalse(self.env.ref("base.user_admin").tour_enabled)

    def test_nombre_de_la_organizacion(self):
        self.assertEqual(self.env.ref("base.main_company").name, "Acorde360")

    def test_beneficiarios_por_celula(self):
        conteo = {
            self.env.ref(f"ong_demo_datos.celula_{c}").ong_beneficiario_count
            for c in ("rio_claro", "valle_alto", "las_lomas")
        }
        self.assertEqual(conteo, {14, 12, 10})
