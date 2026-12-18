from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    ong_fondo_ids = fields.One2many("ong.fondo", "donante_id", string="Fondos donados")
