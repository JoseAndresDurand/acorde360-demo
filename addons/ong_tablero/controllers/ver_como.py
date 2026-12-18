from odoo import http
from odoo.exceptions import AccessDenied
from odoo.http import request


class OngVerComo(http.Controller):
    """Cambia la sesión a otro usuario de demostración sin pedir contraseña.

    Es el mismo mecanismo de Odoo para "volverse superusuario" (/web/become): se reemplaza el usuario
    de la sesión y se recalcula su token. Con candados:
      1. Solo si el modo demo está activo (parámetro de sistema ong_tablero.selector_roles).
      2. Solo desde un usuario del selector o desde un administrador técnico.
      3. Solo hacia un usuario del selector, que nunca es administrador técnico.
    Así, en una URL pública, el selector no lleva a la configuración del servidor.
    """

    @http.route("/ong/ver_como", type="jsonrpc", auth="user")
    def ver_como(self, usuario_id):
        Tablero = request.env["ong.tablero"]
        if not Tablero._ver_como_permitido():
            raise AccessDenied()
        destino = Tablero.sudo()._ver_como_usuarios().filtered(lambda u: u.id == usuario_id)
        if not destino:
            raise AccessDenied()
        request.session["pre_login"] = destino.login
        request.session["pre_uid"] = destino.id
        request.session.finalize(request.env)
        return True
