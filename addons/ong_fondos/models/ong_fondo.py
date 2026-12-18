from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class OngFondo(models.Model):
    _name = "ong.fondo"
    _description = "Fondo de donante"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "fecha_inicio desc, id desc"

    name = fields.Char(string="Nombre del fondo", required=True, tracking=True)
    active = fields.Boolean(default=True)
    donante_id = fields.Many2one(
        "res.partner", string="Donante", required=True, tracking=True
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Moneda",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    monto = fields.Monetary(
        string="Monto", currency_field="currency_id", required=True, tracking=True
    )
    fecha_inicio = fields.Date(string="Inicio de vigencia")
    fecha_fin = fields.Date(string="Fin de vigencia")
    estado = fields.Selection(
        [("borrador", "Borrador"), ("vigente", "Vigente"), ("cerrado", "Cerrado")],
        string="Estado",
        default="borrador",
        required=True,
        tracking=True,
    )
    restricciones = fields.Text(string="Restricciones de uso")
    ods = fields.Char(
        string="ODS",
        help="Objetivos de Desarrollo Sostenible a los que aporta el fondo, por ejemplo: ODS 4 · ODS 5.",
    )

    @api.constrains("monto")
    def _check_monto(self):
        for fondo in self:
            if fondo.monto <= 0:
                raise ValidationError(self.env._("El monto del fondo debe ser mayor que cero."))

    @api.constrains("fecha_inicio", "fecha_fin")
    def _check_fechas(self):
        for fondo in self:
            if fondo.fecha_inicio and fondo.fecha_fin and fondo.fecha_fin < fondo.fecha_inicio:
                raise ValidationError(
                    self.env._("El fin de vigencia no puede ser anterior al inicio.")
                )

    def _check_estado(self, estado_origen, mensaje):
        # La regla vive en el servidor: ocultar el botón en la vista no basta,
        # el método también se puede llamar por API, importación o desde otro módulo.
        if any(fondo.estado != estado_origen for fondo in self):
            raise UserError(mensaje)

    def action_activar(self):
        self._check_estado("borrador", self.env._("Solo un fondo en borrador puede activarse."))
        self.write({"estado": "vigente"})

    def action_cerrar(self):
        self._check_estado("vigente", self.env._("Solo un fondo vigente puede cerrarse."))
        self.write({"estado": "cerrado"})
