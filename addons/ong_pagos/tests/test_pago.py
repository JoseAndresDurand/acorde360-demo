from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged

from odoo.addons.ong_pagos.models.ong_pago import PLAZO_JUSTIFICACION_DIAS


@tagged("post_install", "-at_install")
class TestPago(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        donante = cls.env["res.partner"].create({"name": "Donante Ficticio"})
        fondo = cls.env["ong.fondo"].create({"name": "Fondo de prueba", "donante_id": donante.id, "monto": 1000.0})
        fondo.action_activar()
        celula = cls.env["project.project"].create({"name": "Célula de prueba"})
        cls.asignacion = cls.env["ong.asignacion"].create(
            {"fondo_id": fondo.id, "proyecto_id": celula.id, "monto": 600.0}
        )

    def _programar(self, monto):
        return self.env["ong.pago"].create(
            {"asignacion_id": self.asignacion.id, "monto": monto, "fecha_programada": "2026-06-01"}
        )

    def test_ciclo_completo_con_alerta(self):
        pago = self._programar(300)
        pago.action_aprobar()
        pago.action_pagar()
        hoy = fields.Date.context_today(pago)
        self.assertEqual(pago.fecha_pago, hoy)
        self.assertEqual(pago.fecha_limite_justificacion, fields.Date.add(hoy, days=PLAZO_JUSTIFICACION_DIAS))
        self.assertEqual(len(pago.activity_ids), 1, "Al pagar se crea la alerta de justificación")
        self.assertEqual(self.asignacion.monto_pagado, 300)

        pago.justificacion = "Compra de cuadernos y lápices para 40 estudiantes."
        pago.action_justificar()
        self.assertEqual(pago.estado, "justificado")
        self.assertFalse(pago.activity_ids, "Al justificar, la alerta se cierra")

    def test_no_se_paga_sin_aprobar(self):
        pago = self._programar(100)
        with self.assertRaises(UserError):
            pago.action_pagar()

    def test_no_se_justifica_sin_texto(self):
        pago = self._programar(100)
        pago.action_aprobar()
        pago.action_pagar()
        with self.assertRaises(UserError):
            pago.action_justificar()

    def test_pagos_no_superan_la_asignacion(self):
        self._programar(400)
        self.assertEqual(self.asignacion.monto_por_programar, 200)
        with self.assertRaises(ValidationError):
            self._programar(300)

    def test_asignacion_no_baja_de_lo_programado(self):
        self._programar(500)
        with self.assertRaises(ValidationError):
            self.asignacion.monto = 400

    def test_monto_fijo_tras_aprobar(self):
        pago = self._programar(100)
        pago.action_aprobar()
        with self.assertRaises(UserError):
            pago.monto = 150

    def test_no_se_borra_un_pago_aprobado(self):
        pago = self._programar(100)
        pago.action_aprobar()
        with self.assertRaises(UserError):
            pago.unlink()

    def test_no_se_paga_con_fondo_cerrado(self):
        pago = self._programar(100)
        pago.action_aprobar()
        self.asignacion.fondo_id.action_cerrar()
        with self.assertRaises(UserError):
            pago.action_pagar()
