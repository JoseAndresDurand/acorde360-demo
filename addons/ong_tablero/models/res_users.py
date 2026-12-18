from odoo import fields, models


class ResUsers(models.Model):
    _inherit = "res.users"

    ong_ver_como = fields.Boolean(
        string="En el selector «Ver como»",
        help="Usuario de demostración: aparece en el selector de la barra superior para ver el sistema con su rol.",
    )
