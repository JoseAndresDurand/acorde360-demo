from odoo import api, models

from .ong_escenario import FAMILIAS, FORMACION, GESTION, INSTRUMENTOS, LOGISTICA

# Segunda parte del escenario: 13 núcleos y 3 proyectos más, para que la demo tenga el volumen de una ONG
# en marcha (25 núcleos). Se suma a lo que ya existe, sin modificarlo: sirve igual en una base nueva y en
# una ya instalada. Mismas estructuras que en ong_escenario.py; todos los nombres son inventados.
SEMILLA_AMPLIACION = 361

CANTO = "Talleres de canto"
PARTITURAS = "Instrumentos y partituras"

COORDINACION = [
    ("usuario_elena", "Elena Rojas", "elena"),
    ("usuario_marco", "Marco Quiroz", "marco"),
]

FONDOS = [
    {
        "clave": "semilleros", "nombre": "Semilleros Musicales 2026-2027", "codigo": "PRY-028",
        "donante": "donante_aurora", "moneda": "base.EUR", "monto": 75000,
        "inicio": "2026-04-01", "fin": "2027-03-31", "estado": "vigente", "ods": "ODS 4 · ODS 10",
        "convenio": "CONV-2026-012", "origen": "postulacion", "frecuencia": "semestral", "idioma": "es",
        "restricciones": "Iniciación musical en zonas rurales. No cubre obras ni compra de vehículos.",
        "rubros": [(FORMACION, 42000), (INSTRUMENTOS, 18000), (FAMILIAS, 9000), (GESTION, 6000)],
    },
    {
        "clave": "amazonia", "nombre": "Voces de la Amazonía 2026-2027", "codigo": "PRY-033",
        "donante": "donante_boreal", "moneda": "base.USD", "monto": 72000,
        "inicio": "2026-05-01", "fin": "2027-04-30", "estado": "vigente", "ods": "ODS 4 · ODS 11",
        "convenio": "CONV-2026-015", "origen": "postulacion", "frecuencia": "anual", "idioma": "en",
        "restricciones": "Coros en comunidades amazónicas. Informe anual en inglés con evidencias de cada pago.",
        "rubros": [(CANTO, 36000), (PARTITURAS, 16000), (LOGISTICA, 12000), (GESTION, 8000)],
    },
    {
        "clave": "barrios", "nombre": "Música en los Barrios 2026-2027", "codigo": "PRY-037",
        "donante": "donante_altiplano", "moneda": "base.PEN", "monto": 210000,
        "inicio": "2026-03-01", "fin": "2027-02-28", "estado": "vigente", "ods": "ODS 4 · ODS 11",
        "convenio": "CONV-2026-006", "origen": "renovacion", "frecuencia": "trimestral", "idioma": "es",
        "restricciones": "Clases gratuitas en barrios de la costa. Rendición trimestral con actas.",
        "rubros": [(FORMACION, 120000), (INSTRUMENTOS, 50000), (LOGISTICA, 25000), (GESTION, 15000)],
    },
]

CELULAS = [
    ("selva_alta", "Núcleo Selva Alta", "NUC-SAL", "San Martín", "base.pe", "usuario_elena", 95, 88, 0.52, 89.5, 5),
    ("rio_sereno", "Núcleo Río Sereno", "NUC-RSE", "Amazonas", "base.pe", "usuario_elena", 70, 64, 0.53, 87.0, 4),
    ("bosque_vivo", "Núcleo Bosque Vivo", "NUC-BVI", "Madre de Dios", "base.pe", "usuario_elena", 60, 47, 0.49, 79.5, 6),
    ("dos_rios", "Núcleo Dos Ríos", "NUC-DRI", "Huánuco", "base.pe", "usuario_elena", 85, 80, 0.50, 90.0, 4),
    ("costa_norte", "Núcleo Costa Norte", "NUC-CNO", "Lambayeque", "base.pe", "usuario_marco", 110, 103, 0.48, 91.0, 5),
    ("las_dunas", "Núcleo Las Dunas", "NUC-LDU", "Ica", "base.pe", "usuario_marco", 90, 84, 0.51, 88.5, 5),
    ("el_algarrobo", "Núcleo El Algarrobo", "NUC-EAL", "La Libertad", "base.pe", "usuario_marco", 100, 95, 0.47, 90.5, 4),
    ("bahia_azul", "Núcleo Bahía Azul", "NUC-BAZ", "Tumbes", "base.pe", "usuario_marco", 65, 59, 0.54, 86.5, 3),
    ("altos_del_sur", "Núcleo Altos del Sur", "NUC-ASU", "Tacna", "base.pe", "usuario_luis", 75, 70, 0.51, 88.0, 4),
    ("tres_cruces", "Núcleo Tres Cruces", "NUC-TCR", "Huancavelica", "base.pe", "usuario_rosa", 80, 61, 0.56, 78.0, 9),
    ("piedra_blanca", "Núcleo Piedra Blanca", "NUC-PBL", "Apurímac", "base.pe", "usuario_rosa", 70, 66, 0.50, 87.5, 4),
    ("nevado_alto", "Núcleo Nevado Alto", "NUC-NAL", "Pasco", "base.pe", "usuario_julio", 60, 52, 0.46, 85.0, 4),
    ("valle_dorado", "Núcleo Valle Dorado", "NUC-VDO", "Cochabamba", "base.bo", "usuario_ana", 85, 78, 0.55, 92.5, 3),
]

ASIGNACIONES = [
    ("amazonia", "selva_alta", 22000, "2026-05-08", "Coro juvenil y talleres de canto"),
    ("amazonia", "rio_sereno", 16000, "2026-05-08", "Coro de comunidades ribereñas"),
    ("amazonia", "bosque_vivo", 14000, "2026-05-22", "Talleres de canto y partituras"),
    ("amazonia", "dos_rios", 12000, "2026-05-22", "Coro escolar y encuentro regional"),
    ("semilleros", "valle_dorado", 18000, "2026-04-13", "Iniciación musical e instrumentos andinos"),
    ("semilleros", "tres_cruces", 15000, "2026-04-20", "Iniciación musical y reuniones con familias"),
    ("semilleros", "piedra_blanca", 14000, "2026-04-20", "Clases de cuerdas para principiantes"),
    ("semilleros", "nevado_alto", 12000, "2026-05-04", "Clases de vientos y mantenimiento"),
    ("semilleros", "dos_rios", 8000, "2026-05-28", "Flautas y clases de iniciación"),
    ("barrios", "costa_norte", 50000, "2026-03-10", "Orquesta de barrio y conciertos"),
    ("barrios", "las_dunas", 45000, "2026-03-10", "Clases gratuitas y banda juvenil"),
    ("barrios", "el_algarrobo", 45000, "2026-03-24", "Percusión, vientos y conciertos"),
    ("barrios", "bahia_azul", 28000, "2026-04-07", "Iniciación musical junto al puerto"),
    ("barrios", "altos_del_sur", 26000, "2026-04-28", "Ensamble de guitarras"),
    ("apadrina", "bahia_azul", 4000, "2026-05-06", "Guitarras para alumnos nuevos"),
    ("apadrina", "bosque_vivo", 4000, "2026-05-25", "Flautas y cuerdas de repuesto"),
]

PAGOS = [
    (None, "amazonia", "selva_alta", 8000, "2026-05-15", "justificado", "2026-05-18", "2026-06-12", "2026-06-16",
     "Talleres de canto de mayo a agosto y partituras.", None),
    (None, "amazonia", "selva_alta", 7000, "2026-12-03", "pagado", "2026-12-04", None, None, None, None),
    (None, "amazonia", "selva_alta", 7000, "2027-02-15", "programado", None, None, None, None, None),
    (None, "amazonia", "rio_sereno", 8000, "2026-05-15", "justificado", "2026-05-18", "2026-06-15", "2026-06-18",
     "Coro de comunidades: director, refrigerio y traslados por río.", None),
    (None, "amazonia", "rio_sereno", 8000, "2027-01-20", "aprobado", None, None, None, None, None),
    (None, "amazonia", "bosque_vivo", 7000, "2026-06-01", "justificado", "2026-06-02", "2026-06-30", "2026-07-03",
     "Talleres de canto de junio a septiembre para 47 alumnos.", None),
    (None, "amazonia", "bosque_vivo", 7000, "2026-11-19", "enviado", "2026-11-20", "2026-12-15", None,
     "Partituras, refrigerio y encuentro coral de noviembre.", None),
    (None, "amazonia", "dos_rios", 6000, "2026-06-01", "justificado", "2026-06-02", "2026-06-26", "2026-06-30",
     "Coro escolar: director y materiales.", None),
    (None, "amazonia", "dos_rios", 6000, "2027-02-01", "programado", None, None, None, None, None),
    (None, "semilleros", "valle_dorado", 9000, "2026-04-20", "justificado", "2026-04-21", "2026-05-15", "2026-05-19",
     "Clases de abril a agosto e instrumentos andinos.", None),
    (None, "semilleros", "valle_dorado", 9000, "2026-11-16", "enviado", "2026-11-17", "2026-12-11", None,
     "Clases de septiembre a noviembre y reunión con familias.", None),
    (None, "semilleros", "tres_cruces", 8000, "2026-05-04", "justificado", "2026-05-05", "2026-06-10", "2026-06-15",
     "Clases de iniciación musical de mayo a septiembre.", None),
    (None, "semilleros", "tres_cruces", 7000, "2026-12-09", "pagado", "2026-12-10", None, None, None, None),
    (None, "semilleros", "piedra_blanca", 7000, "2026-05-04", "justificado", "2026-05-05", "2026-06-01", "2026-06-04",
     "Compra de 10 violines de estudio y clases de mayo.", None),
    ("pago_piedra_vencido", "semilleros", "piedra_blanca", 7000, "2026-11-20", "pagado", "2026-11-23", None, None, None, None),
    (None, "semilleros", "nevado_alto", 6000, "2026-05-18", "justificado", "2026-05-19", "2026-06-15", "2026-06-18",
     "Clases de vientos de mayo a julio.", None),
    (None, "semilleros", "nevado_alto", 6000, "2026-08-20", "justificado", "2026-08-21", "2026-09-17", "2026-09-21",
     "Clases de vientos de agosto a octubre y mantenimiento.", None),
    (None, "semilleros", "dos_rios", 4000, "2026-06-15", "justificado", "2026-06-16", "2026-07-10", "2026-07-14",
     "Compra de 40 flautas y clases de iniciación.", None),
    (None, "semilleros", "dos_rios", 4000, "2027-02-10", "programado", None, None, None, None, None),
    (None, "barrios", "costa_norte", 25000, "2026-03-20", "justificado", "2026-03-23", "2026-04-20", "2026-04-23",
     "Docentes de marzo a junio e instrumentos de viento.", None),
    (None, "barrios", "costa_norte", 25000, "2026-08-03", "justificado", "2026-08-04", "2026-09-01", "2026-09-04",
     "Docentes de agosto a noviembre y dos conciertos de barrio.", None),
    (None, "barrios", "las_dunas", 20000, "2026-03-20", "justificado", "2026-03-23", "2026-04-17", "2026-04-21",
     "Clases gratuitas de marzo a julio para 84 alumnos.", None),
    (None, "barrios", "las_dunas", 15000, "2026-11-25", "enviado", "2026-11-26", "2026-12-18", None,
     "Clases de la banda juvenil y uniformes.", None),
    (None, "barrios", "las_dunas", 10000, "2027-02-05", "programado", None, None, None, None, None),
    (None, "barrios", "el_algarrobo", 20000, "2026-04-06", "justificado", "2026-04-07", "2026-05-05", "2026-05-08",
     "Instrumentos de percusión y clases de abril a julio.", None),
    (None, "barrios", "el_algarrobo", 15000, "2026-09-07", "justificado", "2026-09-08", "2026-10-06", "2026-10-09",
     "Clases de septiembre a noviembre y concierto de primavera.", None),
    (None, "barrios", "el_algarrobo", 10000, "2027-01-20", "aprobado", None, None, None, None, None),
    (None, "barrios", "bahia_azul", 14000, "2026-04-20", "justificado", "2026-04-21", "2026-05-18", "2026-05-21",
     "Clases de iniciación musical de abril a agosto.", None),
    (None, "barrios", "bahia_azul", 14000, "2026-12-14", "pagado", "2026-12-15", None, None, None, None),
    (None, "barrios", "altos_del_sur", 13000, "2026-05-11", "justificado", "2026-05-12", "2026-06-08", "2026-06-11",
     "Compra de 15 guitarras y clases de mayo a agosto.", None),
    (None, "barrios", "altos_del_sur", 13000, "2026-12-01", "observado", "2026-12-02", "2026-12-21", None,
     "Clases del ensamble de guitarras (septiembre-noviembre).",
     "Falta la lista de asistencia de noviembre."),
    (None, "apadrina", "bahia_azul", 2000, "2026-05-20", "justificado", "2026-05-21", "2026-06-15", "2026-06-17",
     "Compra de 5 guitarras.", None),
    (None, "apadrina", "bahia_azul", 2000, "2027-01-25", "programado", None, None, None, None, None),
    (None, "apadrina", "bosque_vivo", 2000, "2026-06-08", "justificado", "2026-06-09", "2026-07-03", "2026-07-06",
     "Compra de 25 flautas.", None),
    (None, "apadrina", "bosque_vivo", 2000, "2027-01-25", "programado", None, None, None, None, None),
]

ACTIVIDADES = [
    ("amazonia", "selva_alta", "Talleres de canto (mayo-agosto)", CANTO, 7000, 6800, "2026-08-31", True, "r1"),
    ("amazonia", "selva_alta", "Talleres de canto (septiembre-diciembre)", CANTO, 6000, 4500, "2026-12-31", False, "r1"),
    ("amazonia", "selva_alta", "Encuentro coral regional", LOGISTICA, 5000, 0, "2027-03-20", False, "r4"),
    ("amazonia", "rio_sereno", "Coro de comunidades ribereñas", CANTO, 7000, 5200, "2026-11-30", True, "r1"),
    ("amazonia", "rio_sereno", "Traslados por río para los ensayos", LOGISTICA, 3000, 2400, "2026-12-15", True, "r4"),
    ("amazonia", "bosque_vivo", "Talleres de canto", CANTO, 7000, 6700, "2026-10-31", True, "r1"),
    ("amazonia", "bosque_vivo", "Partituras y atriles", PARTITURAS, 4000, 3900, "2026-07-31", True, "r1"),
    ("amazonia", "bosque_vivo", "Visitas a familias de alumnos en riesgo", GESTION, 1500, 600, "2026-12-18", False, "r2"),
    ("amazonia", "dos_rios", "Coro escolar", CANTO, 6000, 5400, "2026-11-30", True, "r1"),
    ("semilleros", "valle_dorado", "Iniciación musical (abril-agosto)", FORMACION, 8000, 8000, "2026-08-31", True, "r1"),
    ("semilleros", "valle_dorado", "Instrumentos andinos", INSTRUMENTOS, 5000, 4800, "2026-05-31", True, "r1"),
    ("semilleros", "valle_dorado", "Reuniones con familias", FAMILIAS, 2500, 2100, "2026-11-30", True, "r3"),
    ("semilleros", "tres_cruces", "Iniciación musical (mayo-diciembre)", FORMACION, 9000, 7600, "2026-12-20", False, "r1"),
    ("semilleros", "tres_cruces", "Acompañamiento a alumnos en riesgo", FAMILIAS, 3000, 1400, "2026-12-31", False, "r2"),
    ("semilleros", "piedra_blanca", "10 violines de estudio", INSTRUMENTOS, 4000, 3900, "2026-05-31", True, "r1"),
    ("semilleros", "piedra_blanca", "Clases de cuerdas para principiantes", FORMACION, 8000, 6500, "2026-12-15", True, "r1"),
    ("semilleros", "nevado_alto", "Clases de vientos", FORMACION, 9000, 8800, "2026-10-31", True, "r1"),
    ("semilleros", "nevado_alto", "Mantenimiento de instrumentos", INSTRUMENTOS, 2000, 1900, "2026-10-15", True, "r1"),
    ("semilleros", "dos_rios", "40 flautas para principiantes", INSTRUMENTOS, 2500, 2400, "2026-06-30", True, "r1"),
    ("semilleros", "dos_rios", "Informes mensuales del núcleo", GESTION, 1500, 700, "2026-12-31", False, "r5"),
    ("barrios", "costa_norte", "Clases de la orquesta de barrio", FORMACION, 32000, 31000, "2026-11-30", True, "r1"),
    ("barrios", "costa_norte", "Instrumentos de viento", INSTRUMENTOS, 12000, 11800, "2026-04-30", True, "r1"),
    ("barrios", "costa_norte", "Dos conciertos de barrio", LOGISTICA, 6000, 5700, "2026-10-24", True, "r4"),
    ("barrios", "las_dunas", "Clases gratuitas de la banda juvenil", FORMACION, 28000, 24000, "2026-12-15", True, "r1"),
    ("barrios", "las_dunas", "Uniformes y traslados de la banda", LOGISTICA, 6000, 5200, "2026-11-30", True, "r4"),
    ("barrios", "las_dunas", "Reparación de instrumentos", INSTRUMENTOS, 6000, 0, "2027-02-15", False, "r1"),
    ("barrios", "el_algarrobo", "Clases de percusión y vientos", FORMACION, 27000, 22000, "2026-11-30", True, "r1"),
    ("barrios", "el_algarrobo", "Instrumentos de percusión", INSTRUMENTOS, 9000, 8700, "2026-05-15", True, "r1"),
    ("barrios", "el_algarrobo", "Concierto de primavera", LOGISTICA, 4000, 3600, "2026-10-10", True, "r4"),
    ("barrios", "bahia_azul", "Iniciación musical (abril-agosto)", FORMACION, 14000, 13500, "2026-08-31", True, "r1"),
    ("barrios", "bahia_azul", "Iniciación musical (septiembre-febrero)", FORMACION, 9000, 4000, "2027-02-15", False, "r1"),
    ("barrios", "altos_del_sur", "15 guitarras de estudio", INSTRUMENTOS, 7000, 6900, "2026-05-31", True, "r1"),
    ("barrios", "altos_del_sur", "Clases del ensamble de guitarras", FORMACION, 10000, 9400, "2026-11-30", True, "r1"),
    ("barrios", "altos_del_sur", "Informes mensuales del núcleo", GESTION, 3000, 1200, "2026-12-31", False, "r5"),
    ("apadrina", "bahia_azul", "5 guitarras para alumnos nuevos", INSTRUMENTOS, 2000, 1950, "2026-06-10", True, "r1"),
    ("apadrina", "bosque_vivo", "25 flautas", INSTRUMENTOS, 2000, 1900, "2026-06-30", True, "r1"),
]

AVANCE = {"semilleros": 0.88, "amazonia": 0.82, "barrios": 0.91}


class OngEscenario(models.AbstractModel):
    _inherit = "ong.escenario"

    @api.model
    def ampliar_nucleos(self):
        """Lleva la demo de 12 a 25 núcleos, una sola vez (lo marca un parámetro de sistema)."""
        Parametro = self.env["ir.config_parameter"]
        base = self.env.ref("ong_demo_datos.celula_rio_claro", raise_if_not_found=False)
        apadrina = self.env.ref("ong_demo_datos.fondo_apadrina", raise_if_not_found=False)
        if Parametro.get_param("ong_demo_datos.ampliacion") or not base or not apadrina:
            return
        self = self.with_context(tracking_disable=True, mail_create_nolog=True, mail_notrack=True)
        usuarios = self._coordinacion(COORDINACION)
        for clave in {datos[5] for datos in CELULAS} - set(usuarios):
            usuarios[clave] = self._ref(clave)
        donantes = {datos["donante"]: self._ref(datos["donante"]) for datos in FONDOS}
        celulas = self._celulas(usuarios, CELULAS)
        fondos, partidas = self._fondos(donantes, FONDOS)
        # Dos núcleos nuevos reciben además de la campaña «Apadrina un Instrumento», que ya existía.
        fondos["apadrina"] = apadrina
        partidas[("apadrina", INSTRUMENTOS)] = apadrina.partida_ids.filtered(lambda p: p.name == INSTRUMENTOS)[:1]
        asignaciones = self._asignaciones(fondos, celulas, ASIGNACIONES)
        self._pagos(asignaciones, PAGOS)
        self._actividades(asignaciones, partidas, celulas, ACTIVIDADES)
        self._beneficiarios(celulas, CELULAS, SEMILLA_AMPLIACION)
        self._indicadores(fondos, CELULAS, ASIGNACIONES, AVANCE)
        # Lo pendiente de recalcular se guarda aquí, con el historial desactivado (ver completar_proyectos).
        self.env.flush_all()
        Parametro.set_param("ong_demo_datos.ampliacion", "25")
