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
    gris: "#D9DEE5",
};
const SERIE = [COLORES.azul, COLORES.verde, COLORES.naranja, COLORES.amarillo, COLORES.lila];

// Accesos de la barra lateral: texto claro + ícono, nada solo con íconos.
const MENU = [
    { clave: "tablero", texto: "Tablero", icono: "fa-th-large", color: "azul" },
    { clave: "fondos", texto: "Fondos", icono: "fa-university", color: "azul", accion: "ong_fondos.ong_fondo_action" },
    {
        clave: "asignaciones",
        texto: "Asignaciones",
        icono: "fa-random",
        color: "verde",
        accion: "ong_asignaciones.ong_asignacion_action",
    },
    { clave: "pagos", texto: "Pagos", icono: "fa-calendar-check-o", color: "naranja", accion: "ong_pagos.ong_pago_action" },
    {
        clave: "beneficiarios",
        texto: "Beneficiarios",
        icono: "fa-child",
        color: "amarillo",
        accion: "ong_beneficiarios.ong_beneficiario_action",
    },
    { clave: "celulas", texto: "Células", icono: "fa-users", color: "lila", accion: "project.open_view_project_all" },
];

export class OngTablero extends Component {
    static template = "ong_tablero.Tablero";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.menu = MENU;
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

    get iniciales() {
        return (this.state.datos.usuario.nombre || "?")
            .split(" ")
            .map((parte) => parte[0])
            .slice(0, 2)
            .join("");
    }

    get maxBeneficiarios() {
        return Math.max(1, ...this.state.datos.por_celula.map((fila) => fila.beneficiarios));
    }

    // "Célula Río Claro" → "Río Claro": en tarjetas angostas el prefijo solo ocupa espacio.
    corto(nombre) {
        return (nombre || "").replace(/^Célula\s+/, "");
    }

    colorSerie(indice) {
        return SERIE[indice % SERIE.length];
    }

    // --- Navegación ---------------------------------------------------------------

    abrir(item) {
        if (item.accion) {
            this.action.doAction(item.accion);
        }
    }

    abrirPago(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "ong.pago",
            res_id: id,
            views: [[false, "form"]],
        });
    }

    abrirPagosVencidos() {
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
                            backgroundColor: "rgba(255, 82, 26, 0.75)",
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
                            backgroundColor: datos.distribucion.valores.map((_, i) =>
                                i === datos.distribucion.valores.length - 1 ? COLORES.gris : this.colorSerie(i)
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

        this.graficos.push(
            new Chart(this.lienzoCelulas.el, {
                type: "bar",
                data: {
                    labels: datos.por_celula.map((fila) => this.corto(fila.celula)),
                    datasets: [
                        { label: "Asignado", data: datos.por_celula.map((f) => f.asignado), backgroundColor: COLORES.azul },
                        { label: "Pagado", data: datos.por_celula.map((f) => f.pagado), backgroundColor: COLORES.verde },
                        {
                            label: "Justificado",
                            data: datos.por_celula.map((f) => f.justificado),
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
            plugins: { legend: { position: "top", align: "end", labels: { usePointStyle: true, boxWidth: 8 } } },
            scales: {
                x: { grid: { display: false } },
                y: { beginAtZero: true, ticks: { callback: (valor) => miles.format(valor) }, grid: { color: "#EEF1F4" } },
            },
        };
    }
}

registry.category("actions").add("ong_tablero", OngTablero);
