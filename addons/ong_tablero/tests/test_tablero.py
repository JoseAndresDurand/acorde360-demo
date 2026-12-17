from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestTablero(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        donante = cls.env["res.partner"].create({"name": "Donante Ficticio"})
        cls.fondo = cls.env["ong.fondo"].create({"name": "Fondo Tablero", "donante_id": donante.id, "monto": 1000.0})
        cls.fondo.action_activar()
        celula = cls.env["project.project"].create({"name": "Célula Tablero"})
        asignacion = cls.env["ong.asignacion"].create({"fondo_id": cls.fondo.id, "proyecto_id": celula.id, "monto": 600.0})
        cls.env["ong.beneficiario"].create([{"proyecto_id": celula.id, "rango_edad": "06_08"} for _ in range(2)])
        pago = cls.env["ong.pago"].create({"asignacion_id": asignacion.id, "monto": 250, "fecha_programada": "2026-03-01"})
        pago.action_aprobar()
        pago.action_pagar()
        cls.env["ong.pago"].create({"asignacion_id": asignacion.id, "monto": 100, "fecha_programada": "2099-01-01"})

    def _cifra(self, datos, clave):
        return next(c for c in datos["cifras"] if c["clave"] == clave)

    def test_cifras_del_fondo(self):
        datos = self.env["ong.tablero"].obtener_datos()
        celula = next(f for f in datos["por_celula"] if f["celula"] == "Célula Tablero")
        self.assertEqual((celula["asignado"], celula["pagado"], celula["justificado"]), (600, 250, 0))
        self.assertTrue(any(p["celula"] == "Célula Tablero" for p in datos["pendientes"]))
        self.assertTrue(any(p["celula"] == "Célula Tablero" for p in datos["proximos_pagos"]))

    def test_usuario_y_rol_visibles(self):
        coordinadora = new_test_user(
            self.env, login="coord_tablero", groups="base.group_user,project.group_project_user,ong_beneficiarios.group_ong_coordinador_celula"
        )
        datos = self.env["ong.tablero"].with_user(coordinadora).obtener_datos()
        self.assertEqual(datos["usuario"]["nombre"], coordinadora.name)
        self.assertEqual(datos["usuario"]["rol"], "Coordinación de célula")

    def test_navegacion_segun_rol(self):
        coordinadora = new_test_user(
            self.env, login="coord_nav", groups="base.group_user,project.group_project_user,ong_beneficiarios.group_ong_coordinador_celula"
        )
        datos = self.env["ong.tablero"].with_user(coordinadora).obtener_navegacion()
        textos = [item["texto"] for item in datos["gestion"] + datos["herramientas"]]
        self.assertIn("Beneficiarios", textos)
        self.assertNotIn("Ajustes", textos, "Solo administración ve Ajustes")

    def test_buscador(self):
        Tablero = self.env["ong.tablero"]
        self.assertEqual(Tablero.buscar("a"), [], "Con menos de 2 letras no se busca")
        por_donante = Tablero.buscar("Donante Ficticio")
        self.assertIn("Fondo Tablero", [r["nombre"] for r in por_donante])
        self.assertIn("Célula Tablero", [r["nombre"] for r in Tablero.buscar("Célula Tab")])
