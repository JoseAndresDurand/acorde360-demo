from collections import defaultdict

from odoo import api, models
from odoo.tools import format_amount
from odoo.tools.misc import formatLang

# Color de cada tipo de financiador en la matriz: la misma paleta de la marca.
COLOR_TIPO = {
    "cooperacion": "azul",
    "fundacion": "verde",
    "empresa": "naranja",
    "gobierno": "amarillo",
    "personas": "lila",
}
# Desde qué porcentaje un núcleo "depende" de un solo financiador (riesgo de sostenibilidad).
UMBRAL_DEPENDENCIA = 80


class OngTablero(models.AbstractModel):
    """Matriz núcleo × financiador: cuánto aporta cada financiador a cada núcleo, en USD.

    Responde dos preguntas de la dirección: «¿de quién depende cada núcleo?» y «¿qué núcleos se
    quedan sin dinero si un financiador se va?». Se lee con los permisos del usuario.
    """

    _inherit = "ong.tablero"

    def _miles(self, monto):
        """35000.4 → '35,000': sin decimales y con el separador de miles del idioma, como en Inicio."""
        return formatLang(self.env, round(monto), digits=0)

    @api.model
    def obtener_matriz(self, incluir_cerrados=False):
        estados = ("vigente", "cerrado") if incluir_cerrados else ("vigente",)
        asignaciones = self.env["ong.asignacion"].search([("fondo_id.estado", "in", estados)])
        tipos = dict(self.env["res.partner"]._fields["ong_tipo_financiador"].selection)

        # monto_usd ya viene convertido con el tipo de cambio de la fecha de cada asignación.
        celda = defaultdict(float)
        por_nucleo = defaultdict(float)
        por_financiador = defaultdict(float)
        for asignacion in asignaciones:
            clave = (asignacion.proyecto_id, asignacion.donante_id)
            celda[clave] += asignacion.monto_usd
            por_nucleo[asignacion.proyecto_id] += asignacion.monto_usd
            por_financiador[asignacion.donante_id] += asignacion.monto_usd
        total = sum(por_nucleo.values())
        maximo = max(celda.values(), default=0)

        financiadores = sorted(por_financiador, key=lambda f: -por_financiador[f])
        nucleos = sorted(por_nucleo, key=lambda n: n.name)

        columnas = [{
            "id": financiador.id,
            "nombre": financiador.name,
            "tipo": tipos.get(financiador.ong_tipo_financiador, "Sin tipo"),
            "color": COLOR_TIPO.get(financiador.ong_tipo_financiador, "gris"),
            "total": self._miles(por_financiador[financiador]),
            "pct": round(100 * por_financiador[financiador] / total) if total else 0,
        } for financiador in financiadores]

        filas = []
        for nucleo in nucleos:
            celdas = []
            for financiador in financiadores:
                monto = celda.get((nucleo, financiador), 0.0)
                celdas.append({
                    "donante_id": financiador.id,
                    "texto": self._miles(monto) if monto else "",
                    # Intensidad del color, de 0 a 1, relativa a la celda más grande de la matriz.
                    "intensidad": round(monto / maximo, 2) if maximo else 0,
                })
            principal = max(financiadores, key=lambda f: celda.get((nucleo, f), 0.0))
            dependencia = round(100 * celda[(nucleo, principal)] / por_nucleo[nucleo])
            filas.append({
                "id": nucleo.id,
                "nombre": nucleo.name,
                "codigo": nucleo.ong_codigo or "",
                "lugar": ", ".join(x for x in (nucleo.ong_region, nucleo.ong_pais_id.name) if x),
                "celdas": celdas,
                "total": self._miles(por_nucleo[nucleo]),
                "fuentes": sum(1 for f in financiadores if celda.get((nucleo, f))),
                "dependencia": dependencia,
                "principal": principal.name,
                "riesgo": dependencia >= UMBRAL_DEPENDENCIA,
            })

        en_riesgo = [f for f in filas if f["riesgo"]]
        principal = columnas[0] if columnas else None
        return {
            "incluir_cerrados": incluir_cerrados,
            "umbral": UMBRAL_DEPENDENCIA,
            "columnas": columnas,
            "filas": filas,
            "total": self._miles(total),
            "tipos": [
                {"nombre": nombre, "color": COLOR_TIPO[clave]}
                for clave, nombre in tipos.items()
                if any(c["tipo"] == nombre for c in columnas)
            ],
            "kpis": [
                {
                    "titulo": "Asignado a núcleos",
                    "valor": format_amount(self.env, total, self._usd()),
                    "detalle": f"{len(filas)} núcleos · {len(columnas)} financiadores",
                    "color": "azul",
                    "icono": "fa-random",
                },
                {
                    "titulo": "Financiador principal",
                    "valor": f"{principal['pct']} %" if principal else "—",
                    "detalle": principal["nombre"] if principal else "Sin asignaciones",
                    "color": "verde",
                    "icono": "fa-handshake-o",
                },
                {
                    "titulo": "Núcleos con un solo sostén",
                    "valor": str(len(en_riesgo)),
                    "detalle": (
                        f"reciben {UMBRAL_DEPENDENCIA} % o más de un mismo financiador"
                        if en_riesgo else "Ningún núcleo depende de un solo financiador"
                    ),
                    "color": "naranja",
                    "icono": "fa-exclamation-triangle",
                    "alerta": bool(en_riesgo),
                },
            ],
        }
