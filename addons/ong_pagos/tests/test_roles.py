from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, new_test_user, tagged

from odoo.addons.ong_pagos.tests.common import adjuntar_evidencia


@tagged("post_install", "-at_install")
class TestRoles(TransactionCase):
    """Cada rol ve y hace solo lo suyo: la regla vive en el servidor, no en los botones."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.coordinador = new_test_user(
            cls.env, login="coord_roles", groups="project.group_project_user,ong_fondos.group_ong_coordinador_celula"
        )
        cls.cooperacion = new_test_user(
            cls.env, login="coop_roles", groups="project.group_project_user,ong_fondos.group_ong_cooperacion"
        )
        donante = cls.env["res.partner"].create({"name": "Donante Ficticio"})
        cls.fondo_propio = cls.env["ong.fondo"].create({"name": "Fondo propio", "donante_id": donante.id, "monto": 1000})
        cls.fondo_ajeno = cls.env["ong.fondo"].create({"name": "Fondo ajeno", "donante_id": donante.id, "monto": 1000})
        (cls.fondo_propio | cls.fondo_ajeno).action_activar()
        propia = cls.env["project.project"].create({"name": "Núcleo propio", "user_id": cls.coordinador.id})
        ajena = cls.env["project.project"].create({"name": "Núcleo ajeno"})
        Asignacion = cls.env["ong.asignacion"]
        a_propia = Asignacion.create({"fondo_id": cls.fondo_propio.id, "proyecto_id": propia.id, "monto": 500})
        a_ajena = Asignacion.create({"fondo_id": cls.fondo_ajeno.id, "proyecto_id": ajena.id, "monto": 500})
        Pago = cls.env["ong.pago"]
        cls.pago_propio = Pago.create({"asignacion_id": a_propia.id, "monto": 100, "fecha_programada": "2026-06-01"})
        cls.pago_ajeno = Pago.create({"asignacion_id": a_ajena.id, "monto": 100, "fecha_programada": "2026-06-01"})

    def test_coordinacion_solo_ve_lo_de_sus_celulas(self):
        fondos = self.env["ong.fondo"].with_user(self.coordinador).search([])
        self.assertIn(self.fondo_propio, fondos)
        self.assertNotIn(self.fondo_ajeno, fondos)
        pagos = self.env["ong.pago"].with_user(self.coordinador).search([])
        self.assertEqual(pagos, self.pago_propio)

    def test_coordinacion_no_aprueba_ni_cambia_montos(self):
        pago = self.pago_propio.with_user(self.coordinador)
        with self.assertRaises(AccessError):
            pago.action_aprobar()
        with self.assertRaises(AccessError):
            pago.write({"monto": 1})
        with self.assertRaises(AccessError):
            pago.write({"estado": "pagado"})

    def test_coordinacion_justifica_su_pago(self):
        self.pago_propio.action_aprobar()
        self.pago_propio.action_pagar()
        pago = self.pago_propio.with_user(self.coordinador)
        pago.justificacion = "Compra de cuadernos para 20 estudiantes."
        adjuntar_evidencia(pago)
        pago.action_enviar_justificacion()
        self.assertEqual(self.pago_propio.estado, "enviado")
        with self.assertRaises(AccessError, msg="El núcleo no aprueba su propia justificación"):
            pago.action_aprobar_justificacion()

    def test_cooperacion_lee_todo_pero_no_escribe(self):
        pagos = self.env["ong.pago"].with_user(self.cooperacion).search([])
        self.assertIn(self.pago_ajeno, pagos)
        self.assertIn(self.fondo_ajeno, self.env["ong.fondo"].with_user(self.cooperacion).search([]))
        with self.assertRaises(AccessError):
            self.pago_ajeno.with_user(self.cooperacion).write({"justificacion": "No me corresponde."})
        with self.assertRaises(AccessError):
            self.fondo_ajeno.with_user(self.cooperacion).write({"monto": 2000})

    def test_salud_del_proyecto_segun_el_rol(self):
        fondo = self.fondo_propio
        self.assertEqual((fondo.salud, fondo.avance_pagado), ("bien", 0))
        # Convenio terminado y nada pagado: atención por el desfase.
        fondo.write({"fecha_inicio": "2025-01-01", "fecha_fin": "2025-12-31"})
        self.assertEqual(fondo.with_user(self.cooperacion).salud, "atencion")
        self.assertEqual(fondo.with_user(self.coordinador).salud, "bien", "El núcleo no decide el ritmo de los pagos")
        # Un informe vencido es alerta para quien rinde, no para la coordinación de un núcleo.
        fondo.fecha_proximo_informe = "2026-01-15"
        self.assertEqual(fondo.with_user(self.cooperacion).salud, "alerta")
        self.assertIn("Informe", fondo.with_user(self.cooperacion).alertas)
        self.assertEqual(fondo.with_user(self.coordinador).salud, "bien")

    def test_informes_solo_de_mis_proyectos(self):
        Informe = self.env["ong.informe"]
        for fondo in (self.fondo_propio, self.fondo_ajeno):
            Informe.create({"name": "Anual", "fondo_id": fondo.id, "fecha_limite": "2027-01-15"})
        visibles = Informe.with_user(self.coordinador).search([])
        self.assertEqual(visibles.fondo_id, self.fondo_propio)
        self.assertIn(self.fondo_ajeno, Informe.with_user(self.cooperacion).search([]).fondo_id)

    def test_botones_solo_para_quien_puede_escribir(self):
        # La vista oculta «Enviar justificación» y bloquea el texto a quien solo lee.
        self.assertTrue(self.pago_propio.with_user(self.coordinador).puede_editar)
        self.assertFalse(self.pago_ajeno.with_user(self.cooperacion).puede_editar)
        self.assertTrue(self.pago_ajeno.puede_editar, "Dirección y el administrador sí editan")
