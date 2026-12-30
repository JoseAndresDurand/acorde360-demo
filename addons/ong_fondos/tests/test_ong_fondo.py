from odoo.exceptions import AccessError, UserError, ValidationError
from odoo import fields
from odoo.tests import TransactionCase, new_test_user, tagged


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

    def test_al_activar_se_arma_el_calendario_de_informes(self):
        fondo = self._crear_fondo(fecha_inicio="2027-01-01", fecha_fin="2027-12-31", frecuencia_informe="trimestral")
        self.assertFalse(fondo.informe_ids)
        fondo.action_activar()
        self.assertEqual(len(fondo.informe_ids), 4)
        self.assertEqual(
            [str(f) for f in fondo.informe_ids.mapped("fecha_hasta")],
            ["2027-03-31", "2027-06-30", "2027-09-30", "2027-12-31"],
        )
        self.assertEqual(fondo.fecha_proximo_informe, fields.Date.to_date("2027-04-15"))
        with self.assertRaises(UserError):
            fondo.action_crear_calendario()

    def test_calendario_corta_el_ultimo_periodo_en_el_fin_de_vigencia(self):
        fondo = self._crear_fondo(fecha_inicio="2027-01-31", fecha_fin="2027-08-15", frecuencia_informe="semestral")
        fondo.action_activar()
        self.assertEqual(len(fondo.informe_ids), 2)
        self.assertEqual(fondo.informe_ids[-1].fecha_hasta, fondo.fecha_fin)

    def test_marcar_enviado_pasa_al_siguiente_informe(self):
        fondo = self._crear_fondo(fecha_inicio="2027-01-01", fecha_fin="2027-12-31", frecuencia_informe="semestral")
        fondo.action_activar()
        primero, segundo = fondo.informe_ids
        monitoreo = new_test_user(self.env, login="monitoreo_informes", groups="ong_fondos.group_ong_cooperacion")
        primero.with_user(monitoreo).action_marcar_enviado()
        self.assertEqual(primero.situacion, "enviado")
        self.assertEqual(fondo.fecha_proximo_informe, segundo.fecha_limite)
        self.assertIn("enviado al financiador", fondo.message_ids[0].body)
        self.assertEqual(fondo.message_ids[0].author_id, monitoreo.partner_id)
        with self.assertRaises(UserError):
            primero.action_marcar_enviado()

    def test_coordinacion_no_marca_informes(self):
        fondo = self._crear_fondo(fecha_inicio="2027-01-01", fecha_fin="2027-12-31", frecuencia_informe="anual")
        fondo.action_activar()
        coordinacion = new_test_user(self.env, login="coord_informes", groups="ong_fondos.group_ong_coordinador_celula")
        with self.assertRaises(AccessError):
            fondo.informe_ids.with_user(coordinacion).action_marcar_enviado()

    def test_situacion_del_informe(self):
        hoy = fields.Date.context_today(self.env.user)
        fondo = self._crear_fondo()
        informe = self.env["ong.informe"].create({"name": "Prueba", "fondo_id": fondo.id, "fecha_limite": hoy})
        self.assertEqual(informe.situacion, "proximo")
        informe.fecha_limite = fields.Date.subtract(hoy, days=1)
        self.assertEqual(informe.situacion, "vencido")
        informe.fecha_limite = fields.Date.add(hoy, days=60)
        self.assertEqual(informe.situacion, "pendiente")

    def test_avance_del_tiempo(self):
        hoy = fields.Date.context_today(self.env.user)
        fondo = self._crear_fondo(fecha_inicio=fields.Date.subtract(hoy, days=49), fecha_fin=fields.Date.add(hoy, days=50))
        self.assertEqual(fondo.avance_tiempo, 50)
        fondo.write({"fecha_inicio": fields.Date.add(hoy, days=10), "fecha_fin": fields.Date.add(hoy, days=20)})
        self.assertEqual(fondo.avance_tiempo, 0)

    def test_tipo_de_cambio_solo_si_no_es_dolar(self):
        self.assertFalse(self._crear_fondo(currency_id=self.env.ref("base.USD").id).tipo_cambio)
        euro = self.env.ref("base.EUR")
        euro.active = True
        self.assertRegex(self._crear_fondo(currency_id=euro.id).tipo_cambio, r"^1 EUR = \d+,\d{2} USD$")

    def test_se_encuentra_por_codigo(self):
        fondo = self._crear_fondo(codigo="PRY-999")
        self.assertIn(fondo, self.env["ong.fondo"].search([("display_name", "ilike", "PRY-999")]))
