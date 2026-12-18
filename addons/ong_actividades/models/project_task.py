from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProjectTask(models.Model):
    """Una actividad de la célula es una tarea del núcleo, con su financiamiento.

    Responsable, fecha límite, etapa y estado (hecha o en curso) ya los trae Odoo. Solo se agrega
    de dónde sale el dinero (asignación y partida) y cuánto se presupuestó y ejecutó.
    """

    _inherit = "project.task"

    ong_asignacion_id = fields.Many2one(
        "ong.asignacion",
        string="Financiada con",
        domain="[('proyecto_id', '=', project_id)]",
        help="Asignación de la célula que paga esta actividad.",
    )
    ong_fondo_id = fields.Many2one(related="ong_asignacion_id.fondo_id", string="Fondo", store=True)
    ong_partida_id = fields.Many2one(
        "ong.partida",
        string="Partida",
        domain="[('fondo_id', '=', ong_fondo_id)]",
        help="Rubro del presupuesto del donante al que se carga el gasto.",
    )
    ong_currency_id = fields.Many2one(related="ong_asignacion_id.currency_id", string="Moneda")
    ong_monto_presupuestado = fields.Monetary(string="Presupuestado", currency_field="ong_currency_id")
    ong_monto_ejecutado = fields.Monetary(string="Ejecutado", currency_field="ong_currency_id")

    @api.constrains("ong_monto_presupuestado", "ong_monto_ejecutado")
    def _check_montos_ong(self):
        for tarea in self:
            if tarea.ong_monto_presupuestado < 0 or tarea.ong_monto_ejecutado < 0:
                raise ValidationError(self.env._("Los montos de una actividad no pueden ser negativos."))

    @api.constrains("ong_partida_id", "ong_asignacion_id")
    def _check_partida_del_fondo(self):
        for tarea in self:
            if tarea.ong_partida_id and tarea.ong_partida_id.fondo_id != tarea.ong_asignacion_id.fondo_id:
                raise ValidationError(self.env._("La partida debe ser del mismo fondo que financia la actividad."))
