from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestAsignacion(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        donante = cls.env["res.partner"].create({"name": "Donante Ficticio"})
        cls.fondo = cls.env["ong.fondo"].create(
            {"name": "Fondo de prueba", "donante_id": donante.id, "monto": 1000.0}
        )
        cls.fondo.action_activar()
        cls.celula = cls.env["project.project"].create({"name": "Núcleo de prueba"})

    def _asignar(self, monto, fondo=None):
        return self.env["ong.asignacion"].create(
            {"fondo_id": (fondo or self.fondo).id, "proyecto_id": self.celula.id, "monto": monto}
        )

    def test_saldo_se_descuenta(self):
        self._asignar(300)
        self._asignar(200)
        self.assertEqual(self.fondo.monto_asignado, 500)
        self.assertEqual(self.fondo.saldo, 500)
        self.assertEqual(self.celula.ong_asignacion_count, 2)

    def test_nombre_legible(self):
        asignacion = self._asignar(100)
        self.assertEqual(asignacion.display_name, "Núcleo de prueba · Fondo de prueba")

    def test_no_se_asigna_mas_que_el_saldo(self):
        self._asignar(800)
        with self.assertRaises(ValidationError):
            self._asignar(300)

    def test_no_se_reduce_el_fondo_bajo_lo_asignado(self):
        self._asignar(800)
        with self.assertRaises(ValidationError):
            self.fondo.monto = 500

    def test_no_se_edita_asignacion_de_fondo_cerrado(self):
        asignacion = self._asignar(100)
        self.fondo.action_cerrar()
        with self.assertRaises(ValidationError):
            asignacion.monto = 200

    def test_no_cambia_moneda_con_asignaciones(self):
        self._asignar(100)
        with self.assertRaises(UserError):
            self.fondo.currency_id = self.env.ref("base.EUR")

    def test_solo_desde_fondo_vigente(self):
        borrador = self.env["ong.fondo"].create(
            {"name": "Fondo en borrador", "donante_id": self.fondo.donante_id.id, "monto": 1000.0}
        )
        with self.assertRaises(ValidationError):
            self._asignar(100, fondo=borrador)

    def test_monto_en_dolares_para_la_matriz(self):
        usd = self.env.ref("base.USD")
        self.fondo.currency_id = usd
        asignacion = self._asignar(250)
        self.assertEqual(asignacion.monto_usd, 250)
        self.assertEqual(asignacion.donante_id, self.fondo.donante_id)
