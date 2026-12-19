from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestActividades(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        donante = cls.env["res.partner"].create({"name": "Donante Ficticio"})
        cls.fondo = cls.env["ong.fondo"].create({"name": "Fondo Actividades", "donante_id": donante.id, "monto": 1000})
        cls.fondo.action_activar()
        cls.celula = cls.env["project.project"].create({"name": "Núcleo Actividades"})
        cls.asignacion = cls.env["ong.asignacion"].create(
            {"fondo_id": cls.fondo.id, "proyecto_id": cls.celula.id, "monto": 600}
        )
        cls.partida = cls.env["ong.partida"].create({"fondo_id": cls.fondo.id, "name": "Materiales", "monto": 400})

    def _actividad(self, ejecutado, partida=None):
        return self.env["project.task"].create({
            "name": "Compra de cuadernos",
            "project_id": self.celula.id,
            "ong_asignacion_id": self.asignacion.id,
            "ong_partida_id": (partida or self.partida).id,
            "ong_monto_presupuestado": 300,
            "ong_monto_ejecutado": ejecutado,
        })

    def test_ejecucion_por_partida(self):
        self._actividad(100)
        self._actividad(50)
        self.assertEqual(self.partida.monto_ejecutado, 150)
        self.assertEqual(self.partida.saldo, 250)
        self.assertAlmostEqual(self.partida.porcentaje_ejecucion, 37.5)

    def test_partidas_no_superan_el_fondo(self):
        with self.assertRaises(ValidationError):
            self.env["ong.partida"].create({"fondo_id": self.fondo.id, "name": "Docentes", "monto": 700})

    def test_partida_de_otro_fondo(self):
        donante = self.env["res.partner"].create({"name": "Otro Donante"})
        otro = self.env["ong.fondo"].create({"name": "Otro fondo", "donante_id": donante.id, "monto": 500})
        partida_ajena = self.env["ong.partida"].create({"fondo_id": otro.id, "name": "Transporte", "monto": 100})
        with self.assertRaises(ValidationError):
            self._actividad(10, partida_ajena)

    def test_indicador_del_marco_logico(self):
        Indicador = self.env["ong.indicador"]
        indicador = Indicador.create({
            "fondo_id": self.fondo.id, "resultado": "r1", "name": "Alumnos con asistencia de 80 % o más",
            "meta": 80, "logro": 60, "fuente": "Registro de asistencia",
        })
        self.assertEqual(indicador.avance, 75)
        self.assertIn(indicador, self.fondo.indicador_ids)
        with self.assertRaises(ValidationError):
            Indicador.create({"fondo_id": self.fondo.id, "resultado": "r2", "name": "Sin meta", "meta": 0})

    def test_actividad_aporta_a_un_resultado(self):
        actividad = self._actividad(10)
        actividad.ong_resultado = "r4"
        self.assertEqual(dict(actividad._fields["ong_resultado"].selection)["r4"], "R4 · Presentaciones y comunidad")

    def test_monitoreo_actualiza_logros_pero_no_borra(self):
        monitoreo = new_test_user(self.env, login="monitoreo_ml", groups="base.group_user,ong_fondos.group_ong_cooperacion")
        indicador = self.env["ong.indicador"].create(
            {"fondo_id": self.fondo.id, "resultado": "r5", "name": "Informes mensuales", "meta": 10}
        )
        indicador.with_user(monitoreo).logro = 7
        self.assertEqual(indicador.avance, 70)
        with self.assertRaises(AccessError):
            indicador.with_user(monitoreo).unlink()
