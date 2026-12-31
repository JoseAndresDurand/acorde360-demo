import re

from odoo.tests import HttpCase, new_test_user, tagged


@tagged("post_install", "-at_install")
class TestPortada(HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.direccion = new_test_user(cls.env, login="dir_portada", groups="ong_fondos.group_ong_gestion_central")
        cls.fuera = new_test_user(cls.env, login="fuera_portada", groups="base.group_user")
        cls.admin = cls.env.ref("base.user_admin")
        # El administrador se marca a propósito: la portada debe ignorarlo igual.
        (cls.direccion | cls.admin).ong_ver_como = True
        cls.env["ir.config_parameter"].set_param("ong_tablero.selector_roles", "True")

    def setUp(self):
        super().setUp()
        self.authenticate(None, None)

    def _csrf(self, url="/web/login"):
        return re.search(r'name="csrf_token" value="([^"]+)"', self.url_open(url).text).group(1)

    def _entrar(self, usuario_id, csrf=None):
        datos = {"usuario_id": usuario_id, "csrf_token": csrf or self._csrf()}
        return self.url_open("/ong/entrar", data=datos, allow_redirects=False)

    def _destino(self, respuesta):
        return respuesta.headers.get("Location", "").split("?")[0]

    def test_portada_sin_contrasena(self):
        pagina = self.url_open("/web/login").text
        self.assertIn(self.direccion.name, pagina)
        self.assertNotIn('name="password"', pagina)
        self.assertNotIn(f'value="{self.admin.id}"', pagina, "El administrador técnico nunca se ofrece")

    def test_entrar_con_un_rol(self):
        self.assertTrue(self._destino(self._entrar(self.direccion.id)).endswith("/odoo"))
        self.assertEqual(self.url_open("/odoo", allow_redirects=False).status_code, 200)

    def test_portada_con_la_sesion_abierta(self):
        self._entrar(self.direccion.id)
        pagina = self.url_open("/web/login").text
        self.assertIn("/ong/entrar", pagina)
        self.assertNotIn('name="password"', pagina)
        self.assertTrue(self._destino(self._entrar(self.direccion.id)).endswith("/odoo"))
        respuesta = self.url_open("/web/login?redirect=/odoo", allow_redirects=False)
        self.assertTrue(self._destino(respuesta).endswith("/odoo"))

    def test_no_se_entra_como_otro_usuario(self):
        csrf = self._csrf()
        for valor in (self.admin.id, self.fuera.id, "", "abc", "-1"):
            respuesta = self._entrar(valor, csrf)
            self.assertTrue(self._destino(respuesta).endswith("/web/login"), f"Se aceptó {valor!r}")

    def test_sin_token_csrf_se_rechaza(self):
        respuesta = self.url_open("/ong/entrar", data={"usuario_id": self.direccion.id}, allow_redirects=False)
        self.assertEqual(respuesta.status_code, 400)

    def test_acceso_tecnico(self):
        self.assertIn('name="password"', self.url_open("/web/login?acceso=tecnico").text)

    def test_modo_demo_apagado(self):
        csrf = self._csrf()
        self.env["ir.config_parameter"].set_param("ong_tablero.selector_roles", False)
        self.assertIn('name="password"', self.url_open("/web/login").text)
        self.assertTrue(self._destino(self._entrar(self.direccion.id, csrf)).endswith("/web/login"))
