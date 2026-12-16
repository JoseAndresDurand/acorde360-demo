{
    "name": "ONG · Escenario de demostración",
    "summary": "Datos ficticios de la demo: donantes, fondos, células, asignaciones y pagos",
    "version": "19.0.1.2.0",
    "category": "Services",
    "author": "Jose Andres Durand",
    "license": "LGPL-3",
    "depends": ["web_tour", "ong_fondos", "ong_asignaciones", "ong_pagos"],
    # En "data" y no en "demo": la base de la demo se creó sin datos de demostración,
    # y Odoo solo carga la sección "demo" en bases que sí los tienen.
    "data": [
        "data/demo.xml",
    ],
    "installable": True,
}
