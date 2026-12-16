from odoo import api, fields, models
from odoo.exceptions import ValidationError


class OngAsignacion(models.Model):
    _name = "ong.asignacion"
    _description = "Asignación de fondo a célula"
    _order = "fecha desc, id desc"

    fondo_id = fields.Many2one(
        "ong.fondo",
        string="Fondo",
        required=True,
        index=True,
        ondelete="restrict",
        domain="[('estado', '=', 'vigente')]",
    )
    proyecto_id = fields.Many2one(
        "project.project", string="Célula", required=True, index=True, ondelete="restrict"
    )
    currency_id = fields.Many2one(related="fondo_id.currency_id", string="Moneda")
    monto = fields.Monetary(string="Monto asignado", currency_field="currency_id", required=True)
    fecha = fields.Date(string="Fecha", required=True, default=fields.Date.context_today)
    concepto = fields.Char(string="Concepto")

    # Sin un campo "name", Odoo mostraría "ong.asignacion,1" en las migas de pan y en los enlaces.
    @api.depends("proyecto_id.name", "fondo_id.name")
    def _compute_display_name(self):
        for asignacion in self:
            partes = [asignacion.proyecto_id.name, asignacion.fondo_id.name]
            asignacion.display_name = " · ".join(parte for parte in partes if parte)

    @api.constrains("monto")
    def _check_monto(self):
        for asignacion in self:
            if asignacion.monto <= 0:
                raise ValidationError(self.env._("El monto asignado debe ser mayor que cero."))

    # También "monto": sin él, una asignación de un fondo cerrado podría editarse por código o importación.
    @api.constrains("fondo_id", "monto")
    def _check_fondo_vigente(self):
        for asignacion in self:
            if asignacion.fondo_id.estado != "vigente":
                raise ValidationError(
                    self.env._("Solo se puede asignar desde un fondo vigente: %s", asignacion.fondo_id.name)
                )

    @api.constrains("monto", "fondo_id")
    def _check_saldo(self):
        self.fondo_id._check_saldo_no_negativo()
