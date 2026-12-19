from odoo import api, fields, models
from odoo.exceptions import ValidationError

from .ong_indicador import RESULTADOS


class ProjectTask(models.Model):
    """Una actividad del núcleo es una tarea de Odoo, con su financiamiento.

    Responsable, fecha límite, etapa y estado (hecha o en curso) ya los trae Odoo. Solo se agrega
    de dónde sale el dinero (asignación y rubro), a qué resultado del marco lógico aporta y cuánto
    se presupuestó y ejecutó.
    """

    _inherit = "project.task"

    ong_asignacion_id = fields.Many2one(
        "ong.asignacion",
        string="Financiada con",
        domain="[('proyecto_id', '=', project_id)]",
        help="Asignación del núcleo que paga esta actividad.",
    )
    ong_fondo_id = fields.Many2one(related="ong_asignacion_id.fondo_id", string="Proyecto", store=True)
    ong_partida_id = fields.Many2one(
        "ong.partida",
        string="Rubro",
        domain="[('fondo_id', '=', ong_fondo_id)]",
        help="Rubro del presupuesto del proyecto al que se carga el gasto.",
    )
    ong_resultado = fields.Selection(RESULTADOS, string="Resultado", help="Resultado del marco lógico al que aporta.")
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
                raise ValidationError(self.env._("El rubro debe ser del mismo proyecto que financia la actividad."))
