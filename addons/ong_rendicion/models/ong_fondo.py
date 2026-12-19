from odoo import fields, models

from odoo.addons.ong_pagos.models.ong_pago import ESTADOS_REALIZADOS


class OngFondo(models.Model):
    _inherit = "ong.fondo"

    # Fecha de emisión en la zona horaria del usuario (Perú: UTC-5). Ni time.strftime ni
    # fields.Date.today sirven: usan la hora del servidor (UTC), y después de las 19:00 en
    # Lima el informe saldría con la fecha de mañana.
    rendicion_fecha = fields.Date(string="Fecha de emisión", compute="_compute_rendicion_fecha")

    def _compute_rendicion_fecha(self):
        hoy = fields.Date.context_today(self, fields.Datetime.now())
        for fondo in self:
            fondo.rendicion_fecha = hoy

    def _rendicion_lineas(self):
        """Una línea por asignación con lo que el financiador quiere saber de cada núcleo.

        La lógica vive en Python y no en la plantilla: así se prueba con TransactionCase
        y la plantilla QWeb solo presenta.
        """
        self.ensure_one()
        lineas = []
        for asignacion in self.asignacion_ids.sorted(lambda a: a.proyecto_id.name or ""):
            pagos = asignacion.pago_ids
            pagado = sum(pagos.filtered(lambda p: p.estado in ESTADOS_REALIZADOS).mapped("monto"))
            justificado = sum(pagos.filtered(lambda p: p.estado == "justificado").mapped("monto"))
            lineas.append(
                {
                    "celula": asignacion.proyecto_id.name,
                    "concepto": asignacion.concepto or "",
                    "asignado": asignacion.monto,
                    "pagado": pagado,
                    "justificado": justificado,
                    "por_justificar": pagado - justificado,
                    "beneficiarios": asignacion.proyecto_id.ong_beneficiario_count,
                }
            )
        return lineas

    def _rendicion_totales(self):
        self.ensure_one()
        lineas = self._rendicion_lineas()
        totales = {
            clave: sum(linea[clave] for linea in lineas)
            for clave in ("asignado", "pagado", "justificado", "por_justificar", "beneficiarios")
        }
        totales["saldo"] = self.saldo
        return totales

    def _rendicion_pagos(self):
        self.ensure_one()
        return self.asignacion_ids.pago_ids.filtered(lambda p: p.estado in ESTADOS_REALIZADOS).sorted(
            lambda p: (p.fecha_pago, p.id)
        )

    def _rendicion_partidas(self):
        """Ejecución por rubro del presupuesto: así la piden los financiadores."""
        self.ensure_one()
        return [
            {
                "partida": partida.name,
                "presupuesto": partida.monto,
                "ejecutado": partida.monto_ejecutado,
                "saldo": partida.saldo,
                "porcentaje": round(partida.porcentaje_ejecucion),
            }
            for partida in self.partida_ids
        ]

    def _rendicion_indicadores(self):
        """Marco lógico agrupado por resultado: [(resultado, [indicadores])], en el orden R1…R5."""
        self.ensure_one()
        nombres = dict(self.env["ong.indicador"]._fields["resultado"].selection)
        grupos = {}
        for indicador in self.indicador_ids.sorted(lambda i: (i.resultado, i.sequence, i.id)):
            grupos.setdefault(indicador.resultado, []).append({
                "nombre": indicador.name,
                "meta": indicador.meta,
                "logro": indicador.logro,
                "avance": round(indicador.avance),
                "fuente": indicador.fuente or "",
            })
        return [(nombres[clave], filas) for clave, filas in grupos.items()]

    def action_rendicion_pdf(self):
        return self.env.ref("ong_rendicion.action_report_rendicion_fondo").report_action(self)
