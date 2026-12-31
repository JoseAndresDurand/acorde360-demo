from odoo import fields
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestEscenario(TransactionCase):
    def test_fondo_principal_vigente_en_dolares(self):
        fondo = self.env.ref("ong_demo_datos.fondo_orquestas")
        self.assertEqual(fondo.estado, "vigente")
        self.assertEqual(fondo.currency_id, self.env.ref("base.USD"))

    def test_tres_monedas(self):
        monedas = self.env["ong.fondo"].search([]).mapped("currency_id")
        self.assertLessEqual(self.env.ref("base.USD") | self.env.ref("base.EUR") | self.env.ref("base.PEN"), monedas)
        self.assertEqual(self.env.ref("base.main_company").currency_id, self.env.ref("base.PEN"))

    def test_hay_un_proyecto_por_estado(self):
        fondos = (
            self.env.ref("ong_demo_datos.fondo_orquestas")
            | self.env.ref("ong_demo_datos.fondo_instrumentos")
            | self.env.ref("ong_demo_datos.fondo_coro_2025")
        )
        self.assertEqual(set(fondos.mapped("estado")), {"vigente", "borrador", "cerrado"})

    def test_saldo_del_proyecto_principal(self):
        fondo = self.env.ref("ong_demo_datos.fondo_orquestas")
        self.assertEqual(fondo.monto_asignado, 85000)
        self.assertEqual(fondo.saldo, 15000)

    def test_pagos_en_todos_los_estados(self):
        estados = set(self.env["ong.pago"].search([]).mapped("estado"))
        self.assertEqual(estados, {"programado", "aprobado", "pagado", "enviado", "observado", "justificado"})

    def test_hay_una_justificacion_vencida(self):
        pago = self.env.ref("ong_demo_datos.pago_rio_claro_2")
        self.assertEqual(pago.fecha_limite_justificacion, fields.Date.to_date("2026-11-01"))
        self.assertIn(pago, self.env["ong.pago"].search([("plazo_vencido", "=", True)]))

    def test_enviados_con_evidencia(self):
        for pago in self.env["ong.pago"].search([("estado", "in", ("enviado", "observado", "justificado"))]):
            self.assertTrue(pago._evidencias(), f"Sin evidencia: {pago.display_name}")

    def test_veinticinco_nucleos_con_codigo_y_coordinacion(self):
        celulas = self.env["project.project"].search([("name", "=like", "Núcleo %")])
        self.assertEqual(len(celulas), 25)
        self.assertTrue(all(celulas.mapped("ong_codigo")))
        self.assertTrue(all(0 < a <= 100 for a in celulas.mapped("ong_asistencia")))
        self.assertEqual(self.env.ref("ong_demo_datos.celula_rio_claro").user_id, self.env.ref("ong_demo_datos.usuario_francisco"))

    def test_beneficiarios_anonimos_por_celula(self):
        conteo = [
            self.env.ref(f"ong_demo_datos.celula_{c}").ong_beneficiario_count
            for c in ("rio_claro", "valle_alto", "las_lomas")
        ]
        self.assertEqual(conteo, [114, 99, 66])

    def test_actividades_con_monto_rubro_y_resultado(self):
        actividades = self.env["project.task"].search([("ong_asignacion_id", "!=", False)])
        self.assertGreaterEqual(len(actividades), 30)
        self.assertTrue(all(actividades.mapped("ong_partida_id")))
        self.assertTrue(all(actividades.mapped("ong_resultado")))

    def test_sin_tour_ni_odoobot(self):
        admin = self.env.ref("base.user_admin")
        self.assertFalse(admin.tour_enabled)
        self.assertEqual(admin.odoobot_state, "disabled")

    def test_nombre_de_la_organizacion(self):
        self.assertEqual(self.env.ref("base.main_company").name, "Odoo-Simulador")
        self.assertNotIn("Acorde360", self.env.ref("ong_demo_datos.donante_amigos").name)

    def test_financiadores_de_cinco_tipos(self):
        tipos = set(self.env["ong.fondo"].search([]).mapped("donante_id.ong_tipo_financiador"))
        self.assertEqual(tipos, {"cooperacion", "fundacion", "empresa", "gobierno", "personas"})

    def test_proyecto_principal_con_codigo_convenio_y_marco_logico(self):
        fondo = self.env.ref("ong_demo_datos.fondo_orquestas")
        self.assertEqual((fondo.codigo, fondo.convenio), ("PRY-024", "CONV-2026-003"))
        self.assertEqual(set(fondo.indicador_ids.mapped("resultado")), {"r1", "r2", "r3", "r4", "r5"})

    def test_hay_informes_por_vencer(self):
        # Fechas fijas del escenario: el 05-01-2027 vence el informe anual de «Coros que Suenan».
        fondo = self.env.ref("ong_demo_datos.fondo_coros")
        self.assertEqual(fondo.fecha_proximo_informe, fields.Date.to_date("2027-01-05"))
        self.assertEqual(fondo.idioma_informe, "fr")

    def test_proyectos_con_responsable_objetivo_y_calendario(self):
        fondos = self.env["ong.fondo"].search([("codigo", "!=", False), ("estado", "in", ("vigente", "cerrado"))])
        fondos = fondos.filtered(lambda f: f.get_external_id()[f.id].startswith("ong_demo_datos."))
        self.assertEqual(len(fondos), 10)
        for fondo in fondos:
            self.assertTrue(fondo.responsable_id and fondo.objetivo and fondo.informe_ids, fondo.name)
        crecer = self.env.ref("ong_demo_datos.fondo_crecer")
        self.assertEqual(len(crecer.informe_ids), 4, "Un año con informe trimestral")
        self.assertEqual(crecer.fecha_proximo_informe, fields.Date.to_date("2027-01-10"))

    def test_completar_no_pisa_lo_editado(self):
        fondo = self.env.ref("ong_demo_datos.fondo_orquestas")
        informes = fondo.informe_ids
        fondo.objetivo = "Objetivo editado en la demo"
        self.env["ong.escenario"].completar_proyectos()
        self.assertEqual(fondo.objetivo, "Objetivo editado en la demo")
        self.assertEqual(fondo.informe_ids, informes, "No duplica el calendario")

    def test_completar_no_deja_rastro_en_el_historial(self):
        # Como en una base ya creada: sin calendario, la actualización lo arma sin escribir en el historial.
        fondo = self.env.ref("ong_demo_datos.fondo_orquestas")
        fondo.informe_ids.unlink()
        fondo.fecha_proximo_informe = "2027-01-15"
        self.env.cr.flush()
        self.env.cr.precommit.run()
        antes = fondo.message_ids
        self.env["ong.escenario"].completar_proyectos()
        self.env.cr.flush()
        self.env.cr.precommit.run()
        fondo.invalidate_recordset(["message_ids"])
        self.assertEqual(fondo.fecha_proximo_informe, fields.Date.to_date("2027-03-15"))
        self.assertEqual(fondo.message_ids, antes)

    def test_ningun_pago_se_aprobo_despues_del_corte(self):
        aprobados = self.env["ong.pago"].search([("estado", "=", "aprobado")])
        self.assertTrue(aprobados)
        self.assertLessEqual(max(aprobados.mapped("fecha_aprobacion")), fields.Date.to_date("2026-12-18"))

    def test_ampliar_no_duplica(self):
        Celula, Pago = self.env["project.project"], self.env["ong.pago"]
        antes = (Celula.search_count([]), Pago.search_count([]))
        self.env["ong.escenario"].ampliar_nucleos()
        self.assertEqual((Celula.search_count([]), Pago.search_count([])), antes)

    def test_ampliacion_comparte_etapas_y_no_gasta_mas_de_lo_pagado(self):
        rio_claro = self.env.ref("ong_demo_datos.celula_rio_claro")
        self.assertEqual(self.env.ref("ong_demo_datos.celula_selva_alta").type_ids, rio_claro.type_ids)
        for clave in ("semilleros", "amazonia", "barrios"):
            for asignacion in self.env.ref(f"ong_demo_datos.fondo_{clave}").asignacion_ids:
                tareas = self.env["project.task"].search([("ong_asignacion_id", "=", asignacion.id)])
                self.assertTrue(tareas, asignacion.display_name)
                self.assertLessEqual(sum(tareas.mapped("ong_monto_ejecutado")), asignacion.monto_pagado)

    def test_francisco_solo_ve_su_nucleo(self):
        francisco = self.env.ref("ong_demo_datos.usuario_francisco")
        celulas = self.env["project.project"].with_user(francisco).search([("ong_codigo", "!=", False)])
        self.assertEqual(celulas, self.env.ref("ong_demo_datos.celula_rio_claro"))

    def test_campana_de_libre_disposicion(self):
        fondo = self.env.ref("ong_demo_datos.fondo_apadrina")
        self.assertFalse(fondo.restringido)
        self.assertEqual(fondo.origen, "campana")
