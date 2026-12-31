{
    "name": "ONG · Marca",
    "summary": "Identidad visual de la demo: colores, logotipo, ícono de la app y formato de informes",
    "version": "19.0.1.1.0",
    "category": "Hidden",
    "author": "Jose Andres Durand",
    "license": "LGPL-3",
    "depends": ["web", "ong_fondos"],
    "data": [
        "data/ong_marca_data.xml",
    ],
    "assets": {
        # Las variables se cargan ANTES de las de Odoo: como las de Odoo usan !default,
        # gana el primer valor definido, que es el nuestro.
        "web._assets_primary_variables": [
            ("before", "web/static/src/scss/primary_variables.scss", "ong_marca/static/src/scss/primary_variables.scss"),
        ],
        "web.assets_backend": [
            "ong_marca/static/src/scss/ong_marca_backend.scss",
            "ong_marca/static/src/scss/ong_proyectos.scss",
        ],
    },
    "installable": True,
}
