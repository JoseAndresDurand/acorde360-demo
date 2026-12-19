from collections import defaultdict
from datetime import date

from odoo import api, fields, models
from odoo.tools import format_amount

from odoo.addons.ong_pagos.models.ong_pago import ESTADOS_REALIZADOS

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic"]


def porcentaje(parte, total):
    return round(100 * parte / total) if total else 0


class OngTablero(models.AbstractModel):
    """Impacto: la "rentabilidad social" de la ONG, global y por núcleo.

    Los indicadores siguen los criterios de evaluación del CAD-OCDE que se pueden medir con datos
    (eficacia, eficiencia, impacto). Todo se lee con los permisos del usuario: la coordinación de
    un núcleo ve solo el suyo, sin código especial; las reglas de registro hacen el trabajo.
    Los montos se consolidan en USD.
    """

    _inherit = "ong.tablero"

    @api.model
    def obtener_impacto(self, fondo_id=False, celula_id=False, anio=False):
        hoy = fields.Date.context_today(self, fields.Datetime.now())
        Asignacion = self.env["ong.asignacion"]
        todas = Asignacion.search([("fondo_id.estado", "in", ("vigente", "cerrado"))])
        fondos_visibles = todas.fondo_id
        celulas_visibles = todas.proyecto_id.sorted("name")

        asignaciones = todas
        if fondo_id:
            asignaciones = asignaciones.filtered(lambda a: a.fondo_id.id == fondo_id)
        if celula_id:
            asignaciones = asignaciones.filtered(lambda a: a.proyecto_id.id == celula_id)
        celulas = asignaciones.proyecto_id.sorted("name")
        fondos = asignaciones.fondo_id

        # Período: un año calendario (o todo).
        desde, hasta = (date(anio, 1, 1), date(anio, 12, 31)) if anio else (None, None)

        def en_periodo(fecha):
            return not anio or (fecha and desde <= fecha <= hasta)

        pagos = self.env["ong.pago"].search([("asignacion_id", "in", asignaciones.ids)])
        realizados = pagos.filtered(lambda p: p.estado in ESTADOS_REALIZADOS and en_periodo(p.fecha_pago))
        actividades = self.env["project.task"].search([("ong_asignacion_id", "in", asignaciones.ids)])
        actividades = actividades.filtered(lambda t: en_periodo(t.date_deadline and t.date_deadline.date()))

        dominio_benef = [("proyecto_id", "in", celulas.ids)]
        if anio:
            dominio_benef.append(("fecha_ingreso", "<=", hasta))
        # _read_group respeta las reglas de registro: cada rol cuenta solo lo que puede ver.
        Beneficiario = self.env["ong.beneficiario"]
        grupos = (
            Beneficiario._read_group(dominio_benef, ["proyecto_id", "sexo", "rango_edad"], ["__count"])
            if Beneficiario.has_access("read")
            else []
        )
        benef = defaultdict(lambda: {"nina": 0, "nino": 0})
        edades = defaultdict(lambda: {"nina": 0, "nino": 0})
        for celula, sexo, rango, cantidad in grupos:
            benef[celula.id][sexo] += cantidad
            edades[rango][sexo] += cantidad

        def usd(monto, moneda):
            return self._a_usd(monto, moneda)

        # --- Por núcleo ---------------------------------------------------------------
        filas = []
        for celula in celulas:
            de_celula = asignaciones.filtered(lambda a, c=celula: a.proyecto_id == c)
            p_cel = realizados.filtered(lambda p, c=celula: p.proyecto_id == c)
            a_cel = actividades.filtered(lambda t, c=celula: t.project_id == c)
            pagado = sum(usd(p.monto, p.currency_id) for p in p_cel)
            justificado = sum(usd(p.monto, p.currency_id) for p in p_cel if p.estado == "justificado")
            ejecutado = sum(usd(t.ong_monto_ejecutado, t.ong_currency_id) for t in a_cel)
            ninas, ninos = benef[celula.id]["nina"], benef[celula.id]["nino"]
            alcanzados = ninas + ninos
            meta = celula.ong_meta_beneficiarios
            exigibles = a_cel.filtered(lambda t: t.is_closed or (t.date_deadline and t.date_deadline.date() <= hoy))
            hechas = a_cel.filtered(lambda t: t.state == "1_done")
            dias = [(p.fecha_envio - p.fecha_pago).days for p in p_cel if p.fecha_envio and p.fecha_pago]
            filas.append({
                "id": celula.id,
                "celula": celula.name,
                "lugar": ", ".join(x for x in (celula.ong_region, celula.ong_pais_id.name) if x),
                "asignado": sum(usd(a.monto, a.currency_id) for a in de_celula),
                "pagado": pagado,
                "justificado": justificado,
                "ejecutado": ejecutado,
                "meta": meta,
                "alcanzados": alcanzados,
                "ninas": ninas,
                "ninos": ninos,
                "pct_meta": porcentaje(alcanzados, meta),
                "pct_ninas": porcentaje(ninas, alcanzados),
                "costo_beneficiario": ejecutado / alcanzados if alcanzados else 0,
                "por_mil": round(1000 * alcanzados / ejecutado, 1) if ejecutado else 0,
                "actividades_hechas": len(hechas),
                "actividades_exigibles": len(exigibles),
                "actividades_total": len(a_cel),
                "pct_justificado": porcentaje(justificado, pagado),
                "dias_justificar": round(sum(dias) / len(dias)) if dias else None,
                "asistencia": celula.ong_asistencia,
                "riesgo": celula.ong_alumnos_riesgo,
                "pct_riesgo": round(celula.ong_pct_riesgo),
            })

        def total(clave):
            return sum(f[clave] for f in filas)

        alcanzados, meta, ejecutado = total("alcanzados"), total("meta"), total("ejecutado")
        pagado, justificado = total("pagado"), total("justificado")
        dias = [(p.fecha_envio - p.fecha_pago).days for p in realizados if p.fecha_envio and p.fecha_pago]
        hechas, exigibles = total("actividades_hechas"), total("actividades_exigibles")

        # Ejecución del presupuesto frente al tiempo transcurrido, por proyecto vigente. La base es
        # lo asignado a los núcleos que se miran (no el fondo entero): así la coordinación ve
        # cuánto ejecutó de lo suyo, y la dirección, cuánto se ejecutó de lo ya distribuido.
        ejecucion = []
        for fondo in fondos.filtered(lambda f: f.estado == "vigente").sorted("name"):
            gastado = sum(
                t.ong_monto_ejecutado for t in actividades if t.ong_asignacion_id.fondo_id == fondo
            )
            duracion = (fondo.fecha_fin - fondo.fecha_inicio).days if fondo.fecha_inicio and fondo.fecha_fin else 0
            transcurrido = (min(hoy, fondo.fecha_fin) - fondo.fecha_inicio).days if duracion else 0
            ejecucion.append({
                "fondo": fondo.name,
                "moneda": fondo.currency_id.name,
                "ejecutado": porcentaje(gastado, sum(asignaciones.filtered(lambda a, f=fondo: a.fondo_id == f).mapped("monto"))),
                "tiempo": porcentaje(max(transcurrido, 0), duracion),
            })
        monto_vigente = sum(
            usd(a.monto, a.currency_id) for a in asignaciones if a.fondo_id.estado == "vigente"
        )
        ejecutado_vigente = sum(
            usd(t.ong_monto_ejecutado, t.ong_currency_id)
            for t in actividades
            if t.ong_asignacion_id.fondo_id.estado == "vigente"
        )
        tiempo_medio = round(sum(e["tiempo"] for e in ejecucion) / len(ejecucion)) if ejecucion else 0

        # Proyectos por financiador (sostenibilidad: ¿dependemos de uno solo?).
        por_donante = defaultdict(float)
        for fondo in fondos:
            por_donante[fondo.donante_id.name] += usd(fondo.monto, fondo.currency_id)

        dinero = lambda monto: format_amount(self.env, monto, self._usd())  # noqa: E731
        rangos = dict(self.env["ong.beneficiario"]._fields["rango_edad"].selection)
        ninas_total = total("ninas")
        return {
            "usuario": self._usuario(),
            "alcance": "celula" if len(celulas_visibles) == 1 else "global",
            "filtros": {
                "fondos": [{"id": f.id, "nombre": f.name} for f in fondos_visibles.sorted("name")],
                "celulas": [{"id": c.id, "nombre": c.name} for c in celulas_visibles],
                "anios": list(range(hoy.year - 1, hoy.year + 2)),
                "fondo_id": fondo_id or False,
                "celula_id": celula_id or False,
                "anio": anio or False,
            },
            "kpis": [
                {
                    "titulo": "Niñas y niños alcanzados",
                    "valor": str(alcanzados),
                    "detalle": f"{porcentaje(alcanzados, meta)} % de la meta ({meta})",
                    "color": "lila", "icono": "fa-child", "criterio": "Impacto",
                },
                {
                    "titulo": "Niñas entre los atendidos",
                    "valor": f"{porcentaje(ninas_total, alcanzados)} %",
                    "detalle": f"{ninas_total} niñas · {total('ninos')} niños",
                    "color": "naranja", "icono": "fa-venus-mars", "criterio": "Equidad",
                },
                {
                    "titulo": "Costo por beneficiario",
                    "valor": dinero(ejecutado / alcanzados if alcanzados else 0),
                    "detalle": f"{round(1000 * alcanzados / ejecutado, 1) if ejecutado else 0} atendidos por cada 1 000 USD",
                    "color": "verde", "icono": "fa-line-chart", "criterio": "Eficiencia",
                },
                {
                    "titulo": "Presupuesto ejecutado",
                    "valor": f"{porcentaje(ejecutado_vigente, monto_vigente)} %",
                    "detalle": f"de lo asignado, con el {tiempo_medio} % del tiempo transcurrido",
                    "color": "azul", "icono": "fa-tachometer", "criterio": "Eficiencia",
                },
                {
                    "titulo": "Actividades cumplidas",
                    "valor": f"{hechas} de {exigibles}",
                    "detalle": f"{porcentaje(hechas, exigibles)} % de las que ya debían estar hechas",
                    "color": "amarillo", "icono": "fa-check-square-o", "criterio": "Eficacia",
                },
                {
                    "titulo": "Pagos justificados",
                    "valor": f"{porcentaje(justificado, pagado)} %",
                    "detalle": f"en {round(sum(dias) / len(dias)) if dias else '—'} días en promedio",
                    "color": "verde", "icono": "fa-file-text-o", "criterio": "Rendición de cuentas",
                },
            ],
            "graficos": {
                "celulas": [f["celula"] for f in filas],
                "ninas": [f["ninas"] for f in filas],
                "ninos": [f["ninos"] for f in filas],
                "meta": [f["meta"] for f in filas],
                "costo": [round(f["costo_beneficiario"], 2) for f in filas],
                "edades": list(rangos.values()),
                "edades_ninas": [edades[clave]["nina"] for clave in rangos],
                "edades_ninos": [edades[clave]["nino"] for clave in rangos],
                "ejecucion": ejecucion,
                "donantes": list(por_donante),
                "donantes_montos": [round(v) for v in por_donante.values()],
                "actividades_hechas": [f["actividades_hechas"] for f in filas],
                "actividades_pendientes": [f["actividades_total"] - f["actividades_hechas"] for f in filas],
                "justificacion": self._justificacion_por_mes(realizados, hoy),
            },
            "tabla": [
                dict(
                    f,
                    costo_texto=dinero(f["costo_beneficiario"]),
                    ejecutado_texto=dinero(f["ejecutado"]),
                )
                for f in filas
            ],
            "ods": [{"fondo": f.name, "ods": f.ods} for f in fondos.sorted("name") if f.ods],
        }

    def _justificacion_por_mes(self, pagos, hoy):
        """Últimos 12 meses: lo pagado cada mes y cuánto de eso ya está justificado (USD)."""
        inicio = fields.Date.start_of(fields.Date.subtract(hoy, months=11), "month")
        meses = [fields.Date.add(inicio, months=i) for i in range(12)]
        indice = {(m.year, m.month): i for i, m in enumerate(meses)}
        pagado, justificado = [0.0] * 12, [0.0] * 12
        for pago in pagos:
            i = indice.get((pago.fecha_pago.year, pago.fecha_pago.month)) if pago.fecha_pago else None
            if i is None:
                continue
            monto = self._a_usd(pago.monto, pago.currency_id)
            pagado[i] += monto
            if pago.estado == "justificado":
                justificado[i] += monto
        return {
            "meses": [f"{MESES[m.month - 1]} {str(m.year)[2:]}" for m in meses],
            "pagado": [round(v) for v in pagado],
            "justificado": [round(v) for v in justificado],
        }
