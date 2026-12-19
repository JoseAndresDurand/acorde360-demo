{
    "name": "ONG · Actividades, rubros y marco lógico",
    "summary": "Actividades de cada núcleo con monto y resultado, rubros del presupuesto e indicadores del marco lógico",
    "version": "19.0.1.1.0",
    "category": "Services",
    "author": "Jose Andres Durand",
    "license": "LGPL-3",
    "depends": ["ong_pagos", "project"],
    "data": [
        "security/ir.model.access.csv",
        "security/ong_actividades_security.xml",
        "views/ong_partida_views.xml",
        "views/project_task_views.xml",
        "views/project_project_views.xml",
        "views/ong_indicador_views.xml",
        "views/ong_actividades_menus.xml",
    ],
    "installable": True,
}
