{
    "name": "ONG · Cronograma de pagos",
    "summary": "Pagos a núcleos por cuotas: programado → aprobado → pagado → justificado, con alertas",
    "version": "19.0.2.1.0",
    "category": "Services",
    "author": "Jose Andres Durand",
    "license": "LGPL-3",
    "depends": ["mail", "ong_asignaciones"],
    "data": [
        "security/ir.model.access.csv",
        "security/ong_pagos_security.xml",
        "views/ong_pago_views.xml",
        "views/ong_asignacion_views.xml",
        "views/ong_fondo_views.xml",
        "views/ong_pagos_menus.xml",
    ],
    "installable": True,
}
