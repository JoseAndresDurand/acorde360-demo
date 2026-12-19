import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

/**
 * Matriz núcleo × financiador: un mapa de calor con el aporte en USD de cada financiador a cada
 * núcleo y, por núcleo, cuánto depende de su financiador principal. El servidor calcula todo
 * (con los permisos de quien mira); aquí solo se presenta.
 */
export class OngMatriz extends Component {
    static template = "ong_tablero.Matriz";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ datos: null });
        this.incluirCerrados = false;
        onWillStart(() => this.cargar());
    }

    async cargar() {
        this.state.datos = await this.orm.call("ong.tablero", "obtener_matriz", [], {
            incluir_cerrados: this.incluirCerrados,
        });
    }

    async cambiarAlcance(ev) {
        this.incluirCerrados = ev.target.value === "todos";
        await this.cargar();
    }

    corto(nombre) {
        return (nombre || "").replace(/^Núcleo\s+/, "");
    }

    /** Azul de la marca, más intenso cuanto mayor el aporte; texto blanco sobre los tonos oscuros. */
    estiloCelda(celda) {
        if (!celda.texto) {
            return "";
        }
        const alfa = (0.1 + 0.75 * celda.intensidad).toFixed(2);
        const texto = celda.intensidad > 0.5 ? "#FFFFFF" : "#1B1F27";
        return `background: rgba(0, 115, 214, ${alfa}); color: ${texto};`;
    }

    abrirCelda(fila, columna) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: `${this.corto(fila.nombre)} · ${columna.nombre}`,
            res_model: "ong.asignacion",
            views: [[false, "list"], [false, "form"]],
            domain: [
                ["proyecto_id", "=", fila.id],
                ["donante_id", "=", columna.id],
                ["fondo_id.estado", "in", this.incluirCerrados ? ["vigente", "cerrado"] : ["vigente"]],
            ],
            // Es un detalle filtrado: crear aquí dejaría una asignación fuera del cruce que se mira.
            context: { create: false },
        });
    }

    abrirNucleo(fila) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "project.project",
            res_id: fila.id,
            views: [[false, "form"]],
        });
    }

    abrirFinanciador(columna) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "res.partner",
            res_id: columna.id,
            views: [[false, "form"]],
        });
    }

    abrirTablaDinamica() {
        this.action.doAction("ong_asignaciones.ong_matriz_action");
    }
}

registry.category("actions").add("ong_matriz", OngMatriz);
