from markupsafe import Markup, escape

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import format_date

# Días que tiene el núcleo para justificar un pago. Pregunta abierta para el cliente:
# ¿es fijo, depende del financiador o del tipo de gasto?
PLAZO_JUSTIFICACION_DIAS = 30
# Días que tiene el núcleo para corregir una justificación observada.
PLAZO_CORRECCION_DIAS = 7

# Estados que cuentan como dinero ya entregado al núcleo, y los que aún esperan su justificación.
ESTADOS_REALIZADOS = ("pagado", "enviado", "observado", "justificado")
ESTADOS_POR_JUSTIFICAR = ("pagado", "enviado", "observado")
# Con el plazo vencido solo cuentan los que siguen en manos del núcleo (no los enviados a revisión).
ESTADOS_EN_LA_CELULA = ("pagado", "observado")


class OngPago(models.Model):
    _name = "ong.pago"
    _description = "Pago a núcleo"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "fecha_programada, id"

    asignacion_id = fields.Many2one(
        "ong.asignacion", string="Asignación", required=True, index=True, ondelete="restrict"
    )
    # store=True en los relacionados: permite agrupar y filtrar por núcleo o proyecto.
    proyecto_id = fields.Many2one(related="asignacion_id.proyecto_id", string="Núcleo", store=True)
    fondo_id = fields.Many2one(related="asignacion_id.fondo_id", string="Proyecto", store=True)
    currency_id = fields.Many2one(related="asignacion_id.currency_id", string="Moneda")
    monto = fields.Monetary(currency_field="currency_id", required=True, tracking=True)
    fecha_programada = fields.Date(required=True, tracking=True)
    fecha_pago = fields.Date(readonly=True, copy=False, tracking=True)
    fecha_limite_justificacion = fields.Date(
        string="Justificar hasta", compute="_compute_fecha_limite_justificacion", store=True
    )
    estado = fields.Selection(
        [
            ("programado", "Programado"),
            ("aprobado", "Aprobado"),
            ("pagado", "Pagado"),
            ("enviado", "Justificación enviada"),
            ("observado", "Observado"),
            ("justificado", "Justificado"),
        ],
        default="programado",
        required=True,
        copy=False,
        tracking=True,
        # En el kanban de seguimiento: todas las etapas, en el orden del flujo (no alfabético).
        group_expand=True,
    )
    justificacion = fields.Text(
        string="Justificación",
        help="En qué se usó el pago. Las evidencias (boletas, fotos de entrega) se adjuntan en el chatter.",
    )
    observacion = fields.Text(
        string="Observación",
        tracking=True,
        help="Qué debe corregir el núcleo. Lo escribe dirección antes de observar la justificación.",
    )
    # Fechas de cada paso: arman la línea de tiempo del pago.
    fecha_aprobacion = fields.Date(string="Aprobado el", readonly=True, copy=False)
    aprobado_por_id = fields.Many2one("res.users", string="Aprobado por", readonly=True, copy=False)
    fecha_envio = fields.Date(string="Justificación enviada el", readonly=True, copy=False)
    fecha_justificacion = fields.Date(string="Justificación aprobada el", readonly=True, copy=False)
    plazo_vencido = fields.Boolean(compute="_compute_plazo", search="_search_plazo_vencido")
    dias_plazo = fields.Integer(
        string="Días para justificar",
        compute="_compute_plazo",
        help="Positivo: días que quedan. Negativo: días de atraso.",
    )
    linea_tiempo = fields.Html(string="Línea de tiempo", compute="_compute_linea_tiempo", sanitize=False)
    # Monitoreo y rendición lee todos los pagos pero no escribe: la vista usa este campo para no
    # mostrarle botones ni campos que terminarían en un error de acceso.
    puede_editar = fields.Boolean(compute="_compute_puede_editar")

    @api.depends_context("uid")
    def _compute_puede_editar(self):
        for pago in self:
            # Un registro nuevo aún no existe en la base: lo crea quien tiene permiso de crear.
            pago.puede_editar = not pago.id or pago.has_access("write")

    @api.depends("proyecto_id.name", "fecha_programada")
    def _compute_display_name(self):
        for pago in self:
            partes = [pago.proyecto_id.name, pago.fecha_programada and str(pago.fecha_programada)]
            pago.display_name = " · ".join(parte for parte in partes if parte)

    @api.depends("fecha_pago")
    def _compute_fecha_limite_justificacion(self):
        for pago in self:
            pago.fecha_limite_justificacion = pago.fecha_pago and fields.Date.add(
                pago.fecha_pago, days=PLAZO_JUSTIFICACION_DIAS
            )

    @api.depends("estado", "fecha_limite_justificacion")
    @api.depends_context("tz")
    def _compute_plazo(self):
        hoy = fields.Date.context_today(self)
        for pago in self:
            limite = pago.fecha_limite_justificacion
            pendiente = pago.estado in ESTADOS_EN_LA_CELULA and limite
            pago.dias_plazo = (limite - hoy).days if pendiente else 0
            pago.plazo_vencido = bool(pendiente and limite < hoy)

    def _search_plazo_vencido(self, operator, value):
        if operator not in ("=", "!=") or not isinstance(value, bool):
            return NotImplemented
        dominio = [
            ("estado", "in", ESTADOS_EN_LA_CELULA),
            ("fecha_limite_justificacion", "<", fields.Date.context_today(self)),
        ]
        return dominio if (operator == "=") == value else ["!", "&", *dominio]

    @api.depends(
        "estado", "fecha_programada", "fecha_aprobacion", "fecha_pago", "fecha_envio",
        "fecha_justificacion", "fecha_limite_justificacion", "observacion",
    )
    @api.depends_context("tz", "lang")
    def _compute_linea_tiempo(self):
        """Seguimiento del pago, paso a paso. Solo fechas y textos fijos; la observación se escapa."""
        orden = ["programado", "aprobado", "pagado", "enviado", "justificado"]
        for pago in self:
            actual = "enviado" if pago.estado == "observado" else pago.estado
            pasos = [
                ("programado", self.env._("Programado para"), pago.fecha_programada),
                ("aprobado", self.env._("Aprobado"), pago.fecha_aprobacion),
                ("pagado", self.env._("Pagado al núcleo"), pago.fecha_pago),
                ("enviado", self.env._("Justificación enviada"), pago.fecha_envio),
                ("justificado", self.env._("Justificación aprobada"), pago.fecha_justificacion),
            ]
            items = []
            for clave, texto, fecha in pasos:
                if orden.index(clave) < orden.index(actual) or (clave == actual and clave != "enviado"):
                    clase = "hecho"
                elif clave == actual:
                    clase = "observado" if pago.estado == "observado" else "actual"
                else:
                    clase = "pendiente"
                detalle = format_date(self.env, fecha) if fecha else ""
                if clave == "pagado" and pago.fecha_limite_justificacion and pago.estado != "justificado":
                    if pago.plazo_vencido:
                        detalle += " · " + self.env._("plazo vencido hace %s días", -pago.dias_plazo)
                        clase = "vencido"
                    elif pago.estado in ESTADOS_EN_LA_CELULA:
                        detalle += " · " + self.env._("quedan %s días para justificar", pago.dias_plazo)
                items.append(
                    Markup('<li class="o_ong_paso o_ong_paso_%s"><span class="o_ong_paso_punto"></span>'
                           '<strong>%s</strong><small>%s</small></li>') % (clase, texto, detalle)
                )
            nota = ""
            if pago.estado == "observado" and pago.observacion:
                nota = Markup('<p class="o_ong_paso_nota"><strong>%s</strong> %s</p>') % (
                    self.env._("Observación:"), pago.observacion,
                )
            pago.linea_tiempo = Markup('<ol class="o_ong_linea_tiempo">%s</ol>%s') % (Markup("").join(items), nota)

    # --- Reglas sobre los datos ---

    @api.constrains("monto")
    def _check_monto(self):
        for pago in self:
            if pago.monto <= 0:
                raise ValidationError(self.env._("El monto del pago debe ser mayor que cero."))

    @api.constrains("monto", "asignacion_id")
    def _check_no_supera_asignacion(self):
        self.asignacion_id._check_pagos_no_superan()

    @api.ondelete(at_uninstall=False)
    def _unlink_solo_programados(self):
        # Un pago aprobado o hecho es parte de la rendición de cuentas: no se borra, queda la traza.
        if any(pago.estado != "programado" for pago in self):
            raise UserError(self.env._("Solo se puede eliminar un pago programado."))

    # Lo único que la coordinación de un núcleo escribe en un pago es su justificación (y el estado
    # "enviado", con el botón "Enviar justificación"). Montos, fechas y aprobaciones son de dirección.
    # message_main_attachment_id: el chatter lo escribe al adjuntar la primera evidencia.
    CAMPOS_COORDINACION = {"justificacion", "estado", "fecha_envio", "message_main_attachment_id"}

    def write(self, vals):
        if not self.env.su and not self.env.user.has_group("ong_fondos.group_ong_gestion_central"):
            if vals.keys() - self.CAMPOS_COORDINACION or vals.get("estado", "enviado") != "enviado":
                raise AccessError(self.env._("Solo dirección modifica montos, fechas y asignaciones de un pago."))
        # Un pago aprobado ya no cambia de monto ni de asignación: se aprobó eso, no otra cosa.
        if {"monto", "asignacion_id"} & vals.keys() and any(p.estado != "programado" for p in self):
            raise UserError(self.env._("Solo un pago programado puede cambiar de monto o de asignación."))
        return super().write(vals)

    # --- Transiciones de estado (botones del encabezado) ---

    def _check_estado(self, estado_origen, mensaje):
        if any(pago.estado != estado_origen for pago in self):
            raise UserError(mensaje)

    def _check_gestion_central(self):
        # El botón se oculta en la vista con groups=, pero la regla real está aquí, en el servidor.
        if not self.env.user.has_group("ong_fondos.group_ong_gestion_central"):
            raise AccessError(self.env._("Solo dirección aprueba y registra pagos."))

    def _check_fondo_vigente(self):
        if any(pago.fondo_id.estado != "vigente" for pago in self):
            raise UserError(self.env._("Solo se aprueba o se paga con cargo a un proyecto vigente."))

    def action_aprobar(self):
        self._check_gestion_central()
        self._check_estado("programado", self.env._("Solo un pago programado puede aprobarse."))
        self._check_fondo_vigente()
        self.write({
            "estado": "aprobado",
            "fecha_aprobacion": fields.Date.context_today(self),
            "aprobado_por_id": self.env.user.id,
        })

    def action_pagar(self):
        self._check_gestion_central()
        self._check_estado("aprobado", self.env._("Solo un pago aprobado puede pagarse."))
        self._check_fondo_vigente()
        self.write({"estado": "pagado", "fecha_pago": fields.Date.context_today(self)})
        # La alerta: una actividad para el responsable del núcleo, con vencimiento en la fecha límite.
        for pago in self:
            pago.activity_schedule(
                "mail.mail_activity_data_todo",
                date_deadline=pago.fecha_limite_justificacion,
                summary=self.env._("Justificar pago"),
                user_id=(pago.proyecto_id.user_id or self.env.user).id,
            )

    def _evidencias(self):
        return self.env["ir.attachment"].search_count([("res_model", "=", self._name), ("res_id", "=", self.id)])

    def action_enviar_justificacion(self):
        """El núcleo envía su justificación a dirección. Exige texto y al menos una evidencia."""
        if any(pago.estado not in ("pagado", "observado") for pago in self):
            raise UserError(self.env._("Solo se envía la justificación de un pago realizado u observado."))
        for pago in self:
            if not (pago.justificacion or "").strip():
                raise UserError(self.env._("Escribe en qué se usó el pago antes de enviar la justificación."))
            if not pago._evidencias():
                raise UserError(self.env._("Adjunta al menos una evidencia (boleta, factura o foto) con el clip del chatter."))
        self.write({"estado": "enviado", "fecha_envio": fields.Date.context_today(self)})
        self.activity_feedback(["mail.mail_activity_data_todo"])
        for pago in self:
            pago.activity_schedule(
                "mail.mail_activity_data_todo",
                date_deadline=fields.Date.context_today(self),
                summary=self.env._("Revisar justificación"),
                user_id=(pago.aprobado_por_id or pago.create_uid).id,
            )

    def action_aprobar_justificacion(self):
        self._check_gestion_central()
        self._check_estado("enviado", self.env._("Solo se aprueba una justificación enviada."))
        self.write({"estado": "justificado", "fecha_justificacion": fields.Date.context_today(self)})
        self.activity_feedback(["mail.mail_activity_data_todo"])

    def action_observar_justificacion(self):
        """Dirección devuelve la justificación con lo que falta: vuelve al núcleo."""
        self._check_gestion_central()
        self._check_estado("enviado", self.env._("Solo se observa una justificación enviada."))
        if any(not (pago.observacion or "").strip() for pago in self):
            raise UserError(self.env._("Escribe en «Observación» qué debe corregir el núcleo."))
        self.write({"estado": "observado"})
        self.activity_feedback(["mail.mail_activity_data_todo"])
        for pago in self:
            pago.activity_schedule(
                "mail.mail_activity_data_todo",
                date_deadline=fields.Date.add(fields.Date.context_today(self), days=PLAZO_CORRECCION_DIAS),
                summary=self.env._("Corregir justificación"),
                note=pago.observacion,
                user_id=(pago.proyecto_id.user_id or self.env.user).id,
            )
