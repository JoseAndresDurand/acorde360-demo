{
    "name": "ONG · Escenario de demostración",
    "summary": "Datos ficticios de la demo: donantes, fondos y su estado",
    "version": "19.0.1.0.0",
    "category": "Services",
    "author": "Jose Andres Durand",
    "license": "LGPL-3",
    "depends": ["ong_fondos"],
    # En "data" y no en "demo": la base de la demo se creó sin datos de demostración,
    # y Odoo solo carga la sección "demo" en bases que sí los tienen.
    "data": [
        "data/demo.xml",
    ],
    "installable": True,
}
