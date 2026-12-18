from odoo import api, fields, models
from odoo.tools import format_amount
from odoo.exceptions import ValidationError

from .ong_pago import ESTADOS_REALIZADOS


class OngAsignacion(models.Model):
    _inherit = "ong.asignacion"

    pago_ids = fields.One2many("ong.pago", "asignacion_id", string="Cronograma de pagos")
    monto_programado = fields.Monetary(
        string="Programado", currency_field="currency_id", compute="_compute_montos_pagos", store=True
    )
    monto_pagado = fields.Monetary(
        string="Pagado", currency_field="currency_id", compute="_compute_montos_pagos", store=True
    )
    monto_por_programar = fields.Monetary(
        string="Por programar", currency_field="currency_id", compute="_compute_montos_pagos", store=True
    )

    @api.depends("monto", "pago_ids.monto", "pago_ids.estado")
    def _compute_montos_pagos(self):
        for asignacion in self:
            asignacion.monto_programado = sum(asignacion.pago_ids.mapped("monto"))
            asignacion.monto_por_programar = asignacion.monto - asignacion.monto_programado
            pagados = asignacion.pago_ids.filtered(lambda p: p.estado in ESTADOS_REALIZADOS)
            asignacion.monto_pagado = sum(pagados.mapped("monto"))

    # Aviso inmediato en pantalla, mientras se agregan cuotas y ANTES de guardar.
    # No bloquea: el bloqueo real lo hace la restricción al guardar (_check_pagos_no_superan).
    @api.onchange("monto", "pago_ids")
    def _onchange_aviso_pagos(self):
        programado = sum(self.pago_ids.mapped("monto"))
        if self.currency_id and self.currency_id.compare_amounts(programado, self.monto) > 0:
            return {
                "warning": {
                    "title": self.env._("Pagos por encima de lo asignado"),
                    "message": self.env._(
                        "Las cuotas suman %(programado)s y lo asignado es %(monto)s. Así no se podrá guardar.",
                        programado=format_amount(self.env, programado, self.currency_id),
                        monto=format_amount(self.env, self.monto, self.currency_id),
                    ),
                }
            }

    @api.constrains("monto")
    def _check_monto_cubre_pagos(self):
        self._check_pagos_no_superan()

    def _check_pagos_no_superan(self):
        for asignacion in self:
            if asignacion.currency_id.compare_amounts(asignacion.monto_programado, asignacion.monto) > 0:
                raise ValidationError(
                    self.env._(
                        "Los pagos programados (%(programado)s) superan lo asignado a %(asignacion)s (%(monto)s).",
                        programado=format_amount(self.env, asignacion.monto_programado, asignacion.currency_id),
                        asignacion=asignacion.display_name,
                        monto=format_amount(self.env, asignacion.monto, asignacion.currency_id),
                    )
                )
