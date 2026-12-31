{
    "name": "ONG · Escenario de demostración",
    "summary": "Escenario ficticio de una ONG de formación musical: 7 financiadores, 11 proyectos en 3 monedas, 25 núcleos, marco lógico, pagos y beneficiarios",
    "version": "19.0.2.2.0",
    "category": "Services",
    "author": "Jose Andres Durand",
    "license": "LGPL-3",
    "depends": ["web_tour", "mail_bot", "ong_fondos", "ong_asignaciones", "ong_pagos", "ong_beneficiarios", "ong_actividades", "ong_rendicion", "ong_marca", "ong_tablero"],
    # En "data" y no en "demo": la base de la demo se creó sin datos de demostración,
    # y Odoo solo carga la sección "demo" en bases que sí los tienen.
    "data": [
        "data/demo.xml",
    ],
    "installable": True,
}
