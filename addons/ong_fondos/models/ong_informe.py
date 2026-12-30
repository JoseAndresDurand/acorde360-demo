from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import format_date

# Días que da el financiador para entregar el informe después de cerrar el periodo.
# Pregunta abierta para el cliente: ¿cambia según el convenio?
PLAZO_INFORME_DIAS = 15
MESES_POR_FRECUENCIA = {"mensual": 1, "trimestral": 3, "semestral": 6, "anual": 12}


class OngInforme(models.Model):
    """Informe comprometido con el financiador: qué periodo cubre, cuándo vence y cuándo se envió.

    La decisión que habilita: qué informe toca preparar ahora y cuál está atrasado, sin depender de
    la memoria de nadie. Un financiador que recibe tarde puede retener el siguiente desembolso.
    """

    _name = "ong.informe"
    _description = "Informe al financiador"
    _order = "fecha_limite, id"

    name = fields.Char(string="Informe", required=True)
    fondo_id = fields.Many2one("ong.fondo", string="Proyecto", required=True, index=True, ondelete="cascade")
    donante_id = fields.Many2one(related="fondo_id.donante_id", string="Financiador", store=True)
    responsable_id = fields.Many2one(related="fondo_id.responsable_id", string="Responsable")
    fecha_desde = fields.Date(string="Desde")
    fecha_hasta = fields.Date(string="Hasta")
    fecha_limite = fields.Date(string="Fecha límite", required=True)
    fecha_envio = fields.Date(string="Enviado el", copy=False)
    situacion = fields.Selection(
        [("enviado", "Enviado"), ("vencido", "Vencido"), ("proximo", "Por vencer"), ("pendiente", "Pendiente")],
        string="Situación",
        compute="_compute_situacion",
    )

    @api.depends("fecha_limite", "fecha_envio")
    @api.depends_context("tz")
    def _compute_situacion(self):
        hoy = fields.Date.context_today(self)
        for informe in self:
            dias = (informe.fecha_limite - hoy).days if informe.fecha_limite else 0
            if informe.fecha_envio:
                informe.situacion = "enviado"
            elif dias < 0:
                informe.situacion = "vencido"
            else:
                informe.situacion = "proximo" if dias <= PLAZO_INFORME_DIAS else "pendiente"

    @api.depends("name", "fondo_id.codigo", "fondo_id.name")
    def _compute_display_name(self):
        for informe in self:
            proyecto = informe.fondo_id.codigo or informe.fondo_id.name
            informe.display_name = " · ".join(parte for parte in (proyecto, informe.name) if parte)

    @api.constrains("fecha_desde", "fecha_hasta")
    def _check_periodo(self):
        for informe in self:
            if informe.fecha_desde and informe.fecha_hasta and informe.fecha_hasta < informe.fecha_desde:
                raise ValidationError(self.env._("El periodo del informe termina antes de empezar."))

    def action_marcar_enviado(self):
        """Registra el envío: el «Próximo informe» del proyecto pasa solo al siguiente pendiente."""
        for informe in self:
            if informe.fecha_envio:
                raise UserError(self.env._("Este informe ya se marcó como enviado."))
            informe.fecha_envio = fields.Date.context_today(self)
            # sudo(): Monitoreo envía los informes, pero no puede editar el proyecto. Aquí solo se deja
            # constancia en el historial, a nombre de quien lo envió. El permiso de escribir el
            # informe ya se comprobó en la línea anterior.
            informe.fondo_id.sudo().message_post(
                body=self.env._(
                    "%(informe)s: enviado al financiador el %(fecha)s.",
                    informe=informe.name,
                    fecha=format_date(self.env, informe.fecha_envio),
                ),
                author_id=self.env.user.partner_id.id,
                subtype_xmlid="mail.mt_note",
            )
