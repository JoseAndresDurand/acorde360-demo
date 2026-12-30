from collections import defaultdict

from odoo import api, fields, models
from odoo.tools import format_amount, format_date

from odoo.addons.ong_pagos.models.ong_pago import ESTADOS_POR_JUSTIFICAR, ESTADOS_REALIZADOS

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

    # --- Moneda de consolidación -----------------------------------------------------

    def _usd(self):
        return self.env.ref("base.USD")

    def _a_usd(self, monto, moneda, fecha=None):
        """Convierte a USD con el tipo de cambio de Odoo: los proyectos llegan en USD, EUR y soles,
        y el financiador compara en dólares. Cada registro guarda su moneda original."""
        usd = self._usd()
        if not monto or not moneda or moneda == usd:
            return monto or 0.0
        return moneda._convert(monto, usd, self.env.company, fecha or fields.Date.context_today(self))

    @api.model
    def obtener_datos(self):
        hoy = fields.Date.context_today(self, fields.Datetime.now())
        usd = self._usd()
        fondos = self.env["ong.fondo"].search([("estado", "=", "vigente")], order="monto desc")
        principal = max(fondos, key=lambda f: self._a_usd(f.monto, f.currency_id), default=fondos.browse())
        pagos = self.env["ong.pago"].search([("fondo_id", "in", fondos.ids)])
        realizados = pagos.filtered(lambda p: p.estado in ESTADOS_REALIZADOS)
        por_justificar = pagos.filtered(lambda p: p.estado in ESTADOS_POR_JUSTIFICAR)
        vencidos = por_justificar.filtered("plazo_vencido")
        celulas = self._asignaciones(fondos).proyecto_id

        def dinero(monto):
            return format_amount(self.env, monto, usd)

        def en_usd(registros):
            return sum(self._a_usd(r.monto, r.currency_id) for r in registros)

        estados = dict(self.env["ong.pago"]._fields["estado"].selection)
        monto_total = en_usd(fondos)
        pagado = en_usd(realizados)
        monedas = sorted(set(fondos.currency_id.mapped("name")))
        saldo = sum(self._a_usd(f.saldo, f.currency_id) for f in fondos)
        # La coordinación de un núcleo no decide la distribución: en vez del total de los fondos
        # y lo que falta asignar, ve lo que se asignó a su núcleo.
        vista_celula = not self.env.user.has_group("ong_fondos.group_ong_cooperacion")
        if vista_celula:
            monto_total = en_usd(self._asignaciones(fondos))
            primera = {
                "titulo": "Asignado a tu núcleo",
                "detalle": f"de {plural(len(fondos), 'proyecto vigente', 'proyectos vigentes')} en {', '.join(monedas)}",
            }
        else:
            primera = {
                "titulo": "Proyectos vigentes",
                "detalle": f"{plural(len(fondos), 'proyecto', 'proyectos')} en {', '.join(monedas)} · {dinero(saldo)} por asignar",
            }
        return {
            "hoy": format_date(self.env, hoy, date_format="EEEE d 'de' MMMM"),
            "usuario": self._usuario(),
            "puede_rendir": self.env.user.has_group("ong_fondos.group_ong_cooperacion"),
            "moneda": "USD",
            "principal": {"id": principal.id, "nombre": principal.name} if principal else False,
            "cifras": [
                {
                    "clave": "fondos",
                    "titulo": primera["titulo"],
                    "valor": dinero(monto_total),
                    "detalle": primera["detalle"],
                    "color": "azul",
                    "icono": "fa-university",
                },
                {
                    "clave": "pagado",
                    "titulo": "Pagado a tu núcleo" if vista_celula else "Pagado a núcleos",
                    "valor": dinero(pagado),
                    "detalle": f"{round(100 * pagado / monto_total) if monto_total else 0} % de lo "
                    + ("asignado" if vista_celula else "recibido de los financiadores"),
                    "color": "verde",
                    "icono": "fa-money",
                },
                {
                    "clave": "por_justificar",
                    "titulo": "Por justificar",
                    "valor": dinero(en_usd(por_justificar)),
                    "detalle": f"{plural(len(vencidos), 'pago', 'pagos')} con el plazo vencido" if vencidos else "Ningún plazo vencido",
                    "color": "naranja",
                    "alerta": bool(vencidos),
                    "icono": "fa-hourglass-half",
                },
                {
                    "clave": "beneficiarios",
                    "titulo": "Niñas y niños atendidos",
                    "valor": str(sum(celulas.mapped("ong_beneficiario_count"))),
                    "detalle": f"en {plural(len(celulas), 'núcleo', 'núcleos')}",
                    "color": "lila",
                    "icono": "fa-child",
                },
            ]
            + self._cifra_informes(fondos),
            "pagos_por_mes": self._pagos_por_mes(pagos, hoy),
            "distribucion": self._distribucion(principal),
            "por_celula": self._por_celula(fondos, dinero),
            "proximos_pagos": [
                {
                    "id": pago.id,
                    "celula": pago.proyecto_id.name,
                    "fecha": format_date(self.env, pago.fecha_programada),
                    "monto": format_amount(self.env, pago.monto, pago.currency_id),
                    "estado": pago.estado,
                    "estado_texto": estados[pago.estado],
                }
                for pago in pagos.filtered(lambda p: p.estado in ("programado", "aprobado")).sorted("fecha_programada")[:5]
            ],
            # Primero lo vencido, luego lo que espera revisión, luego el resto por fecha límite.
            "pendientes": [
                {
                    "id": pago.id,
                    "celula": pago.proyecto_id.name,
                    "monto": format_amount(self.env, pago.monto, pago.currency_id),
                    "limite": format_date(self.env, pago.fecha_limite_justificacion),
                    "dias": pago.dias_plazo,
                    "estado": pago.estado,
                }
                for pago in por_justificar.sorted(
                    lambda p: (not p.plazo_vencido, p.estado != "enviado", p.fecha_limite_justificacion or hoy)
                )[:6]
            ],
        }

    def _cifra_informes(self, fondos):
        """Informes al financiador que vencen en 15 días o menos (o ya vencieron).

        Solo para quien rinde: la coordinación de un núcleo no emite informes a financiadores.
        """
        if not self.env.user.has_group("ong_fondos.group_ong_cooperacion"):
            return []
        proximos = fondos.filtered(
            lambda f: f.fecha_proximo_informe and f.dias_proximo_informe <= 15
        ).sorted("fecha_proximo_informe")
        if proximos:
            primero = proximos[0]
            dias = primero.dias_proximo_informe
            cuando = f"venció hace {-dias} días" if dias < 0 else ("vence hoy" if dias == 0 else f"vence en {plural(dias, 'día', 'días')}")
            detalle = f"{primero.codigo or primero.name} · {cuando}"
        else:
            detalle = "Ninguno en los próximos 15 días"
        return [{
            "clave": "informes",
            "titulo": "Informes por vencer",
            "valor": str(len(proximos)),
            "detalle": detalle,
            "color": "amarillo",
            "alerta": bool(proximos),
            "icono": "fa-calendar",
        }]

    # --- Barra lateral y buscador (en todas las pantallas) ---------------------------

    # La barra lateral sigue el recorrido del dinero: cada paso es un "compás" numerado.
    # (paso, número, ícono, color, [(pantalla, acción, grupo requerido)])
    PASOS = [
        ("Inicio", "", "fa-th-large", "azul", [("Tablero", "ong_tablero.ong_tablero_action", None)]),
        ("Proyectos", "1", "fa-university", "azul", [
            ("Proyectos", "ong_fondos.ong_fondo_action", None),
            ("Financiadores", "ong_fondos.ong_donante_action", None),
        ]),
        ("Distribución", "2", "fa-random", "verde", [
            ("Por núcleo", "ong_asignaciones.ong_asignacion_action", None),
            ("Núcleo × financiador", "ong_tablero.ong_matriz_action", None),
            ("Rubros", "ong_actividades.ong_partida_action", None),
        ]),
        ("Núcleos", "3", "fa-users", "lila", [
            ("Núcleos", "ong_asignaciones.ong_celula_action", "project.group_project_user"),
            ("Actividades", "ong_actividades.ong_actividad_action", "project.group_project_user"),
        ]),
        ("Pagos y justificaciones", "4", "fa-calendar-check-o", "naranja", [
            ("Cronograma", "ong_pagos.ong_pago_action", None),
            ("Por justificar", "ong_pagos.ong_pago_action_por_justificar", None),
            ("Seguimiento", "ong_pagos.ong_pago_action_seguimiento", None),
        ]),
        ("Impacto", "5", "fa-heart", "amarillo", [
            ("Indicadores", "ong_tablero.ong_impacto_action", None),
            ("Marco lógico", "ong_actividades.ong_indicador_action", None),
            ("Beneficiarios", "ong_beneficiarios.ong_beneficiario_action", "ong_fondos.group_ong_coordinador_celula"),
        ]),
        ("Rendición", "6", "fa-file-pdf-o", "azul", [
            ("Informe al financiador", "ong_rendicion.ong_rendicion_action", "ong_fondos.group_ong_cooperacion"),
            ("Calendario de informes", "ong_fondos.ong_informe_action", "ong_fondos.group_ong_cooperacion"),
        ]),
    ]
    HERRAMIENTAS = [
        ("Conversaciones", "fa-comments-o", "verde", "mail.action_discuss", None),
        ("Ajustes", "fa-cog", "gris", "base_setup.action_general_configuration", "base.group_system"),
    ]

    def _accion(self, xmlid, grupo):
        accion = self.env.ref(xmlid, raise_if_not_found=False)
        if accion and (not grupo or self.env.user.has_group(grupo)):
            return accion
        return None

    @api.model
    def obtener_navegacion(self):
        """Usuario y pasos de la barra lateral: solo las pantallas que su rol le permite abrir."""
        pasos = []
        for texto, numero, icono, color, pantallas in self.PASOS:
            items = []
            for nombre, xmlid, grupo in pantallas:
                accion = self._accion(xmlid, grupo)
                if accion:
                    items.append({"texto": nombre, "accion": xmlid, "accion_id": accion.id})
            if items:
                pasos.append({"texto": texto, "numero": numero, "icono": icono, "color": color, "items": items})
        herramientas = []
        for texto, icono, color, xmlid, grupo in self.HERRAMIENTAS:
            accion = self._accion(xmlid, grupo)
            if accion:
                herramientas.append({"texto": texto, "icono": icono, "color": color, "accion": xmlid, "accion_id": accion.id})
        return {"usuario": self._usuario(), "pasos": pasos, "herramientas": herramientas}

    @api.model
    def buscar(self, texto):
        """Buscador de la barra superior: proyectos (por nombre, código o financiador), núcleos y beneficiarios.

        Cada búsqueda respeta los permisos: si el usuario no puede leer un modelo, ese
        grupo de resultados simplemente no aparece.
        """
        texto = (texto or "").strip()
        if len(texto) < 2:
            return []
        consultas = [
            ("ong.fondo", ["|", "|", ("name", "ilike", texto), ("codigo", "ilike", texto), ("donante_id.name", "ilike", texto)],
             "Proyecto", "fa-university"),
            ("project.project", ["|", ("name", "ilike", texto), ("ong_codigo", "ilike", texto)], "Núcleo", "fa-users"),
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
        if user.has_group("ong_fondos.group_ong_gestion_central"):
            rol = "Dirección"
        elif user.has_group("ong_fondos.group_ong_cooperacion"):
            rol = "Monitoreo y rendición"
        elif user.has_group("ong_fondos.group_ong_coordinador_celula"):
            rol = "Coordinación de núcleo"
        else:
            rol = "Equipo de la ONG"
        return {"id": user.id, "nombre": user.name, "rol": rol, "empresa": self.env.company.name}

    # --- Selector «Ver como» (solo en modo demo) ---

    def _ver_como_usuarios(self):
        # Nunca un administrador técnico, aunque alguien lo marque por error.
        usuarios = self.env["res.users"].search([("ong_ver_como", "=", True)], order="id")
        return usuarios.filtered(lambda u: not u._is_system())

    def _modo_demo(self):
        return bool(self.env["ir.config_parameter"].sudo().get_param("ong_tablero.selector_roles"))

    # sudo(): la lista del selector debe ser la misma para todos; la coordinación de un núcleo no
    # necesariamente puede leer a los demás usuarios. Solo se leen nombre y rol.
    def _personas_demo(self):
        """Personas que puede elegir un visitante, con su rol. Vacío si el modo demo está apagado."""
        if not self._modo_demo():
            return []
        return [self.with_user(usuario)._usuario() for usuario in self.sudo()._ver_como_usuarios()]

    def _ver_como_permitido(self):
        user = self.env.user
        return self._modo_demo() and (user._is_system() or user in self.sudo()._ver_como_usuarios())

    @api.model
    def obtener_ver_como(self):
        """Personas del selector, con su rol. Vacío si el modo demo está apagado o el usuario no participa."""
        if not self._ver_como_permitido():
            return []
        return [dict(p, actual=p["id"] == self.env.user.id) for p in self._personas_demo()]

    def _pagos_por_mes(self, pagos, hoy):
        """Ventana de 12 meses: los 5 anteriores, el actual y los 6 siguientes.

        En USD. Pagado se ubica por la fecha de pago; lo pendiente (programado o aprobado), por la
        fecha prevista. Así el gráfico muestra lo hecho y lo que viene.
        """
        inicio = fields.Date.start_of(fields.Date.subtract(hoy, months=5), "month")
        meses = [fields.Date.add(inicio, months=i) for i in range(12)]
        indice = {(m.year, m.month): i for i, m in enumerate(meses)}
        pagado, programado = [0.0] * 12, [0.0] * 12
        for pago in pagos:
            monto = self._a_usd(pago.monto, pago.currency_id)
            if pago.estado in ESTADOS_REALIZADOS and pago.fecha_pago:
                i = indice.get((pago.fecha_pago.year, pago.fecha_pago.month))
                if i is not None:
                    pagado[i] += monto
            elif pago.estado in ("programado", "aprobado"):
                i = indice.get((pago.fecha_programada.year, pago.fecha_programada.month))
                if i is not None:
                    programado[i] += monto
        return {
            "meses": [f"{MESES[m.month - 1]} {str(m.year)[2:]}" for m in meses],
            "pagado": pagado,
            "programado": programado,
            "actual": 5,
        }

    def _asignaciones(self, fondos):
        # Con search() y no con fondos.asignacion_ids: un One2many trae TODAS las asignaciones del
        # fondo, también las de otros núcleos, y la coordinación no puede leerlas. search() aplica
        # las reglas de registro y devuelve solo las que el usuario puede ver.
        return self.env["ong.asignacion"].search([("fondo_id", "in", fondos.ids)])

    def _distribucion(self, fondo):
        if not fondo:
            return {"etiquetas": [], "valores": [], "total": ""}
        montos = defaultdict(float)
        for asignacion in self._asignaciones(fondo):
            montos[asignacion.proyecto_id.name] += asignacion.monto
        etiquetas = list(montos)
        valores = list(montos.values())
        # La coordinación solo ve sus núcleos: lo asignado a los demás va en una sola porción, para
        # que la dona sume el monto del proyecto y no exagere la parte del núcleo propio.
        otros = fondo.monto_asignado - sum(valores)
        if fondo.currency_id.compare_amounts(otros, 0) > 0:
            etiquetas.append("Otros núcleos")
            valores.append(otros)
        etiquetas.append("Por asignar")
        valores.append(fondo.saldo)
        return {
            "etiquetas": etiquetas,
            "valores": valores,
            "total": format_amount(self.env, fondo.monto, fondo.currency_id),
        }

    def _por_celula(self, fondos, dinero):
        filas = defaultdict(lambda: {"asignado": 0.0, "pagado": 0.0, "justificado": 0.0, "beneficiarios": 0})
        for asignacion in self._asignaciones(fondos):
            fila = filas[asignacion.proyecto_id]
            moneda = asignacion.currency_id
            fila["asignado"] += self._a_usd(asignacion.monto, moneda)
            for pago in asignacion.pago_ids:
                if pago.estado in ESTADOS_REALIZADOS:
                    fila["pagado"] += self._a_usd(pago.monto, moneda)
                if pago.estado == "justificado":
                    fila["justificado"] += self._a_usd(pago.monto, moneda)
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
