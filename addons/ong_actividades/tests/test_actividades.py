from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestActividades(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        donante = cls.env["res.partner"].create({"name": "Donante Ficticio"})
        cls.fondo = cls.env["ong.fondo"].create({"name": "Fondo Actividades", "donante_id": donante.id, "monto": 1000})
        cls.fondo.action_activar()
        cls.celula = cls.env["project.project"].create({"name": "Célula Actividades"})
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
