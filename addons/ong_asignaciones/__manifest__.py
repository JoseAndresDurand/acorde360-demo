{
    "name": "ONG · Asignaciones",
    "summary": "Asignación de fondos a células (proyectos) y saldo por fondo",
    "version": "19.0.1.2.0",
    "category": "Services",
    "author": "Jose Andres Durand",
    "license": "LGPL-3",
    "depends": ["ong_fondos", "project"],
    "data": [
        "security/ir.model.access.csv",
        "security/ong_asignaciones_security.xml",
        "views/ong_asignacion_views.xml",
        "views/ong_fondo_views.xml",
        "views/project_project_views.xml",
        "views/ong_asignaciones_menus.xml",
    ],
    "installable": True,
}
