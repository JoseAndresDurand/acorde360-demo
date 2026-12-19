from odoo import fields, models

# Quién financia cambia cómo se rinde: una agencia de cooperación pide marco lógico e informes en su
# idioma; una empresa, su convenio; los socios individuales, una carta anual.
TIPOS_FINANCIADOR = [
    ("cooperacion", "Cooperación internacional"),
    ("fundacion", "Fundación"),
    ("empresa", "Empresa con convenio"),
    ("gobierno", "Gobierno"),
    ("personas", "Socios y donantes individuales"),
]


class ResPartner(models.Model):
    _inherit = "res.partner"

    ong_fondo_ids = fields.One2many("ong.fondo", "donante_id", string="Proyectos financiados")
    ong_tipo_financiador = fields.Selection(TIPOS_FINANCIADOR, string="Tipo de financiador")
