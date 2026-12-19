from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProjectProject(models.Model):
    _inherit = "project.project"

    ong_meta_beneficiarios = fields.Integer(
        string="Meta de beneficiarios", help="Cuántas niñas y niños se compromete a atender el núcleo."
    )
    ong_beneficiario_count = fields.Integer(
        string="Beneficiarios activos", compute="_compute_ong_beneficiario_count"
    )
    # Asistencia y riesgo de deserción: solo cifras del núcleo, que la coordinación actualiza cada mes.
    # Nunca una ficha por alumno: con menores de edad, el sistema guarda lo mínimo para decidir
    # (dónde actuar primero), no quién es cada niño.
    ong_asistencia = fields.Float(
        string="Asistencia promedio (%)", digits=(5, 1), help="Promedio del último mes, de 0 a 100."
    )
    ong_alumnos_riesgo = fields.Integer(
        string="Alumnos en riesgo de deserción",
        help="Cuántos faltaron a más de la mitad de las clases del último mes.",
    )
    ong_pct_riesgo = fields.Float(
        string="% en riesgo", digits=(5, 1), compute="_compute_ong_pct_riesgo", aggregator=False
    )

    def _compute_ong_beneficiario_count(self):
        # sudo(): el conteo es un número agregado, sin datos personales, y lo necesita también quien
        # no puede ver los registros (por ejemplo, finanzas en la rendición al financiador).
        conteo = dict(
            self.env["ong.beneficiario"]
            .sudo()
            ._read_group([("proyecto_id", "in", self.ids)], ["proyecto_id"], ["__count"])
        )
        for proyecto in self:
            proyecto.ong_beneficiario_count = conteo.get(proyecto, 0)

    @api.depends("ong_alumnos_riesgo")
    def _compute_ong_pct_riesgo(self):
        for proyecto in self:
            total = proyecto.ong_beneficiario_count
            proyecto.ong_pct_riesgo = 100 * proyecto.ong_alumnos_riesgo / total if total else 0

    @api.constrains("ong_asistencia", "ong_alumnos_riesgo")
    def _check_ong_seguimiento(self):
        for proyecto in self:
            if not 0 <= proyecto.ong_asistencia <= 100:
                raise ValidationError(self.env._("La asistencia promedio va de 0 a 100 %."))
            if proyecto.ong_alumnos_riesgo < 0:
                raise ValidationError(self.env._("Los alumnos en riesgo no pueden ser negativos."))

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
