import { Component, onMounted, onWillStart, onWillUnmount, useRef, useState } from "@odoo/owl";
import { loadBundle } from "@web/core/assets";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

// Paleta de la marca: la misma de ong_marca, en el orden en que se usa en los gráficos.
const COLORES = {
    azul: "#0073D6",
    verde: "#00C59A",
    naranja: "#FF521A",
    amarillo: "#FFC000",
    lila: "#BE7DE6",
    celeste: "#9CCBF2",
    gris: "#D9DEE5",
    // Lo asignado a núcleos que la coordinación no ve: neutro, pero distinto de «Por asignar».
    grisOscuro: "#8A96A8",
};
// Naranja al final: en la interfaz, los tonos rojizos se reservan para las alertas.
const SERIE = [COLORES.azul, COLORES.verde, COLORES.amarillo, COLORES.lila, COLORES.naranja];

export class OngTablero extends Component {
    static template = "ong_tablero.Tablero";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ datos: null });
        this.graficos = [];
        this.lienzoMeses = useRef("lienzoMeses");
        this.lienzoDistribucion = useRef("lienzoDistribucion");
        this.lienzoCelulas = useRef("lienzoCelulas");

        onWillStart(async () => {
            // Chart.js viene con Odoo (lo usa la vista de gráfico); se carga solo cuando hace falta.
            await loadBundle("web.chartjs_lib");
            this.state.datos = await this.orm.call("ong.tablero", "obtener_datos", []);
        });
        onMounted(() => this.dibujarGraficos());
        onWillUnmount(() => this.graficos.forEach((grafico) => grafico.destroy()));
    }

    get maxBeneficiarios() {
        return Math.max(1, ...this.state.datos.por_celula.map((fila) => fila.beneficiarios));
    }

    // "Núcleo Río Claro" → "Río Claro": en tarjetas angostas el prefijo solo ocupa espacio.
    corto(nombre) {
        return (nombre || "").replace(/^Núcleo\s+/, "");
    }

    // Con más de 10 núcleos, el inicio muestra solo los 10 principales; Impacto los muestra a todos.
    primeros(clave) {
        const filas = this.state.datos.por_celula;
        return filas.length > 10 ? [...filas].sort((a, b) => b[clave] - a[clave]).slice(0, 10) : filas;
    }

    abrirImpacto() {
        this.action.doAction("ong_tablero.ong_impacto_action");
    }

    colorSerie(indice) {
        return SERIE[indice % SERIE.length];
    }

    // Color de cada porción de la dona, el mismo en el gráfico y en su leyenda.
    colorDona(etiqueta, indice, total) {
        if (indice === total - 1) {
            return COLORES.gris; // «Por asignar», siempre la última
        }
        return etiqueta === "Otros núcleos" ? COLORES.grisOscuro : this.colorSerie(indice);
    }

    // --- Navegación ---------------------------------------------------------------

    abrirPago(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "ong.pago",
            res_id: id,
            views: [[false, "form"]],
        });
    }

    abrirAlerta(cifra) {
        if (cifra.clave === "informes") {
            this.action.doAction("ong_rendicion.ong_rendicion_action");
            return;
        }
        this.action.doAction("ong_pagos.ong_pago_action", {
            additionalContext: { search_default_justificacion_vencida: 1 },
        });
    }

    descargarRendicion() {
        const fondo = this.state.datos.principal;
        this.action.doAction("ong_rendicion.action_report_rendicion_fondo", {
            additionalContext: { active_model: "ong.fondo", active_id: fondo.id, active_ids: [fondo.id] },
        });
    }

    // --- Gráficos -------------------------------------------------------------------

    dibujarGraficos() {
        const Chart = window.Chart;
        const datos = this.state.datos;
        // El lienzo no hereda la letra de la página: se la pasamos explícitamente.
        const fuente = { family: getComputedStyle(document.body).fontFamily, size: 13 };
        Chart.defaults.font = fuente;
        Chart.defaults.color = "#3B4250";

        this.graficos.push(
            new Chart(this.lienzoMeses.el, {
                type: "bar",
                data: {
                    labels: datos.pagos_por_mes.meses,
                    datasets: [
                        { label: "Pagado", data: datos.pagos_por_mes.pagado, backgroundColor: COLORES.azul },
                        {
                            label: "Por pagar (cronograma)",
                            data: datos.pagos_por_mes.programado,
                            backgroundColor: COLORES.celeste,
                        },
                    ],
                },
                options: {
                    ...this.opcionesEjes(),
                    datasets: { bar: { borderRadius: 6, maxBarThickness: 22 } },
                    scales: { ...this.opcionesEjes().scales, x: { stacked: true, grid: { display: false } }, y: { ...this.opcionesEjes().scales.y, stacked: true } },
                },
            })
        );

        this.graficos.push(
            new Chart(this.lienzoDistribucion.el, {
                type: "doughnut",
                data: {
                    labels: datos.distribucion.etiquetas,
                    datasets: [
                        {
                            data: datos.distribucion.valores,
                            backgroundColor: datos.distribucion.etiquetas.map((etiqueta, i) =>
                                this.colorDona(etiqueta, i, datos.distribucion.etiquetas.length)
                            ),
                            borderWidth: 3,
                            borderColor: "#FFFFFF",
                        },
                    ],
                },
                options: {
                    cutout: "68%",
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                },
            })
        );

        const porAsignado = this.primeros("asignado");
        this.graficos.push(
            new Chart(this.lienzoCelulas.el, {
                type: "bar",
                data: {
                    labels: porAsignado.map((fila) => this.corto(fila.celula)),
                    datasets: [
                        { label: "Asignado", data: porAsignado.map((f) => f.asignado), backgroundColor: COLORES.azul },
                        { label: "Pagado", data: porAsignado.map((f) => f.pagado), backgroundColor: COLORES.verde },
                        {
                            label: "Justificado",
                            data: porAsignado.map((f) => f.justificado),
                            backgroundColor: COLORES.amarillo,
                        },
                    ],
                },
                options: { ...this.opcionesEjes(), datasets: { bar: { borderRadius: 6, maxBarThickness: 28 } } },
            })
        );
    }

    opcionesEjes() {
        const miles = new Intl.NumberFormat("es-PE", { notation: "compact" });
        return {
            maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            plugins: { legend: { position: "top", align: "end", labels: { usePointStyle: true, boxWidth: 8, boxHeight: 8 } } },
            scales: {
                x: { grid: { display: false } },
                y: { beginAtZero: true, ticks: { callback: (valor) => miles.format(valor) }, grid: { color: "#EEF1F4" } },
            },
        };
    }
}

registry.category("actions").add("ong_tablero", OngTablero);
