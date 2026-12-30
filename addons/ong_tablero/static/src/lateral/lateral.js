import { Component, onWillStart, useState } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { useBus, useService } from "@web/core/utils/hooks";
import { WebClient } from "@web/webclient/webclient";
import { estadoLateral } from "./estado";

/**
 * Barra lateral persistente: se agrega al WebClient (el "esqueleto" de Odoo), así aparece
 * en todas las pantallas y no solo en el tablero. Sin tocar el código de Odoo: extensión de
 * plantilla (lateral.xml) + registro del componente.
 */
export class OngLateral extends Component {
    static template = "ong_tablero.Lateral";
    static props = {};

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.lateral = useState(estadoLateral);
        // Pestaña del navegador: «Odoo-Simulador - Inicio» en vez de solo «Inicio».
        useService("title").setParts({ marca: "Odoo-Simulador" });
        this.state = useState({ nav: null, accionActual: null });

        onWillStart(async () => {
            this.state.nav = await this.orm.call("ong.tablero", "obtener_navegacion", []);
        });
        // Cada vez que cambia la pantalla, se resalta el acceso correspondiente.
        useBus(this.env.bus, "ACTION_MANAGER:UI-UPDATED", () => {
            this.state.accionActual = this.action.currentController?.action?.id || null;
        });
    }

    abrir(item) {
        this.action.doAction(item.accion, { clearBreadcrumbs: true });
    }

    // Un paso está activo si la pantalla abierta es una de las suyas: entonces se despliegan
    // sus pantallas debajo. Así se ve en qué compás de la gestión se está.
    pasoActivo(paso) {
        return paso.items.some((item) => item.accion_id === this.state.accionActual);
    }

    abrirPaso(paso) {
        const activa = paso.items.find((item) => item.accion_id === this.state.accionActual);
        this.abrir(activa || paso.items[0]);
    }

    async abrirPerfil() {
        const accion = await this.orm.call("res.users", "action_get");
        this.action.doAction(accion);
    }

    cerrarSesion() {
        browser.location.href = "/web/session/logout";
    }
}

WebClient.components = { ...WebClient.components, OngLateral };
