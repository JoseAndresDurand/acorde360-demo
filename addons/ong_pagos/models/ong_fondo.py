from odoo import api, fields, models

from .ong_pago import ESTADOS_REALIZADOS

# Puntos de diferencia entre el tiempo transcurrido y el dinero pagado desde los que conviene mirar el
# proyecto. Pregunta abierta para el cliente: ¿qué desfase le preocupa a cada financiador?
DESFASE_ATENCION = 25


class OngFondo(models.Model):
    """El proyecto, visto desde la caja: cuánto salió, cuánto ya está comprometido y cuánto queda.

    Comprometido = pagos aprobados que aún no se entregan al núcleo: el dinero ya tiene destino
    aunque siga en la cuenta. Disponible = monto − pagado − comprometido.
    """

    _inherit = "ong.fondo"

    pago_ids = fields.One2many("ong.pago", "fondo_id", string="Pagos", readonly=True)
    avance_pagado = fields.Float(string="Dinero pagado (%)", compute="_compute_avance_pagado")
    salud = fields.Selection(
        [("bien", "En ritmo"), ("atencion", "Atención"), ("alerta", "Con alertas")],
        string="Situación",
        compute="_compute_salud",
    )
    alertas = fields.Char(string="Alertas", compute="_compute_salud")
    monto_pagado = fields.Monetary(
        string="Pagado a núcleos", currency_field="currency_id", compute="_compute_caja", store=True
    )
    monto_comprometido = fields.Monetary(
        string="Comprometido",
        currency_field="currency_id",
        compute="_compute_caja",
        store=True,
        help="Pagos aprobados que todavía no se entregan al núcleo.",
    )
    monto_disponible = fields.Monetary(
        string="Disponible", currency_field="currency_id", compute="_compute_caja", store=True
    )

    @api.depends("monto", "asignacion_ids.pago_ids.monto", "asignacion_ids.pago_ids.estado")
    def _compute_caja(self):
        for fondo in self:
            pagos = fondo.asignacion_ids.pago_ids
            fondo.monto_pagado = sum(pagos.filtered(lambda p: p.estado in ESTADOS_REALIZADOS).mapped("monto"))
            fondo.monto_comprometido = sum(pagos.filtered(lambda p: p.estado == "aprobado").mapped("monto"))
            fondo.monto_disponible = fondo.monto - fondo.monto_pagado - fondo.monto_comprometido

    @api.depends("monto", "monto_pagado")
    def _compute_avance_pagado(self):
        for fondo in self:
            fondo.avance_pagado = round(100 * fondo.monto_pagado / fondo.monto) if fondo.monto else 0

    @api.depends("estado", "fecha_proximo_informe", "avance_tiempo", "avance_pagado", "pago_ids.plazo_vencido")
    @api.depends_context("uid", "tz")
    def _compute_salud(self):
        """Qué necesita atención en el proyecto, en palabras. Solo mira los proyectos vigentes."""
        rinde = self.env.user.has_group("ong_fondos.group_ong_cooperacion")
        for fondo in self:
            if fondo.estado != "vigente":
                fondo.salud = fondo.alertas = False
                continue
            avisos = []
            # Los informes al financiador no dependen de la coordinación de un núcleo.
            if rinde and fondo.fecha_proximo_informe and fondo.dias_proximo_informe < 0:
                avisos.append(self.env._("Informe al financiador vencido"))
            vencidos = len(fondo.pago_ids.filtered("plazo_vencido"))
            if vencidos == 1:
                avisos.append(self.env._("1 pago con la justificación vencida"))
            elif vencidos:
                avisos.append(self.env._("%s pagos con la justificación vencida", vencidos))
            fondo.salud = "alerta" if avisos else "bien"
            # El ritmo de los pagos tampoco: lo decide dirección.
            if rinde and not avisos and fondo.avance_tiempo - fondo.avance_pagado >= DESFASE_ATENCION:
                fondo.salud = "atencion"
                avisos.append(self.env._("Los pagos van más lento que el tiempo del convenio"))
            fondo.alertas = " · ".join(avisos)
