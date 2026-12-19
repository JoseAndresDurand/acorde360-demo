from odoo.tests import TransactionCase, tagged
from odoo.tools.safe_eval import safe_eval, time

from odoo.addons.ong_pagos.tests.common import justificar


@tagged("post_install", "-at_install")
class TestRendicion(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        donante = cls.env["res.partner"].create({"name": "Donante Ficticio"})
        cls.fondo = cls.env["ong.fondo"].create({"name": "Fondo Rendible", "donante_id": donante.id, "monto": 1000.0})
        cls.fondo.action_activar()
        celula = cls.env["project.project"].create({"name": "Núcleo Informe"})
        asignacion = cls.env["ong.asignacion"].create({"fondo_id": cls.fondo.id, "proyecto_id": celula.id, "monto": 600.0})
        # Comprensión y no `[{...}] * 3`: esa forma repite el MISMO diccionario tres veces,
        # create() le pone el código al primero y los otros dos heredan ese mismo código.
        cls.env["ong.beneficiario"].create([{"proyecto_id": celula.id, "rango_edad": "09_11", "sexo": "nina"} for _ in range(3)])
        Pago = cls.env["ong.pago"]
        justificado = Pago.create({"asignacion_id": asignacion.id, "monto": 200, "fecha_programada": "2026-05-01"})
        justificado.action_aprobar()
        justificado.action_pagar()
        justificar(justificado, "Útiles escolares <b>sin</b> HTML")
        pendiente = Pago.create({"asignacion_id": asignacion.id, "monto": 150, "fecha_programada": "2026-06-01"})
        pendiente.action_aprobar()
        pendiente.action_pagar()
        Pago.create({"asignacion_id": asignacion.id, "monto": 100, "fecha_programada": "2026-07-01"})
        cls.env["ong.indicador"].create([
            {"fondo_id": cls.fondo.id, "resultado": "r3", "name": "Familias en reuniones", "meta": 10, "logro": 4,
             "fuente": "Registro de asistencia de familias"},
            {"fondo_id": cls.fondo.id, "resultado": "r1", "name": "Horas de clase", "meta": 100, "logro": 90},
        ])

    def test_totales(self):
        totales = self.fondo._rendicion_totales()
        self.assertEqual(totales["asignado"], 600)
        self.assertEqual(totales["pagado"], 350)
        self.assertEqual(totales["justificado"], 200)
        self.assertEqual(totales["por_justificar"], 150)
        self.assertEqual(totales["beneficiarios"], 3)
        self.assertEqual(totales["saldo"], 400)

    def test_solo_pagos_realizados_en_el_detalle(self):
        self.assertEqual(len(self.fondo._rendicion_pagos()), 2)

    def test_informe_se_genera_y_escapa_texto(self):
        html, _tipo = self.env["ir.actions.report"]._render_qweb_html(
            "ong_rendicion.action_report_rendicion_fondo", self.fondo.ids
        )
        html = html.decode()
        self.assertIn("Fondo Rendible", html)
        self.assertIn("Núcleo Informe", html)
        # La justificación es texto del usuario: debe aparecer escapada, nunca como HTML.
        self.assertIn("&lt;b&gt;sin&lt;/b&gt;", html)

    def test_nombre_generico_del_archivo(self):
        # Mismo contexto que usa el controlador de descargas (web/controllers/report.py).
        informe = self.env.ref("ong_rendicion.action_report_rendicion_fondo")
        nombre = safe_eval(informe.print_report_name, {"object": self.fondo, "time": time})
        self.assertRegex(nombre, r"^rendición-financiador-\d{4}-\d{2}-\d{2}$")

    def test_fecha_de_emision_en_hora_de_peru(self):
        # 2026-12-17 02:00 UTC es todavía 2026-12-16 a las 21:00 en Lima.
        from unittest.mock import patch
        from datetime import datetime
        from odoo import fields
        with patch.object(fields.Datetime, "now", return_value=datetime(2026, 12, 17, 2, 0)):
            fondo = self.fondo.with_context(tz="America/Lima")
            fondo.invalidate_recordset(["rendicion_fecha"])
            self.assertEqual(str(fondo.rendicion_fecha), "2026-12-16")

    def test_marco_logico_en_orden_de_resultados(self):
        grupos = self.fondo._rendicion_indicadores()
        self.assertEqual([g[0] for g in grupos], ["R1 · Formación musical", "R3 · Familias que participan"])
        self.assertEqual(grupos[1][1][0]["avance"], 40)
        html = self.env["ir.actions.report"]._render_qweb_html(
            "ong_rendicion.action_report_rendicion_fondo", self.fondo.ids
        )[0].decode()
        self.assertIn("Registro de asistencia de familias", html)
