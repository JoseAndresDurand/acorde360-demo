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
    grisOscuro: "#5B6472",
};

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
        // En el celular no caben los 25 nombres: ese gráfico muestra solo 10.
        this.celular = window.innerWidth < 768;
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
        // Todos los nombres visibles; los largos se acortan en el eje y salen completos al pasar el cursor.
        const categorias = {
            grid: { display: false },
            ticks: {
                autoSkip: false,
                callback(indice) {
                    const nombre = String(this.getLabelForValue(indice));
                    const maximo = this.chart.width < 420 ? 17 : 32;
                    return nombre.length > maximo ? nombre.slice(0, maximo - 1).trimEnd() + "…" : nombre;
                },
            },
        };
        return {
            maintainAspectRatio: false,
            indexAxis: horizontal ? "y" : "x",
            interaction: { mode: "index", intersect: false },
            plugins: { legend: { position: "top", align: "end", labels: { usePointStyle: true, boxWidth: 8, boxHeight: 8 } } },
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

    // Posiciones de los 10 valores más altos: con muchos núcleos, un gráfico con todos no se lee.
    // La tabla del final sí los muestra a todos.
    primeros(valores) {
        return valores
            .map((_, i) => i)
            .sort((a, b) => valores[b] - valores[a])
            .slice(0, 10);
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

        const alcanzados = g.ninas.map((ninas, i) => ninas + g.ninos[i]);
        const porAlcance = this.celular ? this.primeros(alcanzados) : alcanzados.map((_, i) => i);
        this.nuevo("alcance", {
            type: "bar",
            data: {
                labels: porAlcance.map((i) => celulas[i]),
                datasets: [
                    { label: "Niñas", data: porAlcance.map((i) => g.ninas[i]), backgroundColor: COLORES.lila, stack: "b" },
                    { label: "Niños", data: porAlcance.map((i) => g.ninos[i]), backgroundColor: COLORES.azul, stack: "b" },
                    { label: "Meta", data: porAlcance.map((i) => g.meta[i]), type: "line", borderColor: COLORES.grisOscuro, backgroundColor: COLORES.grisOscuro, borderDash: [6, 4], pointRadius: 4 },
                ],
            },
            options: { ...this.ejes({ x: { stacked: true }, y: { stacked: true } }), datasets: barras },
        });
        this.nuevo("edades", {
            type: "bar",
            data: {
                labels: g.edades,
                datasets: [
                    { label: "Niñas", data: g.edades_ninas, backgroundColor: COLORES.lila },
                    { label: "Niños", data: g.edades_ninos, backgroundColor: COLORES.azul },
                ],
            },
            options: { ...this.ejes(), datasets: barras },
        });
        const porCosto = this.primeros(g.costo);
        this.nuevo("costo", {
            type: "bar",
            data: {
                labels: porCosto.map((i) => celulas[i]),
                datasets: [{ label: "USD por niña o niño", data: porCosto.map((i) => g.costo[i]), backgroundColor: COLORES.verde }],
            },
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
        // Barras y no dona: con siete financiadores los colores se repetían y la leyenda no cabía.
        const donantes = g.donantes
            .map((nombre, i) => ({ nombre, monto: g.donantes_montos[i] }))
            .sort((a, b) => b.monto - a.monto);
        const ejesDonantes = this.ejes({ horizontal: true });
        ejesDonantes.plugins.legend = { display: false };
        this.nuevo("donantes", {
            type: "bar",
            data: {
                labels: donantes.map((d) => d.nombre),
                datasets: [{ label: "Aporte (USD)", data: donantes.map((d) => d.monto), backgroundColor: COLORES.azul }],
            },
            options: { ...ejesDonantes, datasets: { bar: { borderRadius: 6, maxBarThickness: 18 } } },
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
        const porPendientes = this.primeros(g.actividades_pendientes);
        this.nuevo("actividades", {
            type: "bar",
            data: {
                labels: porPendientes.map((i) => celulas[i]),
                datasets: [
                    { label: "Hechas", data: porPendientes.map((i) => g.actividades_hechas[i]), backgroundColor: COLORES.verde },
                    { label: "Pendientes", data: porPendientes.map((i) => g.actividades_pendientes[i]), backgroundColor: COLORES.amarillo },
                ],
            },
            options: { ...this.ejes({ x: { stacked: true }, y: { stacked: true } }), datasets: barras },
        });
    }
}

registry.category("actions").add("ong_impacto", OngImpacto);
