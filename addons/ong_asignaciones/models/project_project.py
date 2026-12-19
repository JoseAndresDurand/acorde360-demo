from odoo import api, fields, models


class ProjectProject(models.Model):
    _inherit = "project.project"

    # Prefijo ong_ en campos agregados a un modelo de Odoo: evita choques con otros módulos.
    ong_asignacion_ids = fields.One2many("ong.asignacion", "proyecto_id", string="Proyectos asignados")
    ong_codigo = fields.Char(string="Código del núcleo", help="Código corto, por ejemplo NUC-RCL.")
    ong_region = fields.Char(string="Región", help="Región o departamento donde trabaja el núcleo.")
    ong_pais_id = fields.Many2one("res.country", string="País")
    ong_asignacion_count = fields.Integer(
        string="N.º de asignaciones", compute="_compute_ong_asignacion_count"
    )

    @api.depends("ong_asignacion_ids")
    def _compute_ong_asignacion_count(self):
        for proyecto in self:
            proyecto.ong_asignacion_count = len(proyecto.ong_asignacion_ids)

    def action_ver_ong_asignaciones(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Proyectos asignados"),
            "res_model": "ong.asignacion",
            "view_mode": "list,form",
            "domain": [("proyecto_id", "=", self.id)],
            "context": {"default_proyecto_id": self.id},
        }
