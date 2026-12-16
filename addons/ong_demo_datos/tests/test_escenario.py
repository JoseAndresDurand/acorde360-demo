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
