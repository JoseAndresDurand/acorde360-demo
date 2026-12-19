from odoo.exceptions import UserError, ValidationError
from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestOngFondo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.donante = cls.env["res.partner"].create({"name": "Donante Ficticio"})

    def _crear_fondo(self, **valores):
        return self.env["ong.fondo"].create(
            {"name": "Fondo de prueba", "donante_id": self.donante.id, "monto": 1000.0, **valores}
        )

    def test_valores_por_defecto(self):
        fondo = self._crear_fondo()
        self.assertEqual(fondo.estado, "borrador")
        self.assertEqual(fondo.currency_id, self.env.company.currency_id)

    def test_ciclo_de_estados(self):
        fondo = self._crear_fondo()
        fondo.action_activar()
        self.assertEqual(fondo.estado, "vigente")
        fondo.action_cerrar()
        self.assertEqual(fondo.estado, "cerrado")

    def test_monto_debe_ser_positivo(self):
        with self.assertRaises(ValidationError):
            self._crear_fondo(monto=0)

    def test_fechas_coherentes(self):
        with self.assertRaises(ValidationError):
            self._crear_fondo(fecha_inicio="2027-06-30", fecha_fin="2027-01-01")

    def test_no_se_reactiva_un_fondo_cerrado(self):
        fondo = self._crear_fondo()
        fondo.action_activar()
        fondo.action_cerrar()
        with self.assertRaises(UserError):
            fondo.action_activar()

    def test_no_se_cierra_un_borrador(self):
        fondo = self._crear_fondo()
        with self.assertRaises(UserError):
            fondo.action_cerrar()

    def test_dias_para_el_proximo_informe(self):
        hoy = fields.Date.context_today(self.env.user)
        fondo = self._crear_fondo(fecha_proximo_informe=fields.Date.add(hoy, days=5))
        self.assertEqual(fondo.dias_proximo_informe, 5)
        fondo.fecha_proximo_informe = fields.Date.subtract(hoy, days=2)
        self.assertEqual(fondo.dias_proximo_informe, -2)

    def test_tipo_de_cambio_solo_si_no_es_dolar(self):
        self.assertFalse(self._crear_fondo(currency_id=self.env.ref("base.USD").id).tipo_cambio)
        euro = self.env.ref("base.EUR")
        euro.active = True
        self.assertRegex(self._crear_fondo(currency_id=euro.id).tipo_cambio, r"^1 EUR = \d+,\d{2} USD$")

    def test_se_encuentra_por_codigo(self):
        fondo = self._crear_fondo(codigo="PRY-999")
        self.assertIn(fondo, self.env["ong.fondo"].search([("display_name", "ilike", "PRY-999")]))
