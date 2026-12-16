from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

# Días que tiene la célula para justificar un pago. Pregunta abierta para el cliente:
# ¿es fijo, depende del donante o del tipo de gasto?
PLAZO_JUSTIFICACION_DIAS = 30


class OngPago(models.Model):
    _name = "ong.pago"
    _description = "Pago a célula (cuota del cronograma)"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "fecha_programada, id"

    asignacion_id = fields.Many2one(
        "ong.asignacion", string="Asignación", required=True, index=True, ondelete="restrict"
    )
    # store=True en los relacionados: permite agrupar y filtrar por célula o fondo.
    proyecto_id = fields.Many2one(related="asignacion_id.proyecto_id", string="Célula", store=True)
    fondo_id = fields.Many2one(related="asignacion_id.fondo_id", string="Fondo", store=True)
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
            ("justificado", "Justificado"),
        ],
        default="programado",
        required=True,
        copy=False,
        tracking=True,
    )
    justificacion = fields.Text(
        string="Justificación",
        help="En qué se usó el pago. Las evidencias (boletas, fotos de entrega) se adjuntan en el chatter.",
    )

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

    def write(self, vals):
        # Un pago aprobado ya no cambia de monto ni de asignación: se aprobó eso, no otra cosa.
        if {"monto", "asignacion_id"} & vals.keys() and any(p.estado != "programado" for p in self):
            raise UserError(self.env._("Solo un pago programado puede cambiar de monto o de asignación."))
        return super().write(vals)

    # --- Transiciones de estado (botones del encabezado) ---

    def _check_estado(self, estado_origen, mensaje):
        if any(pago.estado != estado_origen for pago in self):
            raise UserError(mensaje)

    def _check_fondo_vigente(self):
        if any(pago.fondo_id.estado != "vigente" for pago in self):
            raise UserError(self.env._("Solo se aprueba o se paga con cargo a un fondo vigente."))

    def action_aprobar(self):
        self._check_estado("programado", self.env._("Solo un pago programado puede aprobarse."))
        self._check_fondo_vigente()
        self.write({"estado": "aprobado"})

    def action_pagar(self):
        self._check_estado("aprobado", self.env._("Solo un pago aprobado puede pagarse."))
        self._check_fondo_vigente()
        self.write({"estado": "pagado", "fecha_pago": fields.Date.context_today(self)})
        # La alerta: una actividad para el responsable de la célula, con vencimiento en la fecha límite.
        for pago in self:
            pago.activity_schedule(
                "mail.mail_activity_data_todo",
                date_deadline=pago.fecha_limite_justificacion,
                summary=self.env._("Justificar pago"),
                user_id=(pago.proyecto_id.user_id or self.env.user).id,
            )

    def action_justificar(self):
        self._check_estado("pagado", self.env._("Solo un pago realizado puede justificarse."))
        if any(not (pago.justificacion or "").strip() for pago in self):
            raise UserError(self.env._("Escribe la justificación antes de marcar el pago como justificado."))
        self.write({"estado": "justificado"})
        # Cierra la alerta: la actividad queda como hecha en el historial.
        self.activity_feedback(["mail.mail_activity_data_todo"])
