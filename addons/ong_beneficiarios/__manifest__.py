{
    "name": "ONG · Beneficiarios",
    "summary": "Registro mínimo y protegido de beneficiarios (menores de edad) por núcleo",
    "version": "19.0.1.3.0",
    "category": "Services",
    "author": "Jose Andres Durand",
    "license": "LGPL-3",
    "depends": ["ong_fondos", "project"],
    "data": [
        "security/ong_beneficiarios_security.xml",
        "security/ir.model.access.csv",
        "data/ir_sequence.xml",
        "views/ong_beneficiario_views.xml",
        "views/project_project_views.xml",
        "views/ong_beneficiarios_menus.xml",
    ],
    "installable": True,
}
