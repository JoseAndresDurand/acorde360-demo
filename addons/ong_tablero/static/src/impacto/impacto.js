import { Component, onWillStart, onWillUnmount, useEffect, useRef, useState } from "@odoo/owl";
import { loadBundle } from "@web/core/assets";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const COLORES = {
    azul: "#0073D6",
    verde: "#00C59A",
    naranja: "#FF521A",
    amarillo: "#FFC000",
    lila: "#BE7DE6",
    gris: "#D9DEE5",
};
const SERIE = [COLORES.azul, COLORES.verde, COLORES.naranja, COLORES.amarillo, COLORES.lila];

/**
 * Impacto: la "rentabilidad social", global y por núcleo. El servidor calcula todo con los
 * permisos de quien mira (la coordinación ve solo su núcleo); aquí solo se presenta.
 */
export class OngImpacto extends Component {
    static template = "ong_tablero.Impacto";
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = useState({ datos: null, cargando: false });
        this.filtros = { fondo_id: false, celula_id: false, anio: false };
        this.graficos = [];
        this.lienzos = {
            alcance: useRef("alcance"),
            edades: useRef("edades"),
            costo: useRef("costo"),
            ejecucion: useRef("ejecucion"),
            donantes: useRef("donantes"),
            justificacion: useRef("justificacion"),
            actividades: useRef("actividades"),
        };
        onWillStart(async () => {
            await loadBundle("web.chartjs_lib");
            await this.cargar();
        });
        // Cada vez que llegan datos nuevos (por ejemplo, al cambiar un filtro) se redibujan los gráficos.
        useEffect(
            () => {
                this.dibujar();
            },
            () => [this.state.datos]
        );
        onWillUnmount(() => this.limpiar());
    }

    async cargar() {
        this.state.cargando = true;
        this.state.datos = await this.orm.call("ong.tablero", "obtener_impacto", [], { ...this.filtros });
        this.state.cargando = false;
    }

    async filtrar(clave, ev) {
        const valor = ev.target.value;
        this.filtros[clave] = valor ? parseInt(valor) : false;
        await this.cargar();
    }

    corto(nombre) {
        return (nombre || "").replace(/^Núcleo\s+/, "");
    }

    abrirCelula(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "project.project",
            res_id: id,
            views: [[false, "form"]],
        });
    }

    limpiar() {
        this.graficos.forEach((grafico) => grafico.destroy());
        this.graficos = [];
    }

    ejes(extra = {}) {
        const compacto = new Intl.NumberFormat("es-PE", { notation: "compact" });
        // En los gráficos horizontales (indexAxis "y") el eje de valores es x y el de categorías, y.
        const horizontal = extra.horizontal;
        const valores = { beginAtZero: true, ticks: { callback: (v) => compacto.format(v) }, grid: { color: "#EEF1F4" } };
        const categorias = { grid: { display: false } };
        return {
            maintainAspectRatio: false,
            indexAxis: horizontal ? "y" : "x",
            interaction: { mode: "index", intersect: false },
            plugins: { legend: { position: "top", align: "end", labels: { usePointStyle: true, boxWidth: 8 } } },
            scales: {
                x: { ...(horizontal ? valores : categorias), ...(extra.x || {}) },
                y: { ...(horizontal ? categorias : valores), ...(extra.y || {}) },
            },
        };
    }

    nuevo(clave, configuracion) {
        const lienzo = this.lienzos[clave].el;
        if (lienzo) {
            this.graficos.push(new window.Chart(lienzo, configuracion));
        }
    }

    dibujar() {
        this.limpiar();
        const datos = this.state.datos;
        if (!datos) {
            return;
        }
        const Chart = window.Chart;
        Chart.defaults.font = { family: getComputedStyle(document.body).fontFamily, size: 13 };
        Chart.defaults.color = "#3B4250";
        const g = datos.graficos;
        const celulas = g.celulas.map((c) => this.corto(c));
        const barras = { bar: { borderRadius: 6, maxBarThickness: 30 } };

        this.nuevo("alcance", {
            type: "bar",
            data: {
                labels: celulas,
                datasets: [
                    { label: "Niñas", data: g.ninas, backgroundColor: COLORES.naranja, stack: "b" },
                    { label: "Niños", data: g.ninos, backgroundColor: COLORES.azul, stack: "b" },
                    { label: "Meta", data: g.meta, type: "line", borderColor: COLORES.lila, backgroundColor: COLORES.lila, borderDash: [6, 4], pointRadius: 4 },
                ],
            },
            options: { ...this.ejes({ x: { stacked: true }, y: { stacked: true } }), datasets: barras },
        });
        this.nuevo("edades", {
            type: "bar",
            data: {
                labels: g.edades,
                datasets: [
                    { label: "Niñas", data: g.edades_ninas, backgroundColor: COLORES.naranja },
                    { label: "Niños", data: g.edades_ninos, backgroundColor: COLORES.azul },
                ],
            },
            options: { ...this.ejes(), datasets: barras },
        });
        this.nuevo("costo", {
            type: "bar",
            data: { labels: celulas, datasets: [{ label: "USD por niña o niño", data: g.costo, backgroundColor: COLORES.verde }] },
            options: { ...this.ejes({ horizontal: true }), datasets: barras },
        });
        this.nuevo("ejecucion", {
            type: "bar",
            data: {
                labels: g.ejecucion.map((e) => `${e.fondo} (${e.moneda})`),
                datasets: [
                    { label: "% del presupuesto ejecutado", data: g.ejecucion.map((e) => e.ejecutado), backgroundColor: COLORES.azul },
                    { label: "% del tiempo transcurrido", data: g.ejecucion.map((e) => e.tiempo), backgroundColor: COLORES.gris },
                ],
            },
            options: {
                ...this.ejes({ horizontal: true, x: { min: 0, max: 100 } }),
                datasets: { bar: { borderRadius: 6, maxBarThickness: 18 } },
            },
        });
        this.nuevo("donantes", {
            type: "doughnut",
            data: {
                labels: g.donantes,
                datasets: [{ data: g.donantes_montos, backgroundColor: g.donantes.map((_, i) => SERIE[i % SERIE.length]), borderWidth: 3, borderColor: "#FFFFFF" }],
            },
            options: { cutout: "62%", maintainAspectRatio: false, plugins: { legend: { position: "bottom", labels: { usePointStyle: true, boxWidth: 8 } } } },
        });
        this.nuevo("justificacion", {
            type: "bar",
            data: {
                labels: g.justificacion.meses,
                datasets: [
                    { label: "Pagado (USD)", data: g.justificacion.pagado, backgroundColor: "rgba(0, 115, 214, 0.25)" },
                    { label: "Ya justificado (USD)", data: g.justificacion.justificado, backgroundColor: COLORES.verde },
                ],
            },
            options: { ...this.ejes(), datasets: barras },
        });
        this.nuevo("actividades", {
            type: "bar",
            data: {
                labels: celulas,
                datasets: [
                    { label: "Hechas", data: g.actividades_hechas, backgroundColor: COLORES.verde },
                    { label: "Pendientes", data: g.actividades_pendientes, backgroundColor: COLORES.amarillo },
                ],
            },
            options: { ...this.ejes({ x: { stacked: true }, y: { stacked: true } }), datasets: barras },
        });
    }
}

registry.category("actions").add("ong_impacto", OngImpacto);
