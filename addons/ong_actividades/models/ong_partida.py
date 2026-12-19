from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import format_amount


class OngPartida(models.Model):
    """Rubro del presupuesto de un proyecto: en qué acordó gastar el financiador.

    Los financiadores piden la rendición por rubro (formación, instrumentos, familias…). Cada
    actividad de un núcleo se carga a un rubro; así se sabe cuánto se ejecutó de cada uno.
    El modelo técnico se llama ong.partida; en la interfaz es «Rubro».
    """

    _name = "ong.partida"
    _description = "Rubro del presupuesto"
    _order = "fondo_id, sequence, id"

    sequence = fields.Integer(default=10)
    name = fields.Char(string="Rubro", required=True)
    fondo_id = fields.Many2one("ong.fondo", string="Proyecto", required=True, index=True, ondelete="cascade")
    currency_id = fields.Many2one(related="fondo_id.currency_id", string="Moneda")
    monto = fields.Monetary(string="Presupuesto", currency_field="currency_id", required=True)
    actividad_ids = fields.One2many("project.task", "ong_partida_id", string="Actividades")
    monto_ejecutado = fields.Monetary(
        string="Ejecutado", currency_field="currency_id", compute="_compute_ejecucion", store=True
    )
    saldo = fields.Monetary(string="Saldo", currency_field="currency_id", compute="_compute_ejecucion", store=True)
    # aggregator=False: sumar porcentajes al agrupar no tiene sentido.
    porcentaje_ejecucion = fields.Float(
        string="% ejecutado", compute="_compute_ejecucion", store=True, aggregator=False
    )

    @api.depends("monto", "actividad_ids.ong_monto_ejecutado")
    def _compute_ejecucion(self):
        for partida in self:
            ejecutado = sum(partida.actividad_ids.mapped("ong_monto_ejecutado"))
            partida.monto_ejecutado = ejecutado
            partida.saldo = partida.monto - ejecutado
            partida.porcentaje_ejecucion = 100 * ejecutado / partida.monto if partida.monto else 0

    @api.constrains("monto", "fondo_id")
    def _check_no_supera_el_fondo(self):
        for fondo in self.fondo_id:
            total = sum(fondo.partida_ids.mapped("monto"))
            if fondo.currency_id.compare_amounts(total, fondo.monto) > 0:
                raise ValidationError(
                    self.env._(
                        "Los rubros de %(fondo)s suman %(total)s y el proyecto es de %(monto)s.",
                        fondo=fondo.name,
                        total=format_amount(self.env, total, fondo.currency_id),
                        monto=format_amount(self.env, fondo.monto, fondo.currency_id),
                    )
                )


class OngFondo(models.Model):
    _inherit = "ong.fondo"

    partida_ids = fields.One2many("ong.partida", "fondo_id", string="Rubros del presupuesto")
