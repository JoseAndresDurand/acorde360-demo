import { reactive } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";

const CLAVE = "ong_lateral_colapsada";

// Estado compartido entre el botón ☰ (barra superior) y la barra lateral. Se guarda en el
// navegador: si la usuaria la minimiza, sigue minimizada al cambiar de pantalla o recargar.
export const estadoLateral = reactive({
    colapsada: browser.localStorage.getItem(CLAVE) === "1",
    alternar() {
        this.colapsada = !this.colapsada;
        browser.localStorage.setItem(CLAVE, this.colapsada ? "1" : "0");
    },
});
