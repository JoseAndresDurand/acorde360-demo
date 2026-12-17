from collections import defaultdict

from odoo import api, fields, models
from odoo.tools import format_amount, format_date

def plural(cantidad, singular, varios):
    return f"{cantidad} {singular if cantidad == 1 else varios}"


MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"]


class OngTablero(models.AbstractModel):
    """Datos del tablero de inicio.

    Modelo abstracto: no crea tabla, solo agrupa la lógica. Todo se lee con los permisos
    del usuario (sin sudo): una coordinadora ve solo lo que sus reglas le permiten.
    El tablero (JavaScript) solo presenta lo que este método devuelve.
    """

    _name = "ong.tablero"
    _description = "Tablero de la ONG"

    @api.model
    def obtener_datos(self):
        hoy = fields.Date.context_today(self, fields.Datetime.now())
        fondos = self.env["ong.fondo"].search([("estado", "=", "vigente")], order="monto desc")
        principal = fondos[:1]
        # Las cifras se suman en la moneda del fondo principal: no se mezclan monedas.
        moneda = principal.currency_id or self.env.company.currency_id
        fondos_moneda = fondos.filtered(lambda f: f.currency_id == moneda)
        pagos = self.env["ong.pago"].search([("fondo_id", "in", fondos_moneda.ids)])
        realizados = pagos.filtered(lambda p: p.estado in ("pagado", "justificado"))
        por_justificar = pagos.filtered(lambda p: p.estado == "pagado")
        vencidos = por_justificar.filtered(lambda p: p.fecha_limite_justificacion and p.fecha_limite_justificacion < hoy)
        celulas = fondos_moneda.asignacion_ids.proyecto_id

        def dinero(monto):
            return format_amount(self.env, monto, moneda)

        estados = dict(self.env["ong.pago"]._fields["estado"].selection)
        monto_total = sum(fondos_moneda.mapped("monto"))
        pagado = sum(realizados.mapped("monto"))
        return {
            "hoy": format_date(self.env, hoy, date_format="EEEE d 'de' MMMM"),
            "usuario": self._usuario(),
            "moneda": moneda.name,
            "principal": {"id": principal.id, "nombre": principal.name} if principal else False,
            "cifras": [
                {
                    "clave": "fondos",
                    "titulo": "Fondos vigentes",
                    "valor": dinero(monto_total),
                    "detalle": f"{plural(len(fondos_moneda), 'fondo', 'fondos')} · {dinero(sum(fondos_moneda.mapped('saldo')))} por asignar",
                    "color": "azul",
                    "icono": "fa-university",
                },
                {
                    "clave": "pagado",
                    "titulo": "Pagado a células",
                    "valor": dinero(pagado),
                    "detalle": f"{round(100 * pagado / monto_total) if monto_total else 0} % del total de los fondos",
                    "color": "verde",
                    "icono": "fa-money",
                },
                {
                    "clave": "por_justificar",
                    "titulo": "Por justificar",
                    "valor": dinero(sum(por_justificar.mapped("monto"))),
                    "detalle": f"{plural(len(vencidos), 'pago', 'pagos')} con el plazo vencido" if vencidos else "Ningún plazo vencido",
                    "color": "naranja",
                    "alerta": bool(vencidos),
                    "icono": "fa-hourglass-half",
                },
                {
                    "clave": "beneficiarios",
                    "titulo": "Niñas y niños atendidos",
                    "valor": str(sum(celulas.mapped("ong_beneficiario_count"))),
                    "detalle": f"en {plural(len(celulas), 'célula', 'células')}",
                    "color": "lila",
                    "icono": "fa-child",
                },
            ],
            "pagos_por_mes": self._pagos_por_mes(pagos, hoy),
            "distribucion": self._distribucion(principal),
            "por_celula": self._por_celula(fondos_moneda, dinero),
            "proximos_pagos": [
                {
                    "id": pago.id,
                    "celula": pago.proyecto_id.name,
                    "fecha": format_date(self.env, pago.fecha_programada),
                    "monto": dinero(pago.monto),
                    "estado": pago.estado,
                    "estado_texto": estados[pago.estado],
                }
                for pago in pagos.filtered(lambda p: p.estado in ("programado", "aprobado")).sorted("fecha_programada")[:5]
            ],
            "pendientes": [
                {
                    "id": pago.id,
                    "celula": pago.proyecto_id.name,
                    "monto": dinero(pago.monto),
                    "limite": format_date(self.env, pago.fecha_limite_justificacion),
                    "dias": (pago.fecha_limite_justificacion - hoy).days,
                }
                for pago in por_justificar.sorted("fecha_limite_justificacion")
            ],
        }

    # --- Barra lateral y buscador (en todas las pantallas) ---------------------------

    # (texto, ícono, color, acción, grupo requerido)
    NAVEGACION = [
        ("Tablero", "fa-th-large", "azul", "ong_tablero.ong_tablero_action", None),
        ("Fondos", "fa-university", "azul", "ong_fondos.ong_fondo_action", None),
        ("Asignaciones", "fa-random", "verde", "ong_asignaciones.ong_asignacion_action", None),
        ("Pagos", "fa-calendar-check-o", "naranja", "ong_pagos.ong_pago_action", None),
        (
            "Beneficiarios",
            "fa-child",
            "amarillo",
            "ong_beneficiarios.ong_beneficiario_action",
            "ong_beneficiarios.group_ong_coordinador_celula",
        ),
        ("Células", "fa-users", "lila", "project.open_view_project_all", "project.group_project_user"),
    ]
    HERRAMIENTAS = [
        ("Conversaciones", "fa-comments-o", "verde", "mail.action_discuss", None),
        ("Ajustes", "fa-cog", "gris", "base_setup.action_general_configuration", "base.group_system"),
    ]

    @api.model
    def obtener_navegacion(self):
        """Usuario y accesos de la barra lateral: solo lo que su rol le permite abrir."""

        def items(lista):
            resultado = []
            for texto, icono, color, xmlid, grupo in lista:
                accion = self.env.ref(xmlid, raise_if_not_found=False)
                if accion and (not grupo or self.env.user.has_group(grupo)):
                    resultado.append({"texto": texto, "icono": icono, "color": color, "accion": xmlid, "accion_id": accion.id})
            return resultado

        return {"usuario": self._usuario(), "gestion": items(self.NAVEGACION), "herramientas": items(self.HERRAMIENTAS)}

    @api.model
    def buscar(self, texto):
        """Buscador de la barra superior: fondos (por nombre o donante), células y beneficiarios.

        Cada búsqueda respeta los permisos: si el usuario no puede leer un modelo, ese
        grupo de resultados simplemente no aparece.
        """
        texto = (texto or "").strip()
        if len(texto) < 2:
            return []
        consultas = [
            ("ong.fondo", ["|", ("name", "ilike", texto), ("donante_id.name", "ilike", texto)], "Fondo", "fa-university"),
            ("project.project", [("name", "ilike", texto)], "Célula", "fa-users"),
            ("ong.beneficiario", [("codigo", "ilike", texto)], "Beneficiario", "fa-child"),
        ]
        resultados = []
        for modelo, dominio, tipo, icono in consultas:
            Modelo = self.env[modelo]
            if not Modelo.has_access("read"):
                continue
            for registro in Modelo.search(dominio, limit=5):
                resultados.append(
                    {"modelo": modelo, "id": registro.id, "nombre": registro.display_name, "tipo": tipo, "icono": icono}
                )
        return resultados

    def _usuario(self):
        user = self.env.user
        if user.has_group("ong_beneficiarios.group_ong_gestion_central"):
            rol = "Gestión central"
        elif user.has_group("ong_beneficiarios.group_ong_coordinador_celula"):
            rol = "Coordinación de célula"
        else:
            rol = "Equipo de la ONG"
        return {"id": user.id, "nombre": user.name, "rol": rol, "empresa": self.env.company.name}

    def _pagos_por_mes(self, pagos, hoy):
        """Ventana de 12 meses: los 5 anteriores, el actual y los 6 siguientes.

        Pagado se ubica por la fecha de pago; lo pendiente (programado o aprobado), por la
        fecha prevista. Así el gráfico muestra lo hecho y lo que viene.
        """
        inicio = fields.Date.start_of(fields.Date.subtract(hoy, months=5), "month")
        meses = [fields.Date.add(inicio, months=i) for i in range(12)]
        indice = {(m.year, m.month): i for i, m in enumerate(meses)}
        pagado, programado = [0.0] * 12, [0.0] * 12
        for pago in pagos:
            if pago.estado in ("pagado", "justificado") and pago.fecha_pago:
                i = indice.get((pago.fecha_pago.year, pago.fecha_pago.month))
                if i is not None:
                    pagado[i] += pago.monto
            elif pago.estado in ("programado", "aprobado"):
                i = indice.get((pago.fecha_programada.year, pago.fecha_programada.month))
                if i is not None:
                    programado[i] += pago.monto
        return {
            "meses": [f"{MESES[m.month - 1]} {str(m.year)[2:]}" for m in meses],
            "pagado": pagado,
            "programado": programado,
            "actual": 5,
        }

    def _distribucion(self, fondo):
        if not fondo:
            return {"etiquetas": [], "valores": [], "total": ""}
        montos = defaultdict(float)
        for asignacion in fondo.asignacion_ids:
            montos[asignacion.proyecto_id.name] += asignacion.monto
        etiquetas = list(montos) + ["Por asignar"]
        valores = list(montos.values()) + [fondo.saldo]
        return {
            "etiquetas": etiquetas,
            "valores": valores,
            "total": format_amount(self.env, fondo.monto, fondo.currency_id),
        }

    def _por_celula(self, fondos, dinero):
        filas = defaultdict(lambda: {"asignado": 0.0, "pagado": 0.0, "justificado": 0.0, "beneficiarios": 0})
        for asignacion in fondos.asignacion_ids:
            fila = filas[asignacion.proyecto_id]
            fila["asignado"] += asignacion.monto
            for pago in asignacion.pago_ids:
                if pago.estado in ("pagado", "justificado"):
                    fila["pagado"] += pago.monto
                if pago.estado == "justificado":
                    fila["justificado"] += pago.monto
        resultado = []
        for celula, fila in sorted(filas.items(), key=lambda item: item[0].name):
            resultado.append(
                dict(
                    fila,
                    id=celula.id,
                    celula=celula.name,
                    beneficiarios=celula.ong_beneficiario_count,
                    asignado_texto=dinero(fila["asignado"]),
                )
            )
        return resultado
