{
    "name": "ONG · Asignaciones",
    "summary": "Reparto de cada proyecto entre los núcleos, saldo por asignar y matriz núcleo × financiador",
    "version": "19.0.1.3.0",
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
