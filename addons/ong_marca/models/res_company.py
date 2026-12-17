import base64

from odoo import api, models
from odoo.tools import file_open

MARCA = {
    "primary_color": "#0073D6",
    "secondary_color": "#00C59A",
    "font": "Montserrat",
    # Eslogan: el diseño de informes de Odoo lo muestra en el encabezado de cada PDF.
    "report_header": "Marca el ritmo de tu gestión, sin fronteras.",
}


class ResCompany(models.Model):
    _inherit = "res.company"

    @api.model
    def _ong_aplicar_marca(self):
        """Aplica logotipo, colores y tipografía de informes a la empresa principal.

        Se llama desde data/ong_marca_data.xml en cada instalación o actualización. Se usa un
        método y no un <record>, porque base.main_company es de otro módulo y está en
        noupdate: un <record> solo se aplicaría al instalar (lo vimos con el tour).
        """
        with file_open("ong_marca/static/img/logo.png", "rb") as logo:
            valores = dict(MARCA, logo=base64.b64encode(logo.read()))
        self.env.ref("base.main_company").write(valores)
