import logging
import random
from datetime import date, timedelta

from markupsafe import Markup

from odoo import api, fields, models

_logger = logging.getLogger(__name__)

# Escenario ficticio de Acorde360. Todos los nombres son inventados; los beneficiarios son solo
# conteos anónimos (código, célula, sexo, rango de edad). Lo genera este código y no cientos de
# registros XML: así es determinista (semilla fija), legible y fácil de ajustar.
SEMILLA = 360
VERSION = "2"

DONANTES = [
    ("donante_boreal", "Agencia Boreal de Cooperación", "base.no"),
    ("donante_aurora", "Fundación Aurora del Sur", "base.es"),
    ("donante_meridien", "Fonds Méridien pour l'Enfance", "base.fr"),
    ("donante_kallpa", "Fondo Comunitario Kallpa", "base.pe"),
]

# (clave, nombre, donante, moneda, monto, inicio, fin, estado final, ODS, restricciones, partidas)
FONDOS = [
    ("educacion_rural", "Educación Rural 2026-2027", "donante_boreal", "base.USD", 100000,
     "2026-03-01", "2027-02-28", "vigente", "ODS 4 · ODS 10",
     "Solo para docentes, materiales educativos, alimentación escolar y transporte. Rendición trimestral con evidencias.",
     [("Docentes y facilitadores", 40000), ("Materiales educativos", 30000), ("Alimentación escolar", 15000),
      ("Transporte", 8000), ("Monitoreo y evaluación", 7000)]),
    ("ninas_leen", "Niñas que Leen 2026", "donante_meridien", "base.EUR", 60000,
     "2026-01-01", "2026-12-31", "vigente", "ODS 4 · ODS 5",
     "Al menos el 60 % de las becas para niñas. Informe final en francés o inglés.",
     [("Bibliotecas de aula", 20000), ("Talleres de lectura", 18000), ("Becas para niñas", 15000),
      ("Monitoreo y evaluación", 7000)]),
    ("nutricion_andina", "Nutrición Escolar Andina", "donante_kallpa", "base.PEN", 180000,
     "2026-04-01", "2027-03-31", "vigente", "ODS 2 · ODS 4",
     "Alimentos de productores locales. Rendición mensual con actas de entrega.",
     [("Alimentos", 110000), ("Cocinas escolares", 40000), ("Capacitación a familias", 20000),
      ("Monitoreo nutricional", 10000)]),
    ("agua_segura", "Agua Segura en Escuelas", "donante_aurora", "base.EUR", 45000,
     "2027-01-01", "2027-12-31", "borrador", "ODS 6",
     "Infraestructura de agua y capacitación en higiene. No cubre sueldos.", []),
    ("lectura_2025", "Lectura Comunitaria 2025", "donante_aurora", "base.EUR", 20000,
     "2025-01-01", "2025-12-31", "cerrado", "ODS 4",
     "Bibliotecas comunitarias y talleres.",
     [("Bibliotecas comunitarias", 12000), ("Talleres de lectura", 8000)]),
]

# Coordinación de células que no aparece en el selector «Ver como».
COORDINACION = [
    ("usuario_rosa", "Rosa Condori", "rosa"),
    ("usuario_julio", "Julio Vargas", "julio"),
    ("usuario_ana", "Ana Mamani", "ana"),
]

# (clave, nombre, región, país, coordinación, meta, alcanzados, % niñas)
CELULAS = [
    ("rio_claro", "Célula Río Claro", "Cusco", "base.pe", "usuario_francisco", 40, 38, 0.55),
    ("valle_alto", "Célula Valle Alto", "Ayacucho", "base.pe", "usuario_rosa", 35, 33, 0.48),
    ("las_lomas", "Célula Las Lomas", "Piura", "base.pe", "usuario_rosa", 30, 22, 0.50),
    ("pampa_verde", "Célula Pampa Verde", "Puno", "base.pe", "usuario_julio", 32, 30, 0.53),
    ("cerro_blanco", "Célula Cerro Blanco", "Cajamarca", "base.pe", "usuario_julio", 28, 27, 0.44),
    ("laguna_azul", "Célula Laguna Azul", "Loreto", "base.pe", "usuario_ana", 25, 14, 0.43),
    ("lago_sagrado", "Célula Lago Sagrado", "La Paz", "base.bo", "usuario_ana", 24, 20, 0.60),
]

# (fondo, célula, monto, fecha, concepto)
ASIGNACIONES = [
    ("educacion_rural", "rio_claro", 35000, "2026-03-15", "Docentes y materiales, año escolar 2026"),
    ("educacion_rural", "valle_alto", 30000, "2026-03-15", "Docentes y refrigerios, año escolar 2026"),
    ("educacion_rural", "las_lomas", 20000, "2026-04-01", "Materiales educativos"),
    ("ninas_leen", "rio_claro", 12000, "2026-01-20", "Club de lectura y becas para niñas"),
    ("ninas_leen", "pampa_verde", 18000, "2026-01-20", "Biblioteca itinerante y talleres"),
    ("ninas_leen", "lago_sagrado", 20000, "2026-01-20", "Bibliotecas de aula y becas"),
    ("nutricion_andina", "cerro_blanco", 60000, "2026-04-05", "Desayuno escolar y cocina mejorada"),
    ("nutricion_andina", "laguna_azul", 50000, "2026-04-05", "Almuerzo escolar y cocina"),
    ("nutricion_andina", "pampa_verde", 40000, "2026-04-05", "Desayuno escolar"),
    ("lectura_2025", "valle_alto", 10000, "2025-02-01", "Biblioteca comunitaria"),
    ("lectura_2025", "las_lomas", 10000, "2025-02-01", "Talleres de lectura"),
]

# (clave o None, fondo, célula, monto, programado, estado, pagado, enviado, justificado, texto, observación)
PAGOS = [
    ("pago_rio_claro_1", "educacion_rural", "rio_claro", 15000, "2026-04-01", "justificado", "2026-04-02", "2026-04-25", "2026-04-28",
     "Honorarios de 3 docentes (abril-junio) y compra de cuadernos y libros de texto.", None),
    ("pago_rio_claro_2", "educacion_rural", "rio_claro", 10000, "2026-10-01", "pagado", "2026-10-02", None, None, None, None),
    (None, "educacion_rural", "rio_claro", 10000, "2027-01-15", "programado", None, None, None, None, None),
    (None, "educacion_rural", "valle_alto", 10000, "2026-04-01", "justificado", "2026-04-02", "2026-04-28", "2026-05-02",
     "Capacitación docente en lectura y kits escolares.", None),
    ("pago_valle_alto_enviado", "educacion_rural", "valle_alto", 10000, "2026-11-10", "enviado", "2026-11-11", "2026-12-09", None,
     "Refrigerio escolar de noviembre y planilla de asistencia de 33 estudiantes.", None),
    (None, "educacion_rural", "valle_alto", 10000, "2027-02-01", "programado", None, None, None, None, None),
    ("pago_las_lomas_1", "educacion_rural", "las_lomas", 10000, "2026-12-01", "pagado", "2026-12-02", None, None, None, None),
    (None, "educacion_rural", "las_lomas", 10000, "2027-03-01", "programado", None, None, None, None, None),
    (None, "ninas_leen", "rio_claro", 6000, "2026-02-01", "justificado", "2026-02-02", "2026-02-27", "2026-03-03",
     "Club de lectura para 20 niñas: libros, cuadernos y refrigerio.", None),
    (None, "ninas_leen", "rio_claro", 6000, "2026-12-20", "aprobado", None, None, None, None, None),
    (None, "ninas_leen", "pampa_verde", 9000, "2026-02-01", "justificado", "2026-02-03", "2026-03-01", "2026-03-04",
     "Compra de 300 libros para la biblioteca itinerante.", None),
    ("pago_pampa_observado", "ninas_leen", "pampa_verde", 9000, "2026-11-19", "observado", "2026-11-20", "2026-12-05", None,
     "Talleres de lectura en quechua y aimara (octubre-noviembre).",
     "Falta la boleta del transporte de libros a las comunidades de Huancané."),
    (None, "ninas_leen", "lago_sagrado", 10000, "2026-03-01", "justificado", "2026-03-02", "2026-03-30", "2026-04-02",
     "Bibliotecas de aula en 4 escuelas.", None),
    (None, "ninas_leen", "lago_sagrado", 10000, "2026-11-01", "enviado", "2026-11-02", "2026-11-28", None,
     "Talleres de lectura bilingüe y becas para 12 niñas.", None),
    (None, "nutricion_andina", "cerro_blanco", 20000, "2026-04-15", "justificado", "2026-04-16", "2026-05-10", "2026-05-12",
     "Desayuno escolar de abril a julio para 27 estudiantes.", None),
    (None, "nutricion_andina", "cerro_blanco", 20000, "2026-08-15", "justificado", "2026-08-16", "2026-09-12", "2026-09-15",
     "Cocina escolar mejorada y desayuno de agosto.", None),
    (None, "nutricion_andina", "cerro_blanco", 20000, "2027-01-15", "aprobado", None, None, None, None, None),
    (None, "nutricion_andina", "laguna_azul", 25000, "2026-05-01", "justificado", "2026-05-02", "2026-05-30", "2026-06-03",
     "Almuerzo escolar de mayo y capacitación a madres cocineras.", None),
    ("pago_laguna_vencido", "nutricion_andina", "laguna_azul", 25000, "2026-11-15", "pagado", "2026-11-16", None, None, None, None),
    (None, "nutricion_andina", "pampa_verde", 20000, "2026-05-01", "justificado", "2026-05-02", "2026-06-01", "2026-06-04",
     "Desayuno escolar de mayo a septiembre.", None),
    (None, "nutricion_andina", "pampa_verde", 20000, "2027-02-01", "programado", None, None, None, None, None),
    (None, "lectura_2025", "valle_alto", 10000, "2025-03-01", "justificado", "2025-03-02", "2025-03-28", "2025-04-01",
     "Biblioteca comunitaria: estantes y 400 libros.", None),
    (None, "lectura_2025", "las_lomas", 10000, "2025-03-01", "justificado", "2025-03-02", "2025-03-30", "2025-04-03",
     "Talleres de lectura con 22 estudiantes.", None),
]

# (fondo, célula, actividad, partida, presupuestado, ejecutado, fecha, hecha)
ACTIVIDADES = [
    ("educacion_rural", "rio_claro", "Honorarios de docentes (abril-julio)", "Docentes y facilitadores", 12000, 12000, "2026-07-31", True),
    ("educacion_rural", "rio_claro", "Compra de cuadernos y libros de texto", "Materiales educativos", 6000, 5800, "2026-04-30", True),
    ("educacion_rural", "rio_claro", "Refrigerio escolar (segundo semestre)", "Alimentación escolar", 5000, 3200, "2026-12-20", False),
    ("educacion_rural", "rio_claro", "Honorarios de docentes (agosto-diciembre)", "Docentes y facilitadores", 9000, 4000, "2026-12-31", False),
    ("educacion_rural", "rio_claro", "Transporte de materiales a comunidades altas", "Transporte", 3000, 0, "2027-01-31", False),
    ("educacion_rural", "valle_alto", "Capacitación docente en lectura", "Docentes y facilitadores", 8000, 8000, "2026-05-30", True),
    ("educacion_rural", "valle_alto", "Refrigerio escolar (primer semestre)", "Alimentación escolar", 6000, 6000, "2026-07-15", True),
    ("educacion_rural", "valle_alto", "Kits escolares", "Materiales educativos", 5000, 4500, "2026-04-20", True),
    ("educacion_rural", "valle_alto", "Monitoreo de asistencia", "Monitoreo y evaluación", 2000, 800, "2026-11-30", False),
    ("educacion_rural", "las_lomas", "Biblioteca de aula", "Materiales educativos", 7000, 6500, "2026-12-15", True),
    ("educacion_rural", "las_lomas", "Taller con madres y padres", "Monitoreo y evaluación", 1500, 0, "2026-12-10", False),
    ("educacion_rural", "las_lomas", "Útiles escolares 2027", "Materiales educativos", 8000, 0, "2027-03-01", False),
    ("ninas_leen", "rio_claro", "Club de lectura para niñas", "Talleres de lectura", 4000, 3800, "2026-06-30", True),
    ("ninas_leen", "rio_claro", "Becas para 10 niñas", "Becas para niñas", 5000, 2000, "2026-12-31", False),
    ("ninas_leen", "pampa_verde", "Biblioteca itinerante", "Bibliotecas de aula", 8000, 8000, "2026-05-31", True),
    ("ninas_leen", "pampa_verde", "Talleres de lectura en quechua y aimara", "Talleres de lectura", 6000, 5500, "2026-10-31", True),
    ("ninas_leen", "pampa_verde", "Becas para niñas", "Becas para niñas", 4000, 3000, "2026-12-31", False),
    ("ninas_leen", "lago_sagrado", "Bibliotecas de aula en 4 escuelas", "Bibliotecas de aula", 9000, 9000, "2026-06-30", True),
    ("ninas_leen", "lago_sagrado", "Talleres de lectura bilingüe", "Talleres de lectura", 6000, 6000, "2026-09-30", True),
    ("ninas_leen", "lago_sagrado", "Becas para 12 niñas", "Becas para niñas", 5000, 4200, "2026-11-30", True),
    ("nutricion_andina", "cerro_blanco", "Desayuno escolar (abril-julio)", "Alimentos", 20000, 20000, "2026-07-31", True),
    ("nutricion_andina", "cerro_blanco", "Desayuno escolar (agosto-diciembre)", "Alimentos", 20000, 5000, "2026-12-20", False),
    ("nutricion_andina", "cerro_blanco", "Cocina escolar mejorada", "Cocinas escolares", 15000, 14500, "2026-06-30", True),
    ("nutricion_andina", "cerro_blanco", "Taller de nutrición con familias", "Capacitación a familias", 5000, 0, "2027-01-30", False),
    ("nutricion_andina", "laguna_azul", "Almuerzo escolar (mayo-octubre)", "Alimentos", 25000, 24000, "2026-10-31", True),
    ("nutricion_andina", "laguna_azul", "Cocina escolar", "Cocinas escolares", 15000, 9000, "2026-11-30", False),
    ("nutricion_andina", "laguna_azul", "Capacitación a madres cocineras", "Capacitación a familias", 5000, 5000, "2026-08-15", True),
    ("nutricion_andina", "pampa_verde", "Desayuno escolar (mayo-septiembre)", "Alimentos", 18000, 17500, "2026-09-30", True),
    ("nutricion_andina", "pampa_verde", "Monitoreo nutricional", "Monitoreo nutricional", 4000, 1200, "2026-12-31", False),
    ("lectura_2025", "valle_alto", "Biblioteca comunitaria", "Bibliotecas comunitarias", 10000, 10000, "2025-09-30", True),
    ("lectura_2025", "las_lomas", "Talleres de lectura 2025", "Talleres de lectura", 8000, 8000, "2025-10-31", True),
]

# Tipos de cambio ficticios, por cada sol (moneda de la empresa): 1 USD = 3,70 S/ y 1 EUR = 4,08 S/.
TASAS = {"base.USD": 0.27, "base.EUR": 0.245}


def _fecha(texto):
    return fields.Date.to_date(texto) if texto else False


class OngEscenario(models.AbstractModel):
    _name = "ong.escenario"
    _description = "Escenario de demostración"

    @api.model
    def cargar(self):
        """Carga el escenario una sola vez (lo marca un parámetro de sistema). Sin historial
        automático (tracking_disable): el chatter no se llena de «creado por OdooBot»."""
        Parametro = self.env["ir.config_parameter"].sudo()
        if Parametro.get_param("ong_demo_datos.escenario") == VERSION:
            return
        if self.env.ref("ong_demo_datos.celula_rio_claro", raise_if_not_found=False):
            # Base creada con el escenario anterior (registros XML): no se mezclan. Crea una base nueva.
            _logger.warning("La base ya tiene el escenario anterior de la demo: no se carga el nuevo.")
            return
        self = self.with_context(tracking_disable=True, mail_create_nolog=True, mail_notrack=True)
        self._empresa_y_monedas()
        coordinacion = self._coordinacion()
        donantes = self._donantes()
        celulas = self._celulas(coordinacion)
        fondos, partidas = self._fondos(donantes)
        asignaciones = self._asignaciones(fondos, celulas)
        self._pagos(asignaciones)
        self._actividades(asignaciones, partidas, celulas)
        self._beneficiarios(celulas)
        for clave, *_resto, estado_final, _ods, _restricciones, _rubros in FONDOS:
            if estado_final == "cerrado":
                fondos[clave].write({"estado": "cerrado"})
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
                Tasa.create({"currency_id": moneda.id, "company_id": empresa.id, "name": "2026-01-01", "rate": tasa})

    def _coordinacion(self):
        grupos = [self.env.ref("base.group_user").id, self.env.ref("ong_fondos.group_ong_coordinador_celula").id,
                  self.env.ref("project.group_project_user").id]
        usuarios = {
            "usuario_francisco": self._ref("usuario_francisco"),
            "usuario_mariana": self._ref("usuario_mariana"),
            "usuario_lucia": self._ref("usuario_lucia"),
        }
        for clave, nombre, login in COORDINACION:
            usuario = self.env["res.users"].create({
                "name": nombre, "login": login, "tz": "America/Lima",
                "group_ids": [fields.Command.set(grupos)],
            })
            usuarios[clave] = self._xmlid(usuario, clave)
        return usuarios

    def _donantes(self):
        donantes = {}
        for clave, nombre, pais in DONANTES:
            socio = self.env["res.partner"].create({"name": nombre, "is_company": True, "country_id": self.env.ref(pais).id})
            donantes[clave] = self._xmlid(socio, clave)
        return donantes

    def _celulas(self, usuarios):
        etapas = self.env["project.task.type"].create([
            {"name": "Por hacer", "sequence": 1},
            {"name": "En curso", "sequence": 2},
            {"name": "Hecho", "sequence": 3, "fold": True},
        ])
        celulas = {}
        seguidores_comunes = usuarios["usuario_mariana"].partner_id | usuarios["usuario_lucia"].partner_id
        for clave, nombre, region, pais, coordinador, meta, _alcanzados, _ninas in CELULAS:
            celula = self.env["project.project"].create({
                "name": nombre,
                "user_id": usuarios[coordinador].id,
                "ong_region": region,
                "ong_pais_id": self.env.ref(pais).id,
                "ong_meta_beneficiarios": meta,
                "label_tasks": "Actividades",
                # Solo invitados: cada coordinación ve su célula; Mariana y Lucía, todas.
                "privacy_visibility": "followers",
                "type_ids": [fields.Command.set(etapas.ids)],
            })
            celula.message_subscribe(partner_ids=(usuarios[coordinador].partner_id | seguidores_comunes).ids)
            celulas[clave] = self._xmlid(celula, f"celula_{clave}")
        celulas["_etapas"] = etapas
        return celulas

    def _fondos(self, donantes):
        fondos, partidas = {}, {}
        for clave, nombre, donante, moneda, monto, inicio, fin, estado, ods, restricciones, rubros in FONDOS:
            fondo = self.env["ong.fondo"].create({
                "name": nombre, "donante_id": donantes[donante].id, "currency_id": self.env.ref(moneda).id,
                "monto": monto, "fecha_inicio": inicio, "fecha_fin": fin, "ods": ods, "restricciones": restricciones,
                # Se crean vigentes para poder asignar y pagar; los cerrados se cierran al final.
                "estado": "borrador" if estado == "borrador" else "vigente",
            })
            fondos[clave] = self._xmlid(fondo, f"fondo_{clave}")
            for orden, (rubro, presupuesto) in enumerate(rubros):
                partidas[(clave, rubro)] = self.env["ong.partida"].create(
                    {"fondo_id": fondo.id, "name": rubro, "monto": presupuesto, "sequence": orden}
                )
        return fondos, partidas

    def _asignaciones(self, fondos, celulas):
        asignaciones = {}
        for fondo, celula, monto, fecha, concepto in ASIGNACIONES:
            asignacion = self.env["ong.asignacion"].create({
                "fondo_id": fondos[fondo].id, "proyecto_id": celulas[celula].id,
                "monto": monto, "fecha": fecha, "concepto": concepto,
            })
            asignaciones[(fondo, celula)] = self._xmlid(asignacion, f"asignacion_{fondo}_{celula}")
        return asignaciones

    def _pagos(self, asignaciones):
        lucia = self._ref("usuario_lucia")
        hoy = fields.Date.context_today(self)
        Adjunto = self.env["ir.attachment"]
        for clave, fondo, celula, monto, programado, estado, pagado, enviado, justificado, texto, observacion in PAGOS:
            asignacion = asignaciones[(fondo, celula)]
            valores = {
                "asignacion_id": asignacion.id, "monto": monto, "fecha_programada": programado, "estado": estado,
                "fecha_pago": pagado or False, "fecha_envio": enviado or False,
                "fecha_justificacion": justificado or False, "justificacion": texto or False,
                "observacion": observacion or False,
            }
            if estado != "programado":
                valores.update({"fecha_aprobacion": _fecha(programado) - timedelta(days=5), "aprobado_por_id": lucia.id})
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
                        "¿Puedes enviar las boletas de los docentes esta semana? La agencia nos pide la rendición trimestral."
                    ),
                    message_type="comment", subtype_xmlid="mail.mt_note",
                ), "2026-11-16")

    def _fechar(self, mensaje, fecha):
        # Los mensajes del escenario llevan la fecha en que "ocurrieron", no la de instalación.
        mensaje.sudo().write({"date": f"{fecha} 10:30:00"})

    @api.model
    def nombrar_actividades(self):
        """En las células, las tareas se llaman «Actividades» (el núcleo dice «Tasks»)."""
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

    def _actividades(self, asignaciones, partidas, celulas):
        etapas = celulas["_etapas"]
        for fondo, celula, nombre, rubro, presupuesto, ejecutado, fecha, hecha in ACTIVIDADES:
            asignacion = asignaciones[(fondo, celula)]
            self.env["project.task"].create({
                "name": nombre,
                "project_id": celulas[celula].id,
                "user_ids": [fields.Command.set(asignacion.proyecto_id.user_id.ids)],
                "date_deadline": f"{fecha} 17:00:00",
                "ong_asignacion_id": asignacion.id,
                "ong_partida_id": partidas[(fondo, rubro)].id,
                "ong_monto_presupuestado": presupuesto,
                "ong_monto_ejecutado": ejecutado,
                "stage_id": etapas[2 if hecha else (1 if ejecutado else 0)].id,
                "state": "1_done" if hecha else "01_in_progress",
            })

    def _beneficiarios(self, celulas):
        azar = random.Random(SEMILLA)
        rangos = ["06_08", "09_11", "12_14", "15_17"]
        valores = []
        for clave, _nombre, _region, _pais, _coord, _meta, alcanzados, pct_ninas in CELULAS:
            ninas = round(alcanzados * pct_ninas)
            for i in range(alcanzados):
                valores.append({
                    "proyecto_id": celulas[clave].id,
                    "sexo": "nina" if i < ninas else "nino",
                    "rango_edad": azar.choices(rangos, weights=[3, 4, 3, 1])[0],
                    "fecha_ingreso": date(2026, 3, 1) + timedelta(days=azar.randint(0, 240)),
                })
        self.env["ong.beneficiario"].create(valores)
