from odoo.exceptions import UserError, ValidationError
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
