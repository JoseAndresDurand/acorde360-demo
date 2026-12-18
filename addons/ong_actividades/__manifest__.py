{
    "name": "ONG · Actividades y partidas",
    "summary": "Actividades de cada célula con monto, cargadas a las partidas presupuestarias del fondo",
    "version": "19.0.1.0.0",
    "category": "Services",
    "author": "Jose Andres Durand",
    "license": "LGPL-3",
    "depends": ["ong_pagos", "project"],
    "data": [
        "security/ir.model.access.csv",
        "security/ong_actividades_security.xml",
        "views/ong_partida_views.xml",
        "views/project_task_views.xml",
        "views/ong_actividades_menus.xml",
    ],
    "installable": True,
}
