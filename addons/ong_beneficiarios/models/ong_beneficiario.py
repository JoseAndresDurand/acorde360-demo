from odoo import api, fields, models

# Minimización de datos: los beneficiarios son menores de edad. Este modelo guarda lo justo para
# contar y rendir cuentas (cuántos, dónde, de qué edad, desde cuándo) y NADA que identifique a la
# persona: sin nombre, sin fecha de nacimiento exacta, sin documento, sin foto y sin texto libre
# (un campo de notas terminaría con nombres o diagnósticos). La identidad real, si hace falta,
# vive en papel en el núcleo, enlazada solo por el código.
# El sexo sí se guarda: la cooperación internacional exige datos desagregados por sexo y edad para
# saber si el programa llega por igual a niñas y niños. Se usa solo en conteos, nunca uno por uno.


class OngBeneficiario(models.Model):
    _name = "ong.beneficiario"
    _description = "Beneficiario (registro anónimo)"
    _rec_name = "codigo"
    _order = "codigo"

    codigo = fields.Char(string="Código", required=True, readonly=True, copy=False, default="/", index=True)
    proyecto_id = fields.Many2one(
        "project.project", string="Núcleo", required=True, index=True, ondelete="restrict"
    )
    rango_edad = fields.Selection(
        [
            ("06_08", "6 a 8 años"),
            ("09_11", "9 a 11 años"),
            ("12_14", "12 a 14 años"),
            ("15_17", "15 a 17 años"),
        ],
        string="Rango de edad",
        required=True,
    )
    sexo = fields.Selection([("nina", "Niña"), ("nino", "Niño")], string="Sexo", required=True)
    fecha_ingreso = fields.Date(string="Fecha de ingreso", required=True, default=fields.Date.context_today)
    active = fields.Boolean(default=True, help="Desmárcalo cuando el beneficiario deja el programa.")

    _codigo_uniq = models.Constraint("UNIQUE (codigo)", "El código de beneficiario ya existe.")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("codigo", "/") == "/":
                vals["codigo"] = self.env["ir.sequence"].next_by_code("ong.beneficiario")
        return super().create(vals_list)
