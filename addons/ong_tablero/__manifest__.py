{
    "name": "ONG · Tablero",
    "summary": "Tablero de inicio: cifras de los proyectos, matriz núcleo × financiador, pagos, justificaciones y beneficiarios",
    "version": "19.0.1.5.0",
    "category": "Services",
    "author": "Jose Andres Durand",
    "license": "LGPL-3",
    "depends": ["ong_pagos", "ong_beneficiarios", "ong_actividades", "ong_rendicion", "ong_marca"],
    "data": [
        "views/ong_tablero_views.xml",
        "views/ong_portada_templates.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "ong_tablero/static/src/**/*",
        ],
    },
    "installable": True,
}
