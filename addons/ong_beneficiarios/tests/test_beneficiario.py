from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestBeneficiario(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.coordinadora = new_test_user(
            cls.env, login="coordinadora", groups="ong_fondos.group_ong_coordinador_celula"
        )
        cls.finanzas = new_test_user(cls.env, login="finanzas", groups="base.group_user,project.group_project_user")
        Proyecto = cls.env["project.project"]
        cls.celula_propia = Proyecto.create({"name": "Núcleo propio", "user_id": cls.coordinadora.id})
        cls.celula_ajena = Proyecto.create({"name": "Núcleo ajeno"})
        Beneficiario = cls.env["ong.beneficiario"]
        cls.propio = Beneficiario.create({"proyecto_id": cls.celula_propia.id, "rango_edad": "09_11", "sexo": "nina"})
        cls.ajeno = Beneficiario.create({"proyecto_id": cls.celula_ajena.id, "rango_edad": "12_14", "sexo": "nino"})

    def test_codigo_anonimo_automatico(self):
        self.assertTrue(self.propio.codigo.startswith("BEN-"))
        self.assertNotEqual(self.propio.codigo, self.ajeno.codigo)

    def test_coordinadora_ve_solo_su_celula(self):
        visibles = self.env["ong.beneficiario"].with_user(self.coordinadora).search([])
        self.assertIn(self.propio, visibles)
        self.assertNotIn(self.ajeno, visibles)

    def test_sin_grupo_no_ve_beneficiarios(self):
        with self.assertRaises(AccessError):
            self.env["ong.beneficiario"].with_user(self.finanzas).search([])

    def test_conteo_visible_sin_ver_registros(self):
        celula = self.celula_propia.with_user(self.finanzas)
        self.assertEqual(celula.ong_beneficiario_count, 1)

    def test_riesgo_de_desercion_solo_como_cifra_del_nucleo(self):
        self.celula_propia.write({"ong_asistencia": 88.5, "ong_alumnos_riesgo": 1})
        self.assertEqual(self.celula_propia.ong_pct_riesgo, 100, "1 de 1 beneficiario activo")
        with self.assertRaises(ValidationError):
            self.celula_propia.ong_asistencia = 120
