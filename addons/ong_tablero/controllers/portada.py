from odoo import http
from odoo.addons.web.controllers.home import Home
from odoo.addons.web.controllers.utils import ensure_db
from odoo.http import request

# Qué hace cada rol, en palabras del cliente.
DESCRIPCIONES = {
    "Dirección": "Ve toda la organización: distribuye el dinero, aprueba pagos y revisa justificaciones.",
    "Coordinación de núcleo": "Trabaja solo con su núcleo: actividades, beneficiarios y justificación de gastos.",
    "Monitoreo y rendición": "Consulta todos los proyectos, sigue el impacto y prepara los informes al financiador.",
}


class OngPortada(Home):
    """Portada de la demo: un botón por rol, sin contraseña.

    Tiene los mismos candados que «Ver como» (ver_como.py): solo con el modo demo activo y solo hacia
    las personas del selector, que nunca son administradores técnicos. El formulario normal sigue en
    /web/login?acceso=tecnico, y es lo único que se ve si el modo demo está apagado.
    """

    @http.route()
    def web_login(self, *args, **kw):
        ensure_db()
        # Con la sesión abierta también se muestra: quien vuelve a abrir el enlace elige rol otra vez, en vez
        # de ver el formulario con contraseña. Si además hay un destino (redirect), Odoo lo lleva directo.
        va_a_destino = request.session.uid and kw.get("redirect")
        es_visita = request.httprequest.method == "GET" and not va_a_destino
        if es_visita and "acceso" not in kw and "error" not in kw:
            # /web/login es auth="none": se asigna el usuario público para poder mostrar la página.
            request.env["ir.http"]._auth_method_public()
            personas = request.env["ong.tablero"].sudo()._personas_demo()
            if personas:
                for persona in personas:
                    persona["descripcion"] = DESCRIPCIONES.get(persona["rol"], "")
                respuesta = request.render("ong_tablero.portada", {"personas": personas})
                respuesta.headers["Cache-Control"] = "no-store"
                respuesta.headers["X-Frame-Options"] = "SAMEORIGIN"
                respuesta.headers["Content-Security-Policy"] = "frame-ancestors 'self'"
                respuesta.headers["X-Robots-Tag"] = "noindex, nofollow"
                return respuesta
        return super().web_login(*args, **kw)

    # POST con token CSRF (Odoo lo exige por defecto en las rutas http): otra web no puede iniciar la sesión.
    @http.route("/ong/entrar", type="http", auth="public", methods=["POST"])
    def entrar(self, usuario_id="", **kw):
        permitidos = {p["id"]: p for p in request.env["ong.tablero"].sudo()._personas_demo()}
        persona = permitidos.get(int(usuario_id)) if usuario_id.isdecimal() else None
        if not persona:
            return request.redirect("/web/login")
        usuario = request.env["res.users"].sudo().browse(persona["id"])
        request.session["pre_login"] = usuario.login
        request.session["pre_uid"] = usuario.id
        request.session.finalize(request.env)
        return request.redirect("/odoo")
