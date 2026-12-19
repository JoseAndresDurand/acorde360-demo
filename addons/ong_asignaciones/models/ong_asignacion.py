from odoo import api, fields, models
from odoo.exceptions import ValidationError


class OngAsignacion(models.Model):
    _name = "ong.asignacion"
    _description = "Asignación de proyecto a núcleo"
    _order = "fecha desc, id desc"

    fondo_id = fields.Many2one(
        "ong.fondo",
        string="Proyecto",
        required=True,
        index=True,
        ondelete="restrict",
        domain="[('estado', '=', 'vigente')]",
    )
    proyecto_id = fields.Many2one(
        "project.project", string="Núcleo", required=True, index=True, ondelete="restrict"
    )
    # store=True: la matriz núcleo × financiador agrupa por este campo.
    donante_id = fields.Many2one(related="fondo_id.donante_id", string="Financiador", store=True)
    currency_id = fields.Many2one(related="fondo_id.currency_id", string="Moneda")
    monto = fields.Monetary(string="Monto asignado", currency_field="currency_id", required=True)
    # Sumar soles con euros no tiene sentido: la matriz suma este campo, convertido a USD con el
    # tipo de cambio de la fecha de la asignación.
    monto_usd = fields.Float(
        string="Monto en USD", digits=(16, 2), compute="_compute_monto_usd", store=True
    )
    fecha = fields.Date(string="Fecha", required=True, default=fields.Date.context_today)
    concepto = fields.Char(string="Concepto")

    # Sin un campo "name", Odoo mostraría "ong.asignacion,1" en las migas de pan y en los enlaces.
    @api.depends("proyecto_id.name", "fondo_id.name")
    def _compute_display_name(self):
        for asignacion in self:
            partes = [asignacion.proyecto_id.name, asignacion.fondo_id.name]
            asignacion.display_name = " · ".join(parte for parte in partes if parte)

    @api.depends("monto", "currency_id", "fecha")
    def _compute_monto_usd(self):
        usd = self.env.ref("base.USD")
        for asignacion in self:
            moneda = asignacion.currency_id
            if not moneda or moneda == usd:
                asignacion.monto_usd = asignacion.monto
            else:
                asignacion.monto_usd = moneda._convert(
                    asignacion.monto, usd, self.env.company, asignacion.fecha or fields.Date.context_today(self)
                )

    @api.constrains("monto")
    def _check_monto(self):
        for asignacion in self:
            if asignacion.monto <= 0:
                raise ValidationError(self.env._("El monto asignado debe ser mayor que cero."))

    # También "monto": sin él, una asignación de un proyecto cerrado podría editarse por código o importación.
    @api.constrains("fondo_id", "monto")
    def _check_fondo_vigente(self):
        for asignacion in self:
            if asignacion.fondo_id.estado != "vigente":
                raise ValidationError(
                    self.env._("Solo se puede asignar desde un proyecto vigente: %s", asignacion.fondo_id.name)
                )

    @api.constrains("monto", "fondo_id")
    def _check_saldo(self):
        self.fondo_id._check_saldo_no_negativo()
