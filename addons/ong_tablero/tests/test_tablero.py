from odoo import fields
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestTablero(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        donante = cls.env["res.partner"].create({"name": "Donante Ficticio"})
        cls.fondo = cls.env["ong.fondo"].create(
            {"name": "Fondo Tablero", "donante_id": donante.id, "monto": 1000.0, "currency_id": cls.env.ref("base.USD").id}
        )
        cls.fondo.action_activar()
        cls.coordinadora = new_test_user(
            cls.env, login="coord_cifras", groups="base.group_user,project.group_project_user,ong_fondos.group_ong_coordinador_celula"
        )
        celula = cls.env["project.project"].create({"name": "Núcleo Tablero", "user_id": cls.coordinadora.id})
        asignacion = cls.env["ong.asignacion"].create({"fondo_id": cls.fondo.id, "proyecto_id": celula.id, "monto": 600.0})
        cls.env["ong.beneficiario"].create([{"proyecto_id": celula.id, "rango_edad": "06_08", "sexo": "nina"} for _ in range(2)])
        pago = cls.env["ong.pago"].create({"asignacion_id": asignacion.id, "monto": 250, "fecha_programada": "2026-03-01"})
        pago.action_aprobar()
        pago.action_pagar()
        cls.env["ong.pago"].create({"asignacion_id": asignacion.id, "monto": 100, "fecha_programada": "2099-01-01"})

    def _cifra(self, datos, clave):
        return next(c for c in datos["cifras"] if c["clave"] == clave)

    def test_cifras_del_fondo(self):
        # Como la coordinadora del núcleo: solo ve lo suyo, aunque la base traiga el escenario de la demo.
        datos = self.env["ong.tablero"].with_user(self.coordinadora).obtener_datos()
        celula = next(f for f in datos["por_celula"] if f["celula"] == "Núcleo Tablero")
        self.assertEqual((celula["asignado"], celula["pagado"], celula["justificado"]), (600, 250, 0))
        self.assertEqual({p["celula"] for p in datos["pendientes"]}, {"Núcleo Tablero"})
        self.assertTrue(any(p["celula"] == "Núcleo Tablero" for p in datos["proximos_pagos"]))

    def test_pendientes_vencidos_primero(self):
        pendientes = self.env["ong.tablero"].obtener_datos()["pendientes"]
        self.assertLessEqual(len(pendientes), 6)
        vencidos = [p["dias"] < 0 for p in pendientes]
        self.assertEqual(vencidos, sorted(vencidos, reverse=True), "Los vencidos van arriba")

    def test_usuario_y_rol_visibles(self):
        coordinadora = new_test_user(
            self.env, login="coord_tablero", groups="base.group_user,project.group_project_user,ong_fondos.group_ong_coordinador_celula"
        )
        datos = self.env["ong.tablero"].with_user(coordinadora).obtener_datos()
        self.assertEqual(datos["usuario"]["nombre"], coordinadora.name)
        self.assertEqual(datos["usuario"]["rol"], "Coordinación de núcleo")

    def test_navegacion_segun_rol(self):
        coordinadora = new_test_user(
            self.env, login="coord_nav", groups="base.group_user,project.group_project_user,ong_fondos.group_ong_coordinador_celula"
        )
        datos = self.env["ong.tablero"].with_user(coordinadora).obtener_navegacion()
        textos = [paso["texto"] for paso in datos["pasos"]] + [item["texto"] for item in datos["herramientas"]]
        textos += [item["texto"] for paso in datos["pasos"] for item in paso["items"]]
        self.assertIn("Beneficiarios", textos)
        self.assertNotIn("Ajustes", textos, "Solo administración ve Ajustes")
        self.assertNotIn("Rendición", textos, "La coordinación no emite la rendición al donante")
        numeros = [paso["numero"] for paso in datos["pasos"] if paso["numero"]]
        self.assertEqual(numeros, sorted(numeros), "Los pasos siguen el orden del dinero")

    def test_buscador(self):
        Tablero = self.env["ong.tablero"]
        self.assertEqual(Tablero.buscar("a"), [], "Con menos de 2 letras no se busca")
        por_donante = Tablero.buscar("Donante Ficticio")
        self.assertIn("Fondo Tablero", [r["nombre"] for r in por_donante])
        self.assertIn("Núcleo Tablero", [r["nombre"] for r in Tablero.buscar("Núcleo Tab")])

    def test_selector_ver_como(self):
        Tablero = self.env["ong.tablero"]
        coordinadora = new_test_user(
            self.env, login="coord_vc", groups="project.group_project_user,ong_fondos.group_ong_coordinador_celula"
        )
        cooperacion = new_test_user(self.env, login="coop_vc", groups="ong_fondos.group_ong_cooperacion")
        (coordinadora | cooperacion | self.env.ref("base.user_admin")).ong_ver_como = True
        self.env["ir.config_parameter"].set_param("ong_tablero.selector_roles", "True")

        personas = Tablero.with_user(coordinadora).obtener_ver_como()
        nombres = [p["nombre"] for p in personas]
        self.assertIn(cooperacion.name, nombres)
        self.assertNotIn(self.env.ref("base.user_admin").name, nombres, "Un administrador técnico nunca aparece")
        actual = next(p for p in personas if p["actual"])
        self.assertEqual(actual["rol"], "Coordinación de núcleo")

        otro = new_test_user(self.env, login="otro_vc", groups="base.group_user")
        self.assertEqual(Tablero.with_user(otro).obtener_ver_como(), [], "Fuera del selector no se ve")
        self.env["ir.config_parameter"].set_param("ong_tablero.selector_roles", False)
        self.assertEqual(Tablero.with_user(coordinadora).obtener_ver_como(), [], "Sin modo demo no hay selector")

    def test_impacto(self):
        datos = self.env["ong.tablero"].obtener_impacto()
        fila = next(f for f in datos["tabla"] if f["celula"] == "Núcleo Tablero")
        self.assertEqual((fila["alcanzados"], fila["ninas"]), (2, 2))
        self.assertEqual(fila["pagado"], 250)
        titulos = [k["titulo"] for k in datos["kpis"]]
        self.assertIn("Costo por beneficiario", titulos)

    def test_informes_por_vencer_solo_para_quien_rinde(self):
        self.fondo.write({"codigo": "PRY-T01", "fecha_proximo_informe": fields.Date.context_today(self.fondo)})
        cifra = self._cifra(self.env["ong.tablero"].obtener_datos(), "informes")
        self.assertTrue(cifra["alerta"])
        self.assertGreaterEqual(int(cifra["valor"]), 1)
        claves = [c["clave"] for c in self.env["ong.tablero"].with_user(self.coordinadora).obtener_datos()["cifras"]]
        self.assertNotIn("informes", claves, "La coordinación de un núcleo no rinde a financiadores")

    def test_buscador_por_codigo(self):
        self.fondo.codigo = "PRY-T02"
        self.assertIn("Fondo Tablero", [r["nombre"] for r in self.env["ong.tablero"].buscar("PRY-T02")])

    def test_matriz_nucleo_por_financiador(self):
        datos = self.env["ong.tablero"].obtener_matriz()
        fila = next(f for f in datos["filas"] if f["nombre"] == "Núcleo Tablero")
        columna = next(c for c in datos["columnas"] if c["nombre"] == "Donante Ficticio")
        posicion = datos["columnas"].index(columna)
        self.assertEqual(fila["celdas"][posicion]["texto"], "600")
        self.assertEqual(fila["dependencia"], 100)
        self.assertTrue(fila["riesgo"], "Un núcleo con un solo financiador depende de él")

    def test_matriz_respeta_permisos(self):
        otra = self.env["project.project"].create({"name": "Núcleo Ajeno Matriz"})
        self.env["ong.asignacion"].create({"fondo_id": self.fondo.id, "proyecto_id": otra.id, "monto": 100.0})
        nombres = [f["nombre"] for f in self.env["ong.tablero"].with_user(self.coordinadora).obtener_matriz()["filas"]]
        self.assertIn("Núcleo Tablero", nombres)
        self.assertNotIn("Núcleo Ajeno Matriz", nombres)

    def test_dona_suma_el_monto_del_proyecto(self):
        # La coordinación no ve los núcleos ajenos, pero su parte va aparte: la dona no la confunde
        # con «Por asignar» ni exagera el peso del núcleo propio.
        otra = self.env["project.project"].create({"name": "Núcleo Ajeno Dona"})
        self.env["ong.asignacion"].create({"fondo_id": self.fondo.id, "proyecto_id": otra.id, "monto": 300.0})
        Tablero = self.env["ong.tablero"].with_user(self.coordinadora)
        dona = Tablero._distribucion(self.fondo.with_user(self.coordinadora))
        self.assertEqual(dona["etiquetas"], ["Núcleo Tablero", "Otros núcleos", "Por asignar"])
        self.assertEqual(dona["valores"], [600.0, 300.0, 100.0])
        self.assertNotIn("Otros núcleos", self.env["ong.tablero"]._distribucion(self.fondo)["etiquetas"])
