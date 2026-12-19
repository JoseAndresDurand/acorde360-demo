from odoo import api, fields, models

from .ong_pago import ESTADOS_REALIZADOS


class OngFondo(models.Model):
    """El proyecto, visto desde la caja: cuánto salió, cuánto ya está comprometido y cuánto queda.

    Comprometido = pagos aprobados que aún no se entregan al núcleo: el dinero ya tiene destino
    aunque siga en la cuenta. Disponible = monto − pagado − comprometido.
    """

    _inherit = "ong.fondo"

    monto_pagado = fields.Monetary(
        string="Pagado a núcleos", currency_field="currency_id", compute="_compute_caja", store=True
    )
    monto_comprometido = fields.Monetary(
        string="Comprometido",
        currency_field="currency_id",
        compute="_compute_caja",
        store=True,
        help="Pagos aprobados que todavía no se entregan al núcleo.",
    )
    monto_disponible = fields.Monetary(
        string="Disponible", currency_field="currency_id", compute="_compute_caja", store=True
    )

    @api.depends("monto", "asignacion_ids.pago_ids.monto", "asignacion_ids.pago_ids.estado")
    def _compute_caja(self):
        for fondo in self:
            pagos = fondo.asignacion_ids.pago_ids
            fondo.monto_pagado = sum(pagos.filtered(lambda p: p.estado in ESTADOS_REALIZADOS).mapped("monto"))
            fondo.monto_comprometido = sum(pagos.filtered(lambda p: p.estado == "aprobado").mapped("monto"))
            fondo.monto_disponible = fondo.monto - fondo.monto_pagado - fondo.monto_comprometido
