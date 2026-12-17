from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestMarca(TransactionCase):
    def test_empresa_con_marca(self):
        empresa = self.env.ref("base.main_company")
        self.assertTrue(empresa.logo, "La empresa debe tener el logotipo de la marca")
        self.assertEqual(empresa.primary_color, "#0073D6")

    def test_icono_de_la_app(self):
        menu = self.env.ref("ong_fondos.ong_menu_root")
        self.assertEqual(menu.web_icon, "ong_marca,static/description/icon.png")
