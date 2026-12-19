from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class OngFondo(models.Model):
    """Proyecto financiado: el dinero que llega de un financiador con un convenio.

    El modelo técnico se llama ong.fondo (así nació la demo); en la interfaz es «Proyecto». Cambiar
    el nombre técnico obligaría a migrar la base y todas las referencias, sin ganar nada visible.
    """

    _name = "ong.fondo"
    _description = "Proyecto financiado"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "fecha_inicio desc, id desc"
    # El buscador de los campos Many2one encuentra el proyecto por nombre o por código (PRY-024).
    _rec_names_search = ["name", "codigo"]

    name = fields.Char(string="Nombre del proyecto", required=True, tracking=True)
    codigo = fields.Char(string="Código", copy=False, index=True, help="Código interno, por ejemplo PRY-024.")
    active = fields.Boolean(default=True)
    donante_id = fields.Many2one("res.partner", string="Financiador", required=True, tracking=True)
    convenio = fields.Char(string="N.º de convenio", tracking=True)
    origen = fields.Selection(
        [
            ("renovacion", "Renovación"),
            ("postulacion", "Postulación a fondo concursable"),
            ("solicitud", "Solicitud del aliado"),
            ("campana", "Campaña de donaciones"),
        ],
        string="¿Cómo nace?",
    )
    restringido = fields.Boolean(
        string="Fondos restringidos",
        default=True,
        help="Restringido: el financiador decide en qué se puede gastar. Libre: lo decide la ONG.",
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Moneda",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    monto = fields.Monetary(string="Monto", currency_field="currency_id", required=True, tracking=True)
    tipo_cambio = fields.Char(string="Tipo de cambio", compute="_compute_tipo_cambio")
    fecha_inicio = fields.Date(string="Inicio de vigencia")
    fecha_fin = fields.Date(string="Fin de vigencia")
    estado = fields.Selection(
        [("borrador", "Borrador"), ("vigente", "Vigente"), ("cerrado", "Cerrado")],
        string="Estado",
        default="borrador",
        required=True,
        tracking=True,
    )
    restricciones = fields.Text(string="Condiciones del financiador")
    ods = fields.Char(
        string="ODS",
        help="Objetivos de Desarrollo Sostenible a los que aporta el proyecto, por ejemplo: ODS 4 · ODS 5.",
    )
    # Cada financiador pide sus informes con su ritmo y en su idioma.
    frecuencia_informe = fields.Selection(
        [("mensual", "Mensual"), ("trimestral", "Trimestral"), ("semestral", "Semestral"), ("anual", "Anual")],
        string="Frecuencia de informes",
    )
    idioma_informe = fields.Selection(
        [("es", "Español"), ("en", "Inglés"), ("fr", "Francés"), ("pt", "Portugués")],
        string="Idioma del informe",
        default="es",
    )
    fecha_proximo_informe = fields.Date(string="Próximo informe", tracking=True)
    dias_proximo_informe = fields.Integer(
        string="Días para el informe",
        compute="_compute_dias_proximo_informe",
        help="Positivo: días que faltan. Negativo: días de atraso.",
    )

    @api.depends("fecha_proximo_informe")
    @api.depends_context("tz")
    def _compute_dias_proximo_informe(self):
        hoy = fields.Date.context_today(self)
        for fondo in self:
            fecha = fondo.fecha_proximo_informe
            fondo.dias_proximo_informe = (fecha - hoy).days if fecha else 0

    @api.depends("currency_id")
    def _compute_tipo_cambio(self):
        # Referencia para quien compara en dólares: los montos se guardan en su moneda original.
        usd = self.env.ref("base.USD")
        hoy = fields.Date.context_today(self)
        for fondo in self:
            moneda = fondo.currency_id
            if not moneda or moneda == usd:
                fondo.tipo_cambio = False
                continue
            valor = moneda._convert(1.0, usd, self.env.company, hoy, round=False)
            fondo.tipo_cambio = f"1 {moneda.name} = {valor:.2f} USD".replace(".", ",")

    @api.constrains("monto")
    def _check_monto(self):
        for fondo in self:
            if fondo.monto <= 0:
                raise ValidationError(self.env._("El monto del proyecto debe ser mayor que cero."))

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
        self._check_estado("borrador", self.env._("Solo un proyecto en borrador puede activarse."))
        self.write({"estado": "vigente"})

    def action_cerrar(self):
        self._check_estado("vigente", self.env._("Solo un proyecto vigente puede cerrarse."))
        self.write({"estado": "cerrado"})
