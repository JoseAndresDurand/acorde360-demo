import { Component, useRef, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { useDebounced } from "@web/core/utils/timing";
import { NavBar } from "@web/webclient/navbar/navbar";
import { estadoLateral } from "./estado";

/**
 * Lo que agregamos a la barra superior: el botón ☰ y el buscador. El resto de la barra
 * (menús de la app) se oculta con CSS en pantallas grandes; quedan solo las notificaciones.
 */
export class OngBarraSuperior extends Component {
    static template = "ong_tablero.BarraSuperior";
    static props = {};

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.lateral = useState(estadoLateral);
        this.state = useState({ texto: "", resultados: [], abierto: false, buscando: false });
        this.entrada = useRef("entrada");
        this.buscarConPausa = useDebounced(() => this.buscar(), 250);
    }

    alEscribir(ev) {
        this.state.texto = ev.target.value;
        this.state.abierto = true;
        this.buscarConPausa();
    }

    async buscar() {
        this.state.buscando = true;
        this.state.resultados = await this.orm.call("ong.tablero", "buscar", [this.state.texto]);
        this.state.buscando = false;
    }

    alTeclear(ev) {
        if (ev.key === "Escape") {
            this.cerrar();
        } else if (ev.key === "Enter" && this.state.resultados.length) {
            this.abrir(this.state.resultados[0]);
        }
    }

    abrir(resultado) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: resultado.modelo,
            res_id: resultado.id,
            views: [[false, "form"]],
        });
        this.cerrar();
        this.state.texto = "";
        this.entrada.el.value = "";
    }

    cerrar() {
        // Pequeña espera: deja que el clic en un resultado llegue antes de ocultar la lista.
        setTimeout(() => (this.state.abierto = false), 150);
    }
}

NavBar.components = { ...NavBar.components, OngBarraSuperior };
