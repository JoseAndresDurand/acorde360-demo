from odoo import api, fields, models
from odoo.tools import format_amount
from odoo.exceptions import UserError, ValidationError


class OngFondo(models.Model):
    _inherit = "ong.fondo"

    asignacion_ids = fields.One2many("ong.asignacion", "fondo_id", string="Asignaciones")
    monto_asignado = fields.Monetary(
        string="Asignado", currency_field="currency_id", compute="_compute_saldo", store=True
    )
    saldo = fields.Monetary(
        string="Saldo por asignar", currency_field="currency_id", compute="_compute_saldo", store=True
    )

    @api.depends("monto", "asignacion_ids.monto")
    def _compute_saldo(self):
        for fondo in self:
            fondo.monto_asignado = sum(fondo.asignacion_ids.mapped("monto"))
            fondo.saldo = fondo.monto - fondo.monto_asignado

    def write(self, vals):
        # Las asignaciones toman la moneda del proyecto: cambiarla reinterpretaría sus montos (USD → EUR).
        if "currency_id" in vals:
            if self.filtered(lambda f: f.asignacion_ids and f.currency_id.id != vals["currency_id"]):
                raise UserError(
                    self.env._("No se puede cambiar la moneda de un proyecto que ya tiene asignaciones.")
                )
        return super().write(vals)

    @api.constrains("monto")
    def _check_monto_cubre_asignaciones(self):
        self._check_saldo_no_negativo()

    def _check_saldo_no_negativo(self):
        for fondo in self:
            if fondo.currency_id.compare_amounts(fondo.monto_asignado, fondo.monto) > 0:
                raise ValidationError(
                    self.env._(
                        "Lo asignado (%(asignado)s) supera el monto del proyecto %(fondo)s (%(monto)s).",
                        asignado=format_amount(self.env, fondo.monto_asignado, fondo.currency_id),
                        fondo=fondo.name,
                        monto=format_amount(self.env, fondo.monto, fondo.currency_id),
                    )
                )
