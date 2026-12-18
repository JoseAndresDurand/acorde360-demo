from odoo import fields, models


class ProjectProject(models.Model):
    _inherit = "project.project"

    ong_meta_beneficiarios = fields.Integer(
        string="Meta de beneficiarios", help="Cuántas niñas y niños se compromete a atender la célula."
    )
    ong_beneficiario_count = fields.Integer(
        string="Beneficiarios activos", compute="_compute_ong_beneficiario_count"
    )

    def _compute_ong_beneficiario_count(self):
        # sudo(): el conteo es un número agregado, sin datos personales, y lo necesita también quien
        # no puede ver los registros (por ejemplo, finanzas en la rendición al donante).
        conteo = dict(
            self.env["ong.beneficiario"]
            .sudo()
            ._read_group([("proyecto_id", "in", self.ids)], ["proyecto_id"], ["__count"])
        )
        for proyecto in self:
            proyecto.ong_beneficiario_count = conteo.get(proyecto, 0)

    def action_ver_ong_beneficiarios(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Beneficiarios"),
            "res_model": "ong.beneficiario",
            "view_mode": "list,form",
            "domain": [("proyecto_id", "=", self.id)],
            "context": {"default_proyecto_id": self.id},
        }
