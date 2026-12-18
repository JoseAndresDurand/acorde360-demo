import { Component, onWillStart, useState } from "@odoo/owl";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { browser } from "@web/core/browser/browser";

/**
 * Selector «Ver como» de la barra superior (junto a las notificaciones).
 * Cambia de verdad de usuario: cada rol ve solo lo que sus permisos le dejan.
 * Si el modo demo está apagado, el servidor devuelve una lista vacía y no se muestra nada.
 */
export class OngVerComo extends Component {
    static template = "ong_tablero.VerComo";
    static components = { Dropdown, DropdownItem };
    static props = {};

    setup() {
        this.orm = useService("orm");
        this.state = useState({ personas: [], cambiando: false });
        onWillStart(async () => {
            this.state.personas = await this.orm.call("ong.tablero", "obtener_ver_como", []);
        });
    }

    get actual() {
        return this.state.personas.find((p) => p.actual);
    }

    iniciales(nombre) {
        return nombre.split(" ").slice(0, 2).map((parte) => parte[0]).join("");
    }

    async cambiar(persona) {
        if (persona.actual || this.state.cambiando) {
            return;
        }
        this.state.cambiando = true;
        await rpc("/ong/ver_como", { usuario_id: persona.id });
        // Recarga completa: menús, permisos y tablero se vuelven a pedir con el nuevo usuario.
        browser.location.href = "/odoo";
    }
}

registry.category("systray").add("ong_tablero.ver_como", { Component: OngVerComo }, { sequence: 40 });
