from odoo import api, fields, models
from odoo.exceptions import ValidationError

# Marco lógico: los resultados que el proyecto promete al financiador. Cada actividad aporta a uno
# y cada indicador lo mide. Son genéricos de un programa de formación musical; con el cliente se
# reemplazan por los de su propio marco lógico.
RESULTADOS = [
    ("r1", "R1 · Formación musical"),
    ("r2", "R2 · Desarrollo socioemocional"),
    ("r3", "R3 · Familias que participan"),
    ("r4", "R4 · Presentaciones y comunidad"),
    ("r5", "R5 · Gestión del núcleo"),
]


class OngIndicador(models.Model):
    """Indicador del marco lógico: meta, logro y de dónde sale el dato.

    La «fuente de verificación» es lo primero que pregunta un evaluador: sin ella, el número
    no se puede auditar.
    """

    _name = "ong.indicador"
    _description = "Indicador del marco lógico"
    _order = "fondo_id, resultado, sequence, id"

    sequence = fields.Integer(default=10)
    fondo_id = fields.Many2one("ong.fondo", string="Proyecto", required=True, index=True, ondelete="cascade")
    resultado = fields.Selection(RESULTADOS, string="Resultado", required=True)
    name = fields.Char(string="Indicador", required=True)
    # Sin suma al agrupar: cada indicador mide algo distinto (alumnos, familias, presentaciones).
    meta = fields.Integer(string="Meta", required=True, aggregator=False)
    logro = fields.Integer(string="Logrado", aggregator=False)
    fuente = fields.Char(string="Fuente de verificación", help="De dónde sale el dato: registro, ficha, acta…")
    # aggregator=False: sumar porcentajes al agrupar no tiene sentido.
    avance = fields.Float(string="% de avance", compute="_compute_avance", store=True, aggregator=False)

    @api.depends("meta", "logro")
    def _compute_avance(self):
        for indicador in self:
            indicador.avance = 100 * indicador.logro / indicador.meta if indicador.meta else 0

    @api.constrains("meta", "logro")
    def _check_cifras(self):
        for indicador in self:
            if indicador.meta <= 0:
                raise ValidationError(self.env._("La meta de «%s» debe ser mayor que cero.", indicador.name))
            if indicador.logro < 0:
                raise ValidationError(self.env._("El logro de «%s» no puede ser negativo.", indicador.name))


class OngFondo(models.Model):
    _inherit = "ong.fondo"

    indicador_ids = fields.One2many("ong.indicador", "fondo_id", string="Marco lógico")
