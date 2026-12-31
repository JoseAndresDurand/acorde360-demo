import logging
import random
from datetime import date, timedelta

from markupsafe import Markup

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

# Escenario ficticio de Odoo-Simulador: una ONG genérica de formación musical para niñas, niños y jóvenes,
# con núcleos en varias regiones. Todos los nombres (personas, núcleos, financiadores) son inventados;
# los beneficiarios son solo conteos anónimos (código, núcleo, sexo, rango de edad). Lo genera este
# código y no cientos de registros XML: así es determinista (semilla fija), legible y fácil de ajustar.
SEMILLA = 360
VERSION = "3"

# (clave, nombre, país, tipo de financiador)
DONANTES = [
    ("donante_boreal", "Agencia Boreal de Cooperación", "base.no", "cooperacion"),
    ("donante_aurora", "Fundación Aurora del Sur", "base.es", "fundacion"),
    ("donante_meridien", "Fonds Méridien pour l'Enfance", "base.fr", "fundacion"),
    ("donante_kallpa", "Fondo Comunitario Kallpa", "base.pe", "fundacion"),
    ("donante_altiplano", "Cementos del Altiplano S.A.", "base.pe", "empresa"),
    ("donante_municipio", "Municipalidad Provincial de Valle Alto", "base.pe", "gobierno"),
    ("donante_amigos", "Círculo de Amigos de la Música", "base.pe", "personas"),
]

# Rubros genéricos: sirven para cualquier programa de formación musical.
FORMACION = "Formación musical (docentes y clases)"
INSTRUMENTOS = "Instrumentos y materiales"
FAMILIAS = "Bienestar y familias"
LOGISTICA = "Logística y conciertos"
GESTION = "Gestión y monitoreo"

FONDOS = [
    {
        "clave": "orquestas", "nombre": "Orquestas Escolares Andinas 2026-2027", "codigo": "PRY-024",
        "donante": "donante_boreal", "moneda": "base.USD", "monto": 100000,
        "inicio": "2026-03-01", "fin": "2027-02-28", "estado": "vigente", "ods": "ODS 4 · ODS 10",
        "convenio": "CONV-2026-003", "origen": "renovacion", "frecuencia": "semestral", "idioma": "en",
        "restricciones": "Solo para formación musical, instrumentos, bienestar de las familias y gestión. "
                         "Informe semestral en inglés con evidencias de cada pago.",
        "rubros": [(FORMACION, 40000), (INSTRUMENTOS, 30000), (FAMILIAS, 15000), (LOGISTICA, 8000), (GESTION, 7000)],
    },
    {
        "clave": "coros", "nombre": "Coros que Suenan 2026", "codigo": "PRY-031",
        "donante": "donante_meridien", "moneda": "base.EUR", "monto": 60000,
        "inicio": "2026-01-01", "fin": "2026-12-31", "estado": "vigente", "ods": "ODS 4 · ODS 5",
        "convenio": "CONV-2025-014", "origen": "postulacion", "frecuencia": "anual", "idioma": "fr",
        "restricciones": "Al menos la mitad de las plazas y de las becas para niñas. Informe final en francés.",
        "rubros": [("Instrumentos y partituras", 20000), ("Talleres de canto", 18000), ("Becas para niñas", 15000),
                   (GESTION, 7000)],
    },
    {
        "clave": "crecer", "nombre": "Música para Crecer 2026-2027", "codigo": "PRY-018",
        "donante": "donante_kallpa", "moneda": "base.PEN", "monto": 180000,
        "inicio": "2026-04-01", "fin": "2027-03-31", "estado": "vigente", "ods": "ODS 3 · ODS 4",
        "convenio": "CONV-2026-009", "origen": "solicitud", "frecuencia": "trimestral", "idioma": "es",
        "restricciones": "Clases de iniciación musical y escuela de familias. Rendición trimestral con actas.",
        "rubros": [(FORMACION, 110000), (INSTRUMENTOS, 40000), (FAMILIAS, 20000), (GESTION, 10000)],
    },
    {
        "clave": "ensamble", "nombre": "Ensamble Juvenil del Altiplano", "codigo": "PRY-027",
        "donante": "donante_altiplano", "moneda": "base.PEN", "monto": 120000,
        "inicio": "2026-04-01", "fin": "2027-03-31", "estado": "vigente", "ods": "ODS 4 · ODS 8",
        "convenio": "CONV-2026-011", "origen": "solicitud", "frecuencia": "anual", "idioma": "es",
        "restricciones": "Convenio de responsabilidad social: ensambles juveniles de vientos, percusión y cuerdas.",
        "rubros": [(FORMACION, 70000), (INSTRUMENTOS, 30000), (LOGISTICA, 12000), (GESTION, 8000)],
    },
    {
        "clave": "temporada", "nombre": "Temporada de Conciertos Barriales", "codigo": "PRY-035",
        "donante": "donante_municipio", "moneda": "base.PEN", "monto": 64000,
        "inicio": "2026-05-01", "fin": "2027-04-30", "estado": "vigente", "ods": "ODS 11",
        "convenio": "CONV-2026-017", "origen": "postulacion", "frecuencia": "semestral", "idioma": "es",
        "restricciones": "Conciertos gratuitos en espacios públicos del distrito. Informe semestral con fotos.",
        "rubros": [(LOGISTICA, 44000), (FORMACION, 14000), (GESTION, 6000)],
    },
    {
        "clave": "apadrina", "nombre": "Apadrina un Instrumento", "codigo": "CAM-001",
        "donante": "donante_amigos", "moneda": "base.PEN", "monto": 30000,
        "inicio": "2026-01-01", "fin": "2026-12-31", "estado": "vigente", "ods": "ODS 4",
        "convenio": False, "origen": "campana", "frecuencia": "anual", "idioma": "es",
        "restringido": False,
        "restricciones": "Campaña de donaciones individuales: la ONG decide en qué instrumentos se usa.",
        "rubros": [(INSTRUMENTOS, 30000)],
    },
    {
        "clave": "instrumentos", "nombre": "Instrumentos para Todos 2027", "codigo": "PRY-040",
        "donante": "donante_aurora", "moneda": "base.EUR", "monto": 45000,
        "inicio": "2027-01-01", "fin": "2027-12-31", "estado": "borrador", "ods": "ODS 4",
        "convenio": False, "origen": "postulacion", "frecuencia": "anual", "idioma": "es",
        "restricciones": "Compra y mantenimiento de instrumentos. No cubre sueldos.",
        "rubros": [],
    },
    {
        "clave": "coro_2025", "nombre": "Coro Comunitario 2025", "codigo": "PRY-012",
        "donante": "donante_aurora", "moneda": "base.EUR", "monto": 20000,
        "inicio": "2025-01-01", "fin": "2025-12-31", "estado": "cerrado", "ods": "ODS 4 · ODS 11",
        "convenio": "CONV-2024-021", "origen": "postulacion", "frecuencia": "anual", "idioma": "es",
        "restricciones": "Coros comunitarios y concierto de fin de año.",
        "rubros": [("Coros y ensambles", 12000), ("Conciertos comunitarios", 8000)],
    },
]

# Coordinación de núcleos que no aparece en el selector «Ver como».
COORDINACION = [
    ("usuario_rosa", "Rosa Condori", "rosa"),
    ("usuario_julio", "Julio Vargas", "julio"),
    ("usuario_ana", "Ana Mamani", "ana"),
    ("usuario_luis", "Luis Ccori", "luis"),
]

# (clave, nombre, código, región, país, coordinación, meta, alcanzados, % niñas, % asistencia, en riesgo)
CELULAS = [
    ("rio_claro", "Núcleo Río Claro", "NUC-RCL", "Cusco", "base.pe", "usuario_francisco", 120, 114, 0.55, 91.5, 4),
    ("valle_alto", "Núcleo Valle Alto", "NUC-VAL", "Ayacucho", "base.pe", "usuario_rosa", 105, 99, 0.48, 88.0, 6),
    ("las_lomas", "Núcleo Las Lomas", "NUC-LLO", "Piura", "base.pe", "usuario_rosa", 90, 66, 0.50, 76.5, 11),
    ("pampa_verde", "Núcleo Pampa Verde", "NUC-PVE", "Puno", "base.pe", "usuario_julio", 96, 90, 0.53, 89.0, 5),
    ("cerro_blanco", "Núcleo Cerro Blanco", "NUC-CBL", "Cajamarca", "base.pe", "usuario_julio", 84, 81, 0.44, 90.5, 3),
    ("laguna_azul", "Núcleo Laguna Azul", "NUC-LAZ", "Loreto", "base.pe", "usuario_ana", 75, 42, 0.43, 72.0, 9),
    ("lago_sagrado", "Núcleo Lago Sagrado", "NUC-LSA", "La Paz", "base.bo", "usuario_ana", 72, 60, 0.60, 93.0, 2),
    ("puerto_esperanza", "Núcleo Puerto Esperanza", "NUC-PES", "Ucayali", "base.pe", "usuario_luis", 80, 71, 0.52, 84.0, 7),
    ("altamar", "Núcleo Altamar", "NUC-ALT", "Arequipa", "base.pe", "usuario_luis", 110, 104, 0.51, 92.0, 3),
    ("cuatro_vientos", "Núcleo Cuatro Vientos", "NUC-CVI", "Lima", "base.pe", "usuario_luis", 130, 122, 0.49, 87.5, 8),
    ("mirador", "Núcleo Mirador", "NUC-MIR", "Áncash", "base.pe", "usuario_rosa", 70, 63, 0.47, 86.0, 4),
    ("pampa_florida", "Núcleo Pampa Florida", "NUC-PFL", "Junín", "base.pe", "usuario_julio", 65, 58, 0.55, 90.0, 2),
]

# (proyecto, núcleo, monto, fecha, concepto)
ASIGNACIONES = [
    ("orquestas", "rio_claro", 35000, "2026-03-15", "Orquesta infantil y escuela de familias, año 2026"),
    ("orquestas", "valle_alto", 30000, "2026-03-15", "Docentes, atriles y acompañamiento, año 2026"),
    ("orquestas", "las_lomas", 20000, "2026-04-01", "Instrumentos de percusión y reuniones con familias"),
    ("coros", "rio_claro", 12000, "2026-01-20", "Coro de niñas y becas"),
    ("coros", "pampa_verde", 18000, "2026-01-20", "Coro bilingüe y becas para niñas"),
    ("coros", "lago_sagrado", 20000, "2026-01-20", "Instrumentos andinos y talleres de canto"),
    ("crecer", "cerro_blanco", 60000, "2026-04-05", "Iniciación musical y reparación de instrumentos"),
    ("crecer", "laguna_azul", 50000, "2026-04-05", "Clases e instrumentos para el ensamble"),
    ("crecer", "pampa_verde", 40000, "2026-04-05", "Clases de iniciación musical"),
    ("crecer", "puerto_esperanza", 20000, "2026-05-20", "Iniciación musical para el núcleo nuevo"),
    ("ensamble", "cuatro_vientos", 50000, "2026-04-10", "Ensamble de vientos y percusión"),
    ("ensamble", "altamar", 40000, "2026-04-10", "Ensamble de cuerdas"),
    ("temporada", "cuatro_vientos", 24000, "2026-05-15", "Conciertos barriales y temporada de Navidad"),
    ("temporada", "mirador", 20000, "2026-05-15", "Conciertos en la plaza y ensayos generales"),
    ("apadrina", "puerto_esperanza", 12000, "2026-02-01", "Violines y violonchelos para alumnos nuevos"),
    ("apadrina", "pampa_florida", 10000, "2026-02-01", "Mantenimiento de instrumentos"),
    ("coro_2025", "valle_alto", 10000, "2025-02-01", "Coro comunitario"),
    ("coro_2025", "las_lomas", 10000, "2025-02-01", "Concierto de fin de año"),
]

# (clave o None, proyecto, núcleo, monto, programado, estado, pagado, enviado, justificado, texto, observación)
PAGOS = [
    ("pago_rio_claro_1", "orquestas", "rio_claro", 15000, "2026-04-01", "justificado", "2026-04-02", "2026-04-25", "2026-04-28",
     "Honorarios de 3 docentes de cuerdas (abril-junio) y compra de partituras.", None),
    ("pago_rio_claro_2", "orquestas", "rio_claro", 10000, "2026-10-01", "pagado", "2026-10-02", None, None, None, None),
    (None, "orquestas", "rio_claro", 10000, "2027-01-15", "programado", None, None, None, None, None),
    (None, "orquestas", "valle_alto", 10000, "2026-04-01", "justificado", "2026-04-02", "2026-04-28", "2026-05-02",
     "Capacitación de docentes en dirección de orquesta y compra de atriles.", None),
    ("pago_valle_alto_enviado", "orquestas", "valle_alto", 10000, "2026-11-10", "enviado", "2026-11-11", "2026-12-09", None,
     "Refrigerio de los ensayos de noviembre y registro de asistencia de 99 alumnos.", None),
    (None, "orquestas", "valle_alto", 10000, "2027-02-01", "programado", None, None, None, None, None),
    ("pago_las_lomas_1", "orquestas", "las_lomas", 10000, "2026-12-01", "pagado", "2026-12-02", None, None, None, None),
    (None, "orquestas", "las_lomas", 10000, "2027-03-01", "programado", None, None, None, None, None),
    (None, "coros", "rio_claro", 6000, "2026-02-01", "justificado", "2026-02-02", "2026-02-27", "2026-03-03",
     "Coro de niñas: partituras, cuadernos de solfeo y refrigerio.", None),
    (None, "coros", "rio_claro", 6000, "2027-01-05", "aprobado", None, None, None, None, None),
    (None, "coros", "pampa_verde", 9000, "2026-02-01", "justificado", "2026-02-03", "2026-03-01", "2026-03-04",
     "Compra de un teclado y 40 atriles para el coro.", None),
    ("pago_pampa_observado", "coros", "pampa_verde", 9000, "2026-11-19", "observado", "2026-11-20", "2026-12-05", None,
     "Talleres de canto en quechua y aimara (octubre-noviembre).",
     "Falta la boleta del traslado del coro a las comunidades de Huancané."),
    (None, "coros", "lago_sagrado", 10000, "2026-03-01", "justificado", "2026-03-02", "2026-03-30", "2026-04-02",
     "Instrumentos andinos y partituras para 4 escuelas.", None),
    (None, "coros", "lago_sagrado", 10000, "2026-11-01", "enviado", "2026-11-02", "2026-11-28", None,
     "Talleres de canto bilingüe y becas para 12 niñas.", None),
    (None, "crecer", "cerro_blanco", 20000, "2026-04-15", "justificado", "2026-04-16", "2026-05-10", "2026-05-12",
     "Clases de iniciación musical de abril a julio para 81 alumnos.", None),
    (None, "crecer", "cerro_blanco", 20000, "2026-08-15", "justificado", "2026-08-16", "2026-09-12", "2026-09-15",
     "Reparación de instrumentos y clases de agosto.", None),
    (None, "crecer", "cerro_blanco", 20000, "2027-01-15", "aprobado", None, None, None, None, None),
    (None, "crecer", "laguna_azul", 25000, "2026-05-01", "justificado", "2026-05-02", "2026-05-30", "2026-06-03",
     "Clases de mayo y taller con madres y padres.", None),
    ("pago_laguna_vencido", "crecer", "laguna_azul", 25000, "2026-11-15", "pagado", "2026-11-16", None, None, None, None),
    (None, "crecer", "pampa_verde", 20000, "2026-05-01", "justificado", "2026-05-02", "2026-06-01", "2026-06-04",
     "Clases de iniciación musical de mayo a septiembre.", None),
    (None, "crecer", "pampa_verde", 20000, "2027-02-01", "programado", None, None, None, None, None),
    (None, "crecer", "puerto_esperanza", 10000, "2026-06-01", "justificado", "2026-06-02", "2026-06-28", "2026-07-01",
     "Docentes de iniciación musical de junio a septiembre.", None),
    (None, "crecer", "puerto_esperanza", 10000, "2027-01-10", "programado", None, None, None, None, None),
    (None, "ensamble", "cuatro_vientos", 25000, "2026-05-01", "justificado", "2026-05-02", "2026-05-30", "2026-06-03",
     "Clases de vientos y percusión de mayo a julio para 60 alumnos.", None),
    (None, "ensamble", "cuatro_vientos", 25000, "2026-11-01", "enviado", "2026-11-02", "2026-12-01", None,
     "Clases de agosto a octubre y mantenimiento de instrumentos.", None),
    (None, "ensamble", "altamar", 20000, "2026-05-01", "justificado", "2026-05-02", "2026-05-29", "2026-06-02",
     "Docentes de cuerdas y compra de 20 atriles.", None),
    (None, "ensamble", "altamar", 20000, "2027-01-15", "aprobado", None, None, None, None, None),
    (None, "temporada", "cuatro_vientos", 12000, "2026-06-01", "justificado", "2026-06-02", "2026-07-01", "2026-07-03",
     "Tres conciertos barriales: sonido, escenario y traslado de instrumentos.", None),
    (None, "temporada", "cuatro_vientos", 12000, "2027-02-01", "programado", None, None, None, None, None),
    (None, "temporada", "mirador", 10000, "2026-06-01", "justificado", "2026-06-02", "2026-07-15", "2026-07-17",
     "Concierto de medio año y presentaciones en la plaza.", None),
    (None, "temporada", "mirador", 10000, "2026-12-10", "pagado", "2026-12-11", None, None, None, None),
    (None, "apadrina", "puerto_esperanza", 6000, "2026-03-01", "justificado", "2026-03-02", "2026-03-30", "2026-04-01",
     "Compra de 8 violines y 2 violonchelos para alumnos nuevos.", None),
    (None, "apadrina", "puerto_esperanza", 6000, "2027-01-08", "aprobado", None, None, None, None, None),
    (None, "apadrina", "pampa_florida", 5000, "2026-03-01", "justificado", "2026-03-02", "2026-04-28", "2026-04-30",
     "Mantenimiento de instrumentos y cuerdas de repuesto.", None),
    (None, "apadrina", "pampa_florida", 5000, "2027-01-20", "programado", None, None, None, None, None),
    (None, "coro_2025", "valle_alto", 10000, "2025-03-01", "justificado", "2025-03-02", "2025-03-28", "2025-04-01",
     "Coro comunitario: atriles y 60 partituras.", None),
    (None, "coro_2025", "las_lomas", 10000, "2025-03-01", "justificado", "2025-03-02", "2025-03-30", "2025-04-03",
     "Ensayos y concierto de fin de año con 22 coristas.", None),
]

# (proyecto, núcleo, actividad, rubro, presupuestado, ejecutado, fecha, hecha, resultado del marco lógico)
ACTIVIDADES = [
    ("orquestas", "rio_claro", "Clases de cuerdas (abril-julio)", FORMACION, 12000, 12000, "2026-07-31", True, "r1"),
    ("orquestas", "rio_claro", "Partituras y cuerdas de repuesto", INSTRUMENTOS, 6000, 5800, "2026-04-30", True, "r1"),
    ("orquestas", "rio_claro", "Escuela de familias (segundo semestre)", FAMILIAS, 5000, 3200, "2026-12-20", False, "r3"),
    ("orquestas", "rio_claro", "Clases de cuerdas (agosto-diciembre)", FORMACION, 9000, 4000, "2026-12-31", False, "r1"),
    ("orquestas", "rio_claro", "Traslado de instrumentos a comunidades altas", LOGISTICA, 3000, 0, "2027-01-31", False, "r4"),
    ("orquestas", "valle_alto", "Capacitación de docentes en dirección de orquesta", FORMACION, 8000, 8000, "2026-05-30", True, "r1"),
    ("orquestas", "valle_alto", "Acompañamiento socioemocional (primer semestre)", FAMILIAS, 6000, 6000, "2026-07-15", True, "r2"),
    ("orquestas", "valle_alto", "Atriles y métodos de iniciación", INSTRUMENTOS, 5000, 4500, "2026-04-20", True, "r1"),
    ("orquestas", "valle_alto", "Informes mensuales del núcleo", GESTION, 2000, 800, "2026-11-30", False, "r5"),
    ("orquestas", "las_lomas", "Instrumentos de percusión", INSTRUMENTOS, 7000, 6500, "2026-12-15", True, "r1"),
    ("orquestas", "las_lomas", "Reunión con madres y padres", FAMILIAS, 1500, 0, "2026-12-10", False, "r3"),
    ("orquestas", "las_lomas", "Instrumentos para alumnos nuevos 2027", INSTRUMENTOS, 8000, 0, "2027-03-01", False, "r1"),
    ("coros", "rio_claro", "Coro de niñas", "Talleres de canto", 4000, 3800, "2026-06-30", True, "r1"),
    ("coros", "rio_claro", "Becas para 10 niñas", "Becas para niñas", 5000, 2000, "2026-12-31", False, "r2"),
    ("coros", "pampa_verde", "Teclado y atriles para el coro", "Instrumentos y partituras", 8000, 8000, "2026-05-31", True, "r1"),
    ("coros", "pampa_verde", "Talleres de canto en quechua y aimara", "Talleres de canto", 6000, 5500, "2026-10-31", True, "r4"),
    ("coros", "pampa_verde", "Becas para niñas", "Becas para niñas", 4000, 3000, "2026-12-31", False, "r2"),
    ("coros", "lago_sagrado", "Instrumentos andinos para 4 escuelas", "Instrumentos y partituras", 9000, 9000, "2026-06-30", True, "r1"),
    ("coros", "lago_sagrado", "Talleres de canto bilingüe", "Talleres de canto", 6000, 6000, "2026-09-30", True, "r1"),
    ("coros", "lago_sagrado", "Becas para 12 niñas", "Becas para niñas", 5000, 4200, "2026-11-30", True, "r2"),
    ("crecer", "cerro_blanco", "Iniciación musical (abril-julio)", FORMACION, 20000, 20000, "2026-07-31", True, "r1"),
    ("crecer", "cerro_blanco", "Iniciación musical (agosto-diciembre)", FORMACION, 20000, 5000, "2026-12-20", False, "r1"),
    ("crecer", "cerro_blanco", "Reparación de instrumentos", INSTRUMENTOS, 15000, 14500, "2026-06-30", True, "r1"),
    ("crecer", "cerro_blanco", "Escuela de familias", FAMILIAS, 5000, 0, "2027-01-30", False, "r3"),
    ("crecer", "laguna_azul", "Clases de mayo a octubre", FORMACION, 25000, 24000, "2026-10-31", True, "r1"),
    ("crecer", "laguna_azul", "Instrumentos para el ensamble", INSTRUMENTOS, 15000, 9000, "2026-11-30", False, "r1"),
    ("crecer", "laguna_azul", "Taller con madres y padres", FAMILIAS, 5000, 5000, "2026-08-15", True, "r3"),
    ("crecer", "pampa_verde", "Clases de mayo a septiembre", FORMACION, 18000, 17500, "2026-09-30", True, "r1"),
    ("crecer", "pampa_verde", "Informes mensuales del núcleo", GESTION, 4000, 1200, "2026-12-31", False, "r5"),
    ("crecer", "puerto_esperanza", "Iniciación musical (junio-septiembre)", FORMACION, 10000, 9500, "2026-09-30", True, "r1"),
    ("ensamble", "cuatro_vientos", "Clases de vientos y percusión", FORMACION, 30000, 26000, "2026-11-30", True, "r1"),
    ("ensamble", "cuatro_vientos", "Concierto de medio año", LOGISTICA, 6000, 6000, "2026-07-20", True, "r4"),
    ("ensamble", "cuatro_vientos", "Mantenimiento de instrumentos", INSTRUMENTOS, 8000, 3000, "2026-12-31", False, "r1"),
    ("ensamble", "altamar", "Clases de cuerdas", FORMACION, 25000, 22000, "2026-11-30", True, "r1"),
    ("ensamble", "altamar", "Atriles para el ensamble", INSTRUMENTOS, 5000, 5000, "2026-06-15", True, "r1"),
    ("ensamble", "altamar", "Informes mensuales del núcleo", GESTION, 3000, 2500, "2026-12-31", False, "r5"),
    ("temporada", "cuatro_vientos", "Tres conciertos barriales", LOGISTICA, 15000, 12000, "2026-10-31", True, "r4"),
    ("temporada", "cuatro_vientos", "Temporada de Navidad", LOGISTICA, 8000, 0, "2026-12-23", False, "r4"),
    ("temporada", "mirador", "Concierto de medio año en la plaza", LOGISTICA, 10000, 9800, "2026-07-10", True, "r4"),
    ("temporada", "mirador", "Ensayos generales", FORMACION, 6000, 4000, "2026-12-15", False, "r1"),
    ("apadrina", "puerto_esperanza", "8 violines y 2 violonchelos", INSTRUMENTOS, 6000, 6000, "2026-03-30", True, "r1"),
    ("apadrina", "pampa_florida", "Mantenimiento y cuerdas de repuesto", INSTRUMENTOS, 5000, 5000, "2026-04-30", True, "r1"),
    ("coro_2025", "valle_alto", "Coro comunitario", "Coros y ensambles", 10000, 10000, "2025-09-30", True, "r1"),
    ("coro_2025", "las_lomas", "Concierto de fin de año 2025", "Conciertos comunitarios", 8000, 8000, "2025-10-31", True, "r4"),
]

# Marco lógico de cada proyecto: la meta se calcula con los alumnos de sus núcleos y el logro con un
# avance propio de cada proyecto (así no todos se ven iguales). (resultado, indicador, meta, fuente, ajuste)
INDICADORES = [
    ("r1", "Horas de formación musical dictadas", lambda alumnos, nucleos: alumnos * 12,
     "Registro de asistencia de clases", 1.0),
    ("r1", "Alumnos con asistencia de 80 % o más", lambda alumnos, nucleos: round(alumnos * 0.8),
     "Registro de asistencia", 0.95),
    ("r2", "Alumnos con acompañamiento socioemocional", lambda alumnos, nucleos: round(alumnos * 0.35),
     "Ficha anónima de seguimiento", 1.02),
    ("r3", "Familias que asistieron al menos a una reunión", lambda alumnos, nucleos: round(alumnos * 0.6),
     "Registro de familias (cada familia se cuenta una vez)", 0.85),
    ("r4", "Conciertos y presentaciones", lambda alumnos, nucleos: nucleos * 6,
     "Registro de actividades y fotos", 1.1),
    ("r5", "Informes mensuales del núcleo validados a tiempo", lambda alumnos, nucleos: nucleos * 10,
     "Monitoreo mensual", 0.97),
]
AVANCE = {"orquestas": 0.86, "coros": 0.93, "crecer": 0.78, "ensamble": 0.9, "temporada": 0.95, "coro_2025": 1.05}

# Quién responde por cada proyecto ante el financiador, qué cambia si funciona y qué informes ya se enviaron
# (en orden). El calendario se arma solo, con la vigencia y la frecuencia del convenio.
GESTION_PROYECTOS = {
    "orquestas": ("usuario_lucia", "Que 279 niñas, niños y jóvenes de tres núcleos andinos aprendan música en una "
                  "orquesta estable, con familias que acompañan el proceso.", ["2026-09-10"]),
    "coros": ("usuario_mariana", "Que más niñas de comunidades bilingües canten, permanezcan en la escuela y "
              "accedan a una beca.", []),
    "crecer": ("usuario_mariana", "Que niñas y niños de cuatro núcleos inicien su formación musical con docentes "
               "estables durante todo el año escolar.", ["2026-07-14", "2026-10-13"]),
    "ensamble": ("usuario_lucia", "Que jóvenes de dos núcleos formen ensambles de vientos, percusión y cuerdas, y "
                 "toquen en público al menos cuatro veces al año.", []),
    "temporada": ("usuario_mariana", "Que los barrios tengan conciertos gratuitos en sus plazas, tocados por los "
                  "alumnos de la zona.", ["2026-11-12"]),
    "apadrina": ("usuario_lucia", "Que cada alumno nuevo tenga un instrumento en buen estado desde el primer mes.", []),
    "instrumentos": ("usuario_lucia", "Renovar los instrumentos de los núcleos y asegurar un año de mantenimiento.", []),
    "coro_2025": ("usuario_mariana", "Que dos comunidades cuenten con un coro abierto y un concierto de fin de año.",
                  ["2026-01-12"]),
    # Proyectos de ong_escenario_ampliacion.py.
    "semilleros": ("usuario_mariana", "Que niñas y niños de cinco núcleos rurales tengan su primer año de música con "
                   "docentes e instrumentos propios.", ["2026-10-12"]),
    "amazonia": ("usuario_lucia", "Que cuatro núcleos amazónicos formen coros estables que canten en sus propias "
                 "comunidades.", []),
    "barrios": ("usuario_mariana", "Que cinco barrios tengan clases de música gratuitas todo el año y un concierto "
                "abierto por semestre.", ["2026-06-12", "2026-09-14", "2026-12-11"]),
}
# Plazos que el financiador fijó distintos a los 15 días habituales: (proyecto, número de informe) → fecha.
PLAZOS_INFORME = {("coros", 1): "2027-01-05", ("crecer", 3): "2027-01-10"}
# Pagos aprobados que en la primera versión del escenario quedaban en el pasado: (proyecto, núcleo) → (antes, ahora).
PAGOS_REPROGRAMADOS = {
    ("coros", "rio_claro"): ("2026-12-20", "2027-01-05"),
    ("apadrina", "puerto_esperanza"): ("2026-12-28", "2027-01-08"),
}
# Los pagos de enero ya se aprobaron: nunca con una fecha posterior a esta.
ULTIMA_APROBACION = "2026-12-18"

# Tipos de cambio ficticios, por cada sol (moneda de la empresa): 1 USD = 3,70 S/ y 1 EUR = 4,08 S/.
TASAS = {"base.USD": 0.27, "base.EUR": 0.245}


def _fecha(texto):
    return fields.Date.to_date(texto) if texto else False


class OngEscenario(models.AbstractModel):
    _name = "ong.escenario"
    _description = "Escenario de demostración"

    @api.model
    def renombrar_financiador_amigos(self):
        """Las bases creadas antes del cambio de marca conservan el nombre anterior: se corrige al actualizar."""
        socio = self.env.ref("ong_demo_datos.donante_amigos", raise_if_not_found=False)
        if socio and "Acorde360" in socio.name:
            socio.name = "Círculo de Amigos de la Música"

    @api.model
    def completar_proyectos(self):
        """Responsable, objetivo y calendario de informes de cada proyecto, también en bases ya creadas.

        Corre en cada actualización y solo completa lo vacío: no pisa lo que alguien haya editado.
        """
        self = self.with_context(tracking_disable=True, mail_create_nolog=True, mail_notrack=True)
        for clave, (responsable, objetivo, enviados) in GESTION_PROYECTOS.items():
            fondo = self.env.ref(f"ong_demo_datos.fondo_{clave}", raise_if_not_found=False)
            if not fondo:
                continue
            if not fondo.responsable_id:
                fondo.responsable_id = self._ref(responsable)
            if not fondo.objetivo:
                fondo.objetivo = objetivo
            if fondo.estado == "borrador" or fondo.informe_ids:
                continue
            informes = fondo._crear_calendario_informes()
            for numero, informe in enumerate(informes, start=1):
                if (clave, numero) in PLAZOS_INFORME:
                    informe.fecha_limite = PLAZOS_INFORME[(clave, numero)]
                if numero <= len(enviados):
                    informe.fecha_envio = enviados[numero - 1]
        # «Próximo informe» se recalcula al guardar: se guarda aquí, con el historial desactivado. Si no,
        # quedaría para después y aparecería en el historial un cambio a nombre de OdooBot.
        self.env.flush_all()

    @api.model
    def corregir_fechas_de_pagos(self):
        """Bases ya creadas: pagos aprobados que quedaron en el pasado o con una aprobación futura."""
        self = self.with_context(tracking_disable=True, mail_notrack=True)
        Pago = self.env["ong.pago"]
        for (fondo, celula), (antes, ahora) in PAGOS_REPROGRAMADOS.items():
            asignacion = self.env.ref(f"ong_demo_datos.asignacion_{fondo}_{celula}", raise_if_not_found=False)
            if asignacion:
                Pago.search([
                    ("asignacion_id", "=", asignacion.id), ("estado", "=", "aprobado"), ("fecha_programada", "=", antes),
                ]).write({"fecha_programada": ahora})
        Pago.search([
            ("estado", "=", "aprobado"), ("fecha_aprobacion", ">", fields.Date.context_today(self)),
        ]).write({"fecha_aprobacion": ULTIMA_APROBACION})

    @api.model
    def cargar(self):
        """Carga el escenario una sola vez (lo marca un parámetro de sistema). Sin historial
        automático (tracking_disable): el chatter no se llena de «creado por OdooBot»."""
        Parametro = self.env["ir.config_parameter"].sudo()
        cargado = Parametro.get_param("ong_demo_datos.escenario")
        if cargado == VERSION:
            return
        if cargado or self.env.ref("ong_demo_datos.celula_rio_claro", raise_if_not_found=False):
            # Base creada con un escenario anterior: no se mezclan. Hay que crear una base nueva.
            _logger.warning(
                "La base tiene el escenario %s de la demo y el código trae el %s: crea una base nueva.",
                cargado or "1", VERSION,
            )
            return
        self = self.with_context(tracking_disable=True, mail_create_nolog=True, mail_notrack=True)
        self._empresa_y_monedas()
        coordinacion = self._coordinacion(COORDINACION)
        donantes = self._donantes()
        celulas = self._celulas(coordinacion, CELULAS)
        fondos, partidas = self._fondos(donantes, FONDOS)
        asignaciones = self._asignaciones(fondos, celulas, ASIGNACIONES)
        self._pagos(asignaciones, PAGOS)
        self._actividades(asignaciones, partidas, celulas, ACTIVIDADES)
        self._beneficiarios(celulas, CELULAS, SEMILLA)
        self._indicadores(fondos, CELULAS, ASIGNACIONES, AVANCE)
        for datos in FONDOS:
            if datos["estado"] == "cerrado":
                fondos[datos["clave"]].write({"estado": "cerrado"})
        Parametro.set_param("ong_demo_datos.escenario", VERSION)

    # --- Ayudas -------------------------------------------------------------------------

    def _xmlid(self, registro, nombre):
        # noupdate: al actualizar el módulo, Odoo no borra estos registros creados por código.
        self.env["ir.model.data"].create({
            "module": "ong_demo_datos", "name": nombre, "model": registro._name,
            "res_id": registro.id, "noupdate": True,
        })
        return registro

    def _ref(self, nombre):
        return self.env.ref(f"ong_demo_datos.{nombre}")

    # --- Partes del escenario -----------------------------------------------------------

    def _empresa_y_monedas(self):
        empresa = self.env.ref("base.main_company")
        soles = self.env.ref("base.PEN")
        (soles | self.env.ref("base.USD") | self.env.ref("base.EUR")).write({"active": True})
        empresa.write({"currency_id": soles.id, "country_id": self.env.ref("base.pe").id})
        Tasa = self.env["res.currency.rate"]
        for xmlid, tasa in TASAS.items():
            moneda = self.env.ref(xmlid)
            if not Tasa.search_count([("currency_id", "=", moneda.id), ("company_id", "=", empresa.id)]):
                Tasa.create({"currency_id": moneda.id, "company_id": empresa.id, "name": "2025-01-01", "rate": tasa})

    def _coordinacion(self, datos):
        grupos = [self.env.ref("base.group_user").id, self.env.ref("ong_fondos.group_ong_coordinador_celula").id,
                  self.env.ref("project.group_project_user").id]
        usuarios = {
            "usuario_francisco": self._ref("usuario_francisco"),
            "usuario_mariana": self._ref("usuario_mariana"),
            "usuario_lucia": self._ref("usuario_lucia"),
        }
        for clave, nombre, login in datos:
            usuario = self.env["res.users"].create({
                "name": nombre, "login": login, "tz": "America/Lima",
                "group_ids": [fields.Command.set(grupos)],
            })
            usuarios[clave] = self._xmlid(usuario, clave)
        return usuarios

    def _donantes(self):
        donantes = {}
        for clave, nombre, pais, tipo in DONANTES:
            socio = self.env["res.partner"].create({
                "name": nombre, "is_company": True, "country_id": self.env.ref(pais).id,
                "ong_tipo_financiador": tipo,
            })
            donantes[clave] = self._xmlid(socio, clave)
        return donantes

    def _etapas(self):
        """Etapas de las actividades, compartidas por todos los núcleos: por hacer, en curso y hecho."""
        Etapa = self.env["project.task.type"]
        base = self.env.ref("ong_demo_datos.celula_rio_claro", raise_if_not_found=False)
        etapas = Etapa
        for orden, nombre in enumerate(("Por hacer", "En curso", "Hecho"), start=1):
            existente = base.type_ids.filtered(lambda e, n=nombre: e.name == n)[:1] if base else Etapa
            etapas += existente or Etapa.create({"name": nombre, "sequence": orden, "fold": orden == 3})
        return etapas

    def _celulas(self, usuarios, datos):
        etapas = self._etapas()
        celulas = {}
        seguidores_comunes = usuarios["usuario_mariana"].partner_id | usuarios["usuario_lucia"].partner_id
        for clave, nombre, codigo, region, pais, coordinador, meta, _alcanzados, _ninas, asistencia, riesgo in datos:
            celula = self.env["project.project"].create({
                "name": nombre,
                "ong_codigo": codigo,
                "user_id": usuarios[coordinador].id,
                "ong_region": region,
                "ong_pais_id": self.env.ref(pais).id,
                "ong_meta_beneficiarios": meta,
                "ong_asistencia": asistencia,
                "ong_alumnos_riesgo": riesgo,
                "label_tasks": "Actividades",
                # Solo invitados: cada coordinación ve su núcleo; Mariana y Lucía, todos.
                "privacy_visibility": "followers",
                "type_ids": [fields.Command.set(etapas.ids)],
            })
            celula.message_subscribe(partner_ids=(usuarios[coordinador].partner_id | seguidores_comunes).ids)
            celulas[clave] = self._xmlid(celula, f"celula_{clave}")
        celulas["_etapas"] = etapas
        return celulas

    def _fondos(self, donantes, lista):
        fondos, partidas = {}, {}
        for datos in lista:
            clave = datos["clave"]
            fondo = self.env["ong.fondo"].create({
                "name": datos["nombre"], "codigo": datos["codigo"], "donante_id": donantes[datos["donante"]].id,
                "currency_id": self.env.ref(datos["moneda"]).id, "monto": datos["monto"],
                "fecha_inicio": datos["inicio"], "fecha_fin": datos["fin"], "ods": datos["ods"],
                "restricciones": datos["restricciones"], "convenio": datos["convenio"], "origen": datos["origen"],
                "frecuencia_informe": datos["frecuencia"], "idioma_informe": datos["idioma"],
                "restringido": datos.get("restringido", True),
                # Se crean vigentes para poder asignar y pagar; los cerrados se cierran al final.
                "estado": "borrador" if datos["estado"] == "borrador" else "vigente",
            })
            fondos[clave] = self._xmlid(fondo, f"fondo_{clave}")
            for orden, (rubro, presupuesto) in enumerate(datos["rubros"]):
                partidas[(clave, rubro)] = self.env["ong.partida"].create(
                    {"fondo_id": fondo.id, "name": rubro, "monto": presupuesto, "sequence": orden}
                )
        return fondos, partidas

    def _asignaciones(self, fondos, celulas, datos):
        asignaciones = {}
        for fondo, celula, monto, fecha, concepto in datos:
            asignacion = self.env["ong.asignacion"].create({
                "fondo_id": fondos[fondo].id, "proyecto_id": celulas[celula].id,
                "monto": monto, "fecha": fecha, "concepto": concepto,
            })
            asignaciones[(fondo, celula)] = self._xmlid(asignacion, f"asignacion_{fondo}_{celula}")
        return asignaciones

    def _pagos(self, asignaciones, datos):
        lucia = self._ref("usuario_lucia")
        hoy = fields.Date.context_today(self)
        Adjunto = self.env["ir.attachment"]
        for clave, fondo, celula, monto, programado, estado, pagado, enviado, justificado, texto, observacion in datos:
            asignacion = asignaciones[(fondo, celula)]
            valores = {
                "asignacion_id": asignacion.id, "monto": monto, "fecha_programada": programado, "estado": estado,
                "fecha_pago": pagado or False, "fecha_envio": enviado or False,
                "fecha_justificacion": justificado or False, "justificacion": texto or False,
                "observacion": observacion or False,
            }
            if estado != "programado":
                valores.update({
                    "fecha_aprobacion": min(_fecha(programado) - timedelta(days=5), _fecha(ULTIMA_APROBACION)),
                    "aprobado_por_id": lucia.id,
                })
            pago = self.env["ong.pago"].create(valores)
            if clave:
                self._xmlid(pago, clave)
            coordinador = asignacion.proyecto_id.user_id
            if enviado:
                Adjunto.create({
                    "name": f"Evidencias - {asignacion.proyecto_id.name} - {programado}.txt",
                    "raw": f"Boletas y actas de entrega (ficticias) del pago de {programado}.".encode(),
                    "mimetype": "text/plain", "res_model": "ong.pago", "res_id": pago.id,
                })
            # Alertas abiertas, como las dejaría el flujo real.
            con_autora = pago.with_user(lucia)
            if estado == "pagado":
                con_autora.activity_schedule("mail.mail_activity_data_todo", date_deadline=pago.fecha_limite_justificacion,
                                             summary="Justificar pago", user_id=coordinador.id)
            elif estado == "enviado":
                con_autora.activity_schedule("mail.mail_activity_data_todo", date_deadline=_fecha(enviado),
                                             summary="Revisar justificación", user_id=lucia.id)
                self._fechar(pago.with_user(coordinador).message_post(
                    body=Markup("<p>%s</p>") % f"Envío la justificación con las evidencias adjuntas. {texto}",
                    message_type="comment", subtype_xmlid="mail.mt_note",
                ), enviado)
            elif estado == "observado":
                con_autora.activity_schedule("mail.mail_activity_data_todo", date_deadline=hoy + timedelta(days=7),
                                             summary="Corregir justificación", note=observacion, user_id=coordinador.id)
                self._fechar(con_autora.message_post(
                    body=Markup("<p>%s</p>") % f"Observé la justificación: {observacion} Por favor, adjúntala y vuelve a enviar.",
                    message_type="comment", subtype_xmlid="mail.mt_note",
                ), hoy - timedelta(days=2))
            if clave == "pago_rio_claro_2":
                self._fechar(con_autora.message_post(
                    body=Markup("<p>%s</p>") % (
                        "Francisco, el plazo para justificar este pago venció el 1 de noviembre. "
                        "¿Puedes enviar las boletas de los docentes esta semana? La agencia nos pide el informe semestral."
                    ),
                    message_type="comment", subtype_xmlid="mail.mt_note",
                ), "2026-11-16")

    def _fechar(self, mensaje, fecha):
        # Los mensajes del escenario llevan la fecha en que "ocurrieron", no la de instalación.
        mensaje.sudo().write({"date": f"{fecha} 10:30:00"})

    @api.model
    def nombrar_actividades(self):
        """En los núcleos, las tareas se llaman «Actividades» (Odoo dice «Tasks»)."""
        celulas = self.env["project.project"].search([("ong_meta_beneficiarios", ">", 0)])
        celulas.filtered(lambda c: c.label_tasks != "Actividades").write({"label_tasks": "Actividades"})

    @api.model
    def marcar_canal_general_leido(self):
        """El canal #general trae una bienvenida de OdooBot en inglés: para las personas de la demo
        queda leída, así la campana de mensajes no muestra ruido ajeno a la gestión."""
        general = self.env.ref("mail.channel_all_employees", raise_if_not_found=False)
        if not general or not general.message_ids:
            return
        ultimo = max(general.message_ids.ids)
        for miembro in general.channel_member_ids.filtered(lambda m: m.partner_id.user_ids):
            miembro._mark_as_read(ultimo)

    def _actividades(self, asignaciones, partidas, celulas, datos):
        etapas = celulas["_etapas"]
        for fondo, celula, nombre, rubro, presupuesto, ejecutado, fecha, hecha, resultado in datos:
            asignacion = asignaciones[(fondo, celula)]
            self.env["project.task"].create({
                "name": nombre,
                "project_id": celulas[celula].id,
                "user_ids": [fields.Command.set(asignacion.proyecto_id.user_id.ids)],
                "date_deadline": f"{fecha} 17:00:00",
                "ong_asignacion_id": asignacion.id,
                "ong_partida_id": partidas[(fondo, rubro)].id,
                "ong_resultado": resultado,
                "ong_monto_presupuestado": presupuesto,
                "ong_monto_ejecutado": ejecutado,
                "stage_id": etapas[2 if hecha else (1 if ejecutado else 0)].id,
                "state": "1_done" if hecha else "01_in_progress",
            })

    def _beneficiarios(self, celulas, datos, semilla):
        azar = random.Random(semilla)
        rangos = ["06_08", "09_11", "12_14", "15_17"]
        valores = []
        for clave, _nombre, _codigo, _region, _pais, _coord, _meta, alcanzados, pct_ninas, _asis, _riesgo in datos:
            ninas = round(alcanzados * pct_ninas)
            for i in range(alcanzados):
                valores.append({
                    "proyecto_id": celulas[clave].id,
                    "sexo": "nina" if i < ninas else "nino",
                    "rango_edad": azar.choices(rangos, weights=[3, 4, 3, 1])[0],
                    "fecha_ingreso": date(2026, 3, 1) + timedelta(days=azar.randint(0, 240)),
                })
        self.env["ong.beneficiario"].create(valores)

    def _indicadores(self, fondos, nucleos_datos, asignaciones, avances):
        alumnos_por_nucleo = {datos[0]: datos[7] for datos in nucleos_datos}
        valores = []
        for clave, avance in avances.items():
            nucleos = {celula for fondo, celula, *_resto in asignaciones if fondo == clave}
            alumnos = sum(alumnos_por_nucleo[celula] for celula in nucleos)
            for orden, (resultado, nombre, meta, fuente, ajuste) in enumerate(INDICADORES):
                objetivo = meta(alumnos, len(nucleos))
                valores.append({
                    "fondo_id": fondos[clave].id, "resultado": resultado, "name": nombre, "sequence": orden,
                    "meta": objetivo, "logro": round(objetivo * avance * ajuste), "fuente": fuente,
                })
        self.env["ong.indicador"].create(valores)
