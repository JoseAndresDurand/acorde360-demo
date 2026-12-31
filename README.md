# Odoo-Simulador · Gestión de proyectos financiados y núcleos para ONG en Odoo 19

> *Marca el ritmo de tu gestión, sin fronteras.*

Módulos para **Odoo 19.0 Community** que acompañan a una organización sin fines de lucro en todo el ciclo
del dinero que recibe. Ese dinero llega de financiadores (cooperación internacional, fundaciones,
empresas, gobierno y donantes individuales) y se distribuye a las sedes locales que ejecutan el trabajo,
los **núcleos**. El ciclo va desde el convenio firmado hasta el informe que se devuelve al financiador.

*Odoo-Simulador* es una organización **ficticia** de formación musical (orquestas y coros infantiles) creada
para esta demo; todos los datos son inventados. El repositorio forma parte de mi portafolio como
consultor técnico-funcional de Odoo.

<p align="center">
  <img src="docs/capturas/1-inicio.png" alt="Inicio: cifras de los proyectos vigentes, pagos por mes, proyecto principal y próximos pagos" width="100%">
  <br><em>1 · Ver. La pantalla de inicio responde en segundos cuánto hay, cuánto se pagó, qué falta justificar y qué informe vence.</em>
</p>

<p align="center">
  <img src="docs/capturas/2-nucleo-por-financiador.png" alt="Matriz núcleo × financiador en USD con mapa de calor y dependencia del financiador principal" width="100%">
  <br><em>2 · Distribuir. Cuánto aporta cada financiador a cada núcleo, en USD, y qué núcleos dependen de un solo financiador.</em>
</p>

<p align="center">
  <img src="docs/capturas/3-rendicion-al-financiador.png" alt="Informe PDF de rendición al financiador con distribución por núcleo" width="100%">
  <br><em>3 · Rendir cuentas. El informe al financiador sale con un clic, con las mismas cifras que el sistema.</em>
</p>

## Contenido

- [El problema](#el-problema)
- [Cómo lo resuelve: el flujo](#cómo-lo-resuelve-el-flujo)
- [Para quién es](#para-quién-es)
- [Nivel de la demo](#nivel-de-la-demo)
- [Stack](#stack)
- [Arquitectura](#arquitectura)
- [Multimoneda](#multimoneda)
- [Escalabilidad](#escalabilidad)
- [Seguridad y privacidad](#seguridad-y-privacidad)
- [Calidad](#calidad)
- [Instalación](#instalación)
- [Recorridos de usuario](#recorridos-de-usuario)
- [Desarrollo](#desarrollo)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Licencia](#licencia)

## El problema

Una ONG que vive de la cooperación suele administrar varios proyectos a la vez, cada uno con reglas
distintas, y repartir ese dinero entre muchas sedes. Los dolores típicos:

| Dolor | Qué pasa en la práctica |
|---|---|
| **Cada financiador es un mundo** | Moneda, convenio, rubros permitidos, frecuencia e idioma de los informes distintos. Viven en hojas de cálculo y correos sueltos. |
| **Nadie sabe la cifra del día** | Cuánto se asignó, pagó y justificó por sede se arma a mano y llega tarde a la dirección. |
| **Justificaciones atrasadas** | Las sedes rinden fuera de plazo y nadie lo ve hasta que bloquea el siguiente desembolso o el informe. |
| **Dependencia de un solo financiador** | Si ese financiador no renueva, la sede pierde casi todo su presupuesto, y el riesgo no se ve hasta que ocurre. |
| **Informes armados a mano** | Cada rendición consume días y sus cifras no siempre cuadran con la contabilidad. |
| **Datos de menores** | Los beneficiarios son niñas y niños: guardar de más es un riesgo legal y ético. |

## Cómo lo resuelve: el flujo

La barra lateral sigue el ritmo del dinero, en seis pasos numerados:

```mermaid
flowchart LR
    F([Financiadores]) --> P[1 · Proyectos<br/>convenio, moneda,<br/>condiciones]
    P --> D[2 · Distribución<br/>reparto a núcleos<br/>y por rubro]
    D --> N[3 · Núcleos<br/>actividades<br/>y beneficiarios]
    N --> G[4 · Pagos y<br/>justificaciones<br/>cuotas y alertas]
    G --> I[5 · Impacto<br/>marco lógico<br/>e indicadores]
    I --> R[6 · Rendición<br/>informe PDF]
    R --> F
```

| Paso | Qué resuelve |
|---|---|
| **Inicio** | Cifras de los proyectos vigentes, pagos por mes, justificaciones vencidas e informes por vencer, cada una con un clic hasta el detalle. |
| **1 · Proyectos** | Una ficha por convenio: código, financiador por tipo, monto y moneda, vigencia, fondos restringidos o libres, frecuencia e idioma del informe, condiciones del financiador y **caja** (pagado, comprometido, disponible). |
| **2 · Distribución** | Reparto a los núcleos con control de saldo, presupuesto por rubro y la **matriz núcleo × financiador** con el riesgo de dependencia. |
| **3 · Núcleos** | Cada sede con su código, región, coordinación, actividades, asistencia y alumnos en riesgo de deserción (como cifra del núcleo). |
| **4 · Pagos y justificaciones** | Cuotas `programado → aprobado → pagado → justificado`, plazo de justificación y actividad automática para quien debe rendir. |
| **5 · Impacto** | Marco lógico por resultado (meta, logro, fuente de verificación) y beneficiarios anónimos por núcleo. |
| **6 · Rendición** | Informe PDF al financiador: distribución por núcleo, ejecución por rubro, marco lógico, pagos justificados y condiciones. |

## Para quién es

- **Organizaciones:** ONG y fundaciones medianas que reciben fondos de varios financiadores y ejecutan a
  través de sedes locales. Por ejemplo, redes de escuelas, programas culturales, educativos o de salud.
- **Personas que lo usan:** cada rol ve su parte. La demo trae tres personas ficticias, y el selector
  **«Ver como»** cambia de una a otra sin contraseñas:

| Rol | Persona ficticia | Qué hace |
|---|---|---|
| Dirección | Lucía Paredes | Recibe los proyectos, distribuye entre núcleos, aprueba pagos y justificaciones. |
| Coordinación de núcleo | Francisco Huamán | Ve solo sus núcleos: actividades, beneficiarios y justificaciones. |
| Monitoreo y rendición | Mariana Quispe | Lee todo y prepara los informes para los financiadores. |

## Nivel de la demo

**Demo funcional (prueba de concepto).** El flujo completo funciona de punta a punta con datos ficticios,
reglas de negocio validadas en el servidor y pruebas automáticas. No es todavía un sistema en producción.

| Estado | Área | Módulo |
|---|---|---|
| ✅ | Proyectos financiados: código, convenio, financiador por tipo, multimoneda, próximo informe | `ong_fondos` |
| ✅ | Reparto a núcleos, saldo y matriz núcleo × financiador en USD | `ong_asignaciones` |
| ✅ | Cronograma de pagos con alertas; caja comprometida y disponible | `ong_pagos` |
| ✅ | Actividades, rubros del presupuesto y marco lógico (resultados R1–R5) | `ong_actividades` |
| ✅ | Beneficiarios anónimos por núcleo, asistencia y riesgo de deserción | `ong_beneficiarios` |
| ✅ | Rendición al financiador en PDF | `ong_rendicion` |
| ✅ | Inicio, matriz, impacto, barra lateral por pasos y selector «Ver como» (OWL) | `ong_tablero` |
| ✅ | Identidad visual de la organización ficticia | `ong_marca` |
| ✅ | Escenario de demostración generado por código | `ong_demo_datos` |
| 🔜 | Verificaciones de campo con evidencias | — |
| 🔜 | Trazabilidad contable de cada gasto hasta su proyecto (analítica multiplan) | — |
| 🔜 | Despliegue en un servidor con dominio, HTTPS y respaldos | — |

El diseño de datos y las preguntas abiertas para el cliente están en
[`docs/modelo-datos.md`](docs/modelo-datos.md).

## Stack

| Pieza | Versión | Para qué |
|---|---|---|
| [Odoo Community](https://github.com/odoo/odoo) | 19.0 (imagen oficial, fijada por fecha y digest) | ORM en Python, vistas XML, informes QWeb |
| OWL + Chart.js | Los que trae Odoo 19 | Pantallas propias: Inicio, matriz, impacto, barra lateral |
| PostgreSQL | 16 (imagen oficial, fijada por digest) | Base de datos |
| Docker Compose | v2 | Levanta todo con un comando, igual en cualquier máquina |
| GitHub Codespaces + Cloudflare Tunnel | — | Mostrar la demo en línea sin servidor propio |

Solo Odoo **Community** (LGPL-3): ni código ni dependencias de Odoo Enterprise.

## Arquitectura

Nueve módulos pequeños, cada uno con una responsabilidad, que se apoyan en módulos estándar de Odoo
(`mail` para historial y actividades, `project` para los núcleos):

```mermaid
flowchart BT
    base[base · mail · project<br/>Odoo estándar]
    fondos[ong_fondos<br/>proyectos y financiadores]
    asig[ong_asignaciones<br/>reparto a núcleos]
    pagos[ong_pagos<br/>cuotas y caja]
    act[ong_actividades<br/>rubros y marco lógico]
    benef[ong_beneficiarios<br/>registro anónimo]
    rend[ong_rendicion<br/>informe PDF]
    marca[ong_marca<br/>identidad visual]
    tablero[ong_tablero<br/>pantallas OWL]
    demo[ong_demo_datos<br/>escenario ficticio]
    fondos --> base
    asig --> fondos
    pagos --> asig
    act --> pagos
    benef --> fondos
    rend --> act & benef
    marca --> fondos
    tablero --> rend & marca
    demo --> tablero
```

Principios:

- **Nunca se modifica el núcleo de Odoo.** Todo cambio va por herencia (`_inherit`, `xpath`), así que las
  actualizaciones de Odoo no pisan el trabajo.
- **Orden de decisión:** configuración estándar, luego un módulo [OCA](https://github.com/OCA) maduro y,
  solo al final, desarrollo propio mínimo.
- **Las reglas viven en el servidor.** Montos positivos, saldo que no se excede, estados que no
  retroceden y pagos sin aprobar que no se pagan se validan con restricciones del ORM, no ocultando
  botones.
- **Las cifras se calculan una sola vez.** Las pantallas OWL piden al servidor datos ya agregados y
  respetan los permisos del usuario que mira.
- **Datos de demo como código.** El escenario se genera por código y queda idéntico en cualquier máquina.

## Multimoneda

Los financiadores aportan en su moneda. La demo trae proyectos en **USD, EUR y soles**.

- Cada proyecto guarda su monto en la **moneda original**, y sus asignaciones y pagos heredan esa moneda.
  Nada se convierte por debajo.
- Para comparar, cada asignación guarda además su **equivalente en USD**, calculado con los tipos de
  cambio de Odoo (`res.currency.rate`) a la fecha de la asignación. La matriz núcleo × financiador y el
  Inicio consolidan en esa moneda.
- Las listas **nunca suman monedas distintas**: al agrupar, cada grupo muestra el subtotal de su moneda.
- La ficha y el informe muestran el **tipo de cambio de referencia** (por ejemplo, `1 EUR = 1,10 USD`)
  para quien lee en dólares.

## Escalabilidad

Lo que crece sin tocar código:

- **Más núcleos, financiadores o proyectos:** son registros, no configuraciones. La matriz y los
  tableros se adaptan solos al número de columnas y filas.
- **Más monedas:** basta activarlas en Odoo y cargar su tipo de cambio.
- **Más personas:** se asigna un rol (grupo) y las reglas de registro limitan qué ve cada quien.

Lo que está preparado para crecer:

- **Instalación modular:** una organización que no necesita beneficiarios o marco lógico instala solo
  los módulos que usa.
- **Cálculos guardados:** los equivalentes en USD y el avance de los indicadores se guardan en la base,
  así que los informes no recalculan miles de registros en cada consulta.
- **Varios países:** el camino natural es el modo multiempresa estándar de Odoo, con una empresa por
  país y su moneda local. Está planificado, no implementado.
- **Producción:** Odoo escala con *workers* y PostgreSQL. El siguiente paso es un servidor con proxy
  inverso, HTTPS y respaldos automáticos.

## Seguridad y privacidad

- **Beneficiarios menores de edad:** solo código, núcleo, rango de edad y fechas. Sin nombre, documento,
  fecha de nacimiento ni foto: lo que no se guarda no se filtra.
- **Cada rol ve lo suyo:** grupos de seguridad y **reglas de registro** (`ir.rule`). La coordinación de
  un núcleo no ve los beneficiarios ni las cifras de otros núcleos, ni siquiera en la matriz.
- **Trazabilidad:** monto, estado y financiador quedan en el historial con autor, fecha y valor anterior.
- **Entorno local:** Odoo publicado solo en `127.0.0.1`, PostgreSQL sin puerto expuesto, contraseñas
  generadas en cada máquina y fuera de git, código montado en solo lectura.

## Calidad

- **76 pruebas automáticas** de reglas de negocio, permisos por rol y escenario de demostración.
- Imágenes de Docker fijadas por *digest*: la demo se levanta igual hoy y en un año.
- Convenciones Odoo/OCA: un módulo por carpeta, licencia en cada manifiesto, permisos para todo modelo.

## Instalación

### Opción A · En línea con GitHub Codespaces

1. En GitHub, **Code → Codespaces → Create codespace on main**. El contenedor se prepara solo.
2. En la terminal del Codespace:

   ```bash
   bash scripts/demo-tunel.sh
   ```

   Crea la base `acorde360` con el escenario (unos minutos la primera vez) y muestra un enlace público
   de Cloudflare.
3. Abre el enlace y elige un rol en la portada: no pide contraseña. Para administrar, usa «Acceso técnico»
   con el usuario `admin` y la contraseña de `secrets/admin_password.txt`.

> El enlace del túnel es público mientras el Codespace esté encendido: apágalo al terminar.

### Opción B · En tu máquina con Docker

**Requisitos:** Docker Engine y Docker Compose v2 (en macOS o Windows, Docker Desktop), `git`,
`openssl` y unos 2,5 GB de disco. En Windows, usa WSL o Git Bash.

> Si tu usuario no tiene permiso sobre Docker, antepón `sudo`. En Linux, mejor no agregues tu usuario al
> grupo `docker` (equivale a darle permisos de root).

1. **Clonar:**

   ```bash
   git clone https://github.com/JoseAndresDurand/acorde360-demo.git
   cd acorde360-demo
   ```

2. **Generar las contraseñas locales:**

   ```bash
   openssl rand -hex 24 > secrets/db_password.txt
   cp config/odoo.conf.example config/odoo.conf
   sed -i "s/CAMBIAR/$(openssl rand -hex 24)/" config/odoo.conf
   ```

   `secrets/db_password.txt` es la contraseña de PostgreSQL. `config/odoo.conf` lleva la contraseña
   maestra del gestor de bases (`grep admin_passwd config/odoo.conf`). Ninguno de los dos va a git. En
   macOS: `sed -i '' "s/CAMBIAR/..."`.

3. **Levantar los servicios:**

   ```bash
   docker compose up -d
   docker compose ps
   ```

   Espera a que `db` aparezca como `healthy` y `odoo` como `Up`.

4. **Crear la base:** abre <http://127.0.0.1:8069/web/database/manager>.
   - **Master Password:** la contraseña maestra del paso 2.
   - **Database Name:** `demo`.
   - **Email** y **Password:** el usuario con el que entrarás.
   - **Language:** Español (PE).
   - **Demo data:** sin marcar.

5. **Instalar los módulos y el escenario:**

   ```bash
   docker compose run --rm odoo odoo -d demo -i ong_demo_datos --stop-after-init
   ```

   `ong_demo_datos` depende de todos los módulos `ong_*`, así que este comando instala todo.

6. **Entrar:** <http://127.0.0.1:8069/web/login?db=demo>. Llegas a **Inicio**; con **«Ver como»**
   (arriba a la derecha) recorres la demo como dirección, coordinación de núcleo o monitoreo.

Para apagar: `docker compose down` (la base se conserva). Para borrar todo: `docker compose down -v`.

## Recorridos de usuario

Cada recorrido se sigue paso a paso con el escenario incluido. La barra lateral se minimiza con ☰; en el
celular se usa el menú normal de Odoo.

<details>
<summary><strong>Escenario incluido</strong> (todo ficticio): 11 proyectos, 7 financiadores, 25 núcleos</summary>

Una ONG genérica de formación musical con 25 núcleos en Perú y Bolivia, 7 financiadores de 5 tipos y 11
proyectos en USD, EUR y soles.

| Código | Proyecto | Financiador (tipo) | Monto | Estado |
|---|---|---|---|---|
| PRY-024 | Orquestas Escolares Andinas 2026-2027 | Agencia Boreal de Cooperación (cooperación) | 100 000 USD | Vigente |
| PRY-031 | Coros que Suenan 2026 | Fonds Méridien pour l'Enfance (fundación) | 60 000 EUR | Vigente · informe el 05-01 |
| PRY-018 | Música para Crecer 2026-2027 | Fondo Comunitario Kallpa (fundación) | 180 000 S/ | Vigente |
| PRY-027 | Ensamble Juvenil del Altiplano | Cementos del Altiplano S.A. (empresa) | 120 000 S/ | Vigente |
| PRY-035 | Temporada de Conciertos Barriales | Municipalidad Provincial de Valle Alto (gobierno) | 64 000 S/ | Vigente · próximo informe el 15-05 |
| CAM-001 | Apadrina un Instrumento | Círculo de Amigos de la Música (personas) | 30 000 S/ | Vigente · libre disposición |
| PRY-028 | Semilleros Musicales 2026-2027 | Fundación Aurora del Sur (fundación) | 75 000 EUR | Vigente |
| PRY-033 | Voces de la Amazonía 2026-2027 | Agencia Boreal de Cooperación (cooperación) | 72 000 USD | Vigente |
| PRY-037 | Música en los Barrios 2026-2027 | Cementos del Altiplano S.A. (empresa) | 210 000 S/ | Vigente |
| PRY-040 | Instrumentos para Todos 2027 | Fundación Aurora del Sur (fundación) | 45 000 EUR | Borrador |
| PRY-012 | Coro Comunitario 2025 | Fundación Aurora del Sur (fundación) | 20 000 EUR | Cerrado |

- *Orquestas Escolares Andinas* reparte 35 000 USD a *Núcleo Río Claro*, 30 000 a *Valle Alto* y 20 000
  a *Las Lomas*, y le quedan 15 000 por asignar.
- Hay pagos en todos los estados, y uno de *Núcleo Río Claro* tiene la justificación vencida.
- Unos 1900 beneficiarios anónimos. Cada núcleo registra su asistencia promedio y sus alumnos en riesgo
  de deserción como cifras del núcleo, nunca por alumno.
- Cada proyecto vigente o cerrado trae su marco lógico: R1 Formación musical, R2 Desarrollo
  socioemocional, R3 Familias, R4 Presentaciones y comunidad, R5 Gestión del núcleo.

</details>

<details>
<summary><strong>Proyectos:</strong> registrar, activar, consultar, cerrar, auditar y archivar</summary>

**Registrar el proyecto de un nuevo financiador.** *Como responsable de finanzas, quiero una única fuente
de verdad sobre cuánto dinero llega, en qué moneda y para qué.*

1. **1 · Proyectos → Proyectos → Nuevo.**
2. Código (PRY-0xx), nombre y financiador (escribe un nombre nuevo y elige *Crear*).
3. Monto, moneda, vigencia, frecuencia e idioma del informe y, en la pestaña **Condiciones del
   financiador**, sus condiciones. Guarda: queda en **Borrador**.

El monto debe ser mayor que cero y el fin de vigencia no puede ser anterior al inicio.

**Activar al firmar el convenio.** Abre *Instrumentos para Todos 2027* (borrador) y pulsa **Activar**.
El historial registra quién y cuándo. Solo un borrador puede activarse, y la regla se valida en el
servidor.

**Consultar lo disponible.** En **1 · Proyectos**, filtro **Vigentes**; agrupa por financiador y por
moneda para ver los subtotales sin mezclar monedas.

**Cerrar al terminar.** En un proyecto vigente pulsa **Cerrar**. Un proyecto cerrado no vuelve a
activarse y sus asignaciones ya no se modifican.

**Auditar quién cambió qué.** Cambia el monto de un proyecto: el historial guarda autor, fecha, valor
anterior y valor nuevo. Lo mismo pasa con el nombre, el financiador y el estado.

**Archivar un registro por error.** **⚙ Acciones → Archivar**. Deja de verse sin perder su historial, y
el filtro *Archivados* lo recupera.

</details>

<details>
<summary><strong>Distribución:</strong> asignar a un núcleo, ver la matriz y los fondos de un núcleo</summary>

**Asignar a un núcleo.** *Como responsable de programas, quiero asignar parte de un proyecto y ver al
instante cuánto queda.*

1. Abre *Orquestas Escolares Andinas 2026-2027*, pestaña **Reparto por núcleo**.
2. Agrega una línea de 10 000 para un núcleo. El **saldo por asignar** baja de 15 000 a 5 000.

No se asigna más que el saldo, solo se asigna desde un proyecto vigente, y el monto del proyecto no
puede bajar de lo ya asignado.

**Ver de quién depende cada núcleo.** **2 · Distribución → Núcleo × financiador.** Cada celda abre sus
asignaciones. La columna *Dependencia* marca en naranja los núcleos que reciben el 80 % o más de un mismo
financiador. El botón **Tabla dinámica** abre la vista estándar de Odoo para reagrupar o exportar a
Excel.

**Ver los fondos de un núcleo.** **3 · Núcleos**, abre *Núcleo Río Claro*: el botón **Proyectos**
(arriba a la derecha) lista de dónde viene su presupuesto.

</details>

<details>
<summary><strong>Pagos:</strong> pagar por cuotas, justificar y perseguir lo vencido</summary>

**Pagar por cuotas.** Abre la asignación de *Núcleo Valle Alto*, pestaña **Cronograma de pagos**: una
cuota aprobada y otra programada. En la aprobada pulsa **Registrar pago**. Queda la fecha límite para
justificar (30 días) y aparece la actividad **Justificar pago** para quien debe rendir.

Las cuotas no pueden sumar más que lo asignado, no se paga sin aprobar, y un pago aprobado ya no cambia
de monto ni se elimina.

**Justificar.** En el pago, pestaña **Justificación**: describe en qué se usó, adjunta evidencias con el
clip del historial (boletas, entregas; sin fotos de menores) y pulsa **Marcar justificado**. Sin texto,
no se puede marcar.

**Perseguir lo vencido.** **4 · Pagos y justificaciones → Por justificar**: el pago de *Núcleo Río
Claro* aparece en rojo. Inicio también lo muestra en la tarjeta *Por justificar*.

</details>

<details>
<summary><strong>Impacto y rendición:</strong> beneficiarios anónimos, marco lógico e informe PDF</summary>

**Registrar a un beneficiario sin exponer sus datos.** **5 · Impacto → Beneficiarios → Nuevo:** núcleo,
rango de edad y fecha de ingreso; el código (`BEN-0037`) se asigna solo. Al egresar se desactiva, no se
borra. La coordinación ve solo los beneficiarios de sus núcleos.

**Seguir el marco lógico.** **5 · Impacto → Marco lógico:** indicadores por proyecto y resultado, con
meta, logro, avance y fuente de verificación. En rojo los que van por debajo del 70 %, en verde los que
llegaron a la meta.

**Rendir cuentas al financiador.** Abre *Orquestas Escolares Andinas 2026-2027* y pulsa **Rendición al
financiador**. El PDF trae:

- Encabezado con código, convenio, frecuencia e idioma del informe y tipo de cambio de referencia.
- Distribución por núcleo, con lo pendiente de justificar en rojo.
- Ejecución por rubro.
- Marco lógico con meta, logro y fuente.
- Cada pago con su justificación.
- Condiciones del financiador.

</details>

## Desarrollo

### Aplicar cambios

El contenedor corre con `--dev=reload,qweb,xml`: Odoo recarga Python al guardar y relee las vistas XML.
Al **agregar archivos** o **cambiar un `__manifest__.py`**, reinicia y actualiza el módulo:

```bash
docker compose restart odoo
docker compose run --rm odoo odoo -d demo -u ong_fondos --stop-after-init
```

`-i` instala un módulo por primera vez; `-u` actualiza uno ya instalado.

### Pruebas

En una base desechable, sin tocar `demo`:

```bash
docker compose run --rm odoo odoo -d test_ong -i ong_demo_datos --test-enable \
  --test-tags /ong_fondos,/ong_asignaciones,/ong_pagos,/ong_actividades,/ong_beneficiarios,/ong_rendicion,/ong_tablero,/ong_demo_datos \
  --stop-after-init 2>&1 | grep -E "ERROR|FAIL|tests when loading"
```

- `--test-tags` limita la ejecución a las pruebas de estos módulos. Sin esa opción corren también las del
  núcleo, y las de navegador fallan porque la imagen no trae uno.
- Si la base ya existe con los módulos instalados, `-i` no corre ninguna prueba (`of 0 tests`): usa un
  nombre de base nuevo o `-u`.

### Código de Odoo para consulta

Una copia local del núcleo sirve para buscar cómo resuelve Odoo un problema. Queda fuera de git:

```bash
docker compose cp odoo:/usr/lib/python3/dist-packages/odoo .odoo-src
```

### Logs

```bash
docker compose logs -f odoo
```

## Estructura del repositorio

```
addons/
  ong_fondos/         proyectos financiados y financiadores: modelo, vistas, permisos y pruebas
  ong_asignaciones/   reparto de cada proyecto a núcleos y saldo
  ong_pagos/          cronograma de pagos, alertas de justificación y caja del proyecto
  ong_actividades/    actividades de los núcleos, rubros del presupuesto y marco lógico
  ong_beneficiarios/  beneficiarios anónimos con reglas de acceso por núcleo
  ong_rendicion/      informe PDF de rendición al financiador
  ong_tablero/        pantallas OWL: Inicio, matriz núcleo × financiador, impacto, barra lateral
  ong_marca/          identidad visual: colores, logotipo, ícono y formato de informes
  ong_demo_datos/     escenario ficticio de demostración
.devcontainer/       Codespace para mostrar la demo en línea
config/              odoo.conf.example (odoo.conf real: fuera de git)
secrets/             contraseñas locales (fuera de git)
docs/
  capturas/          imágenes de este README
  modelo-datos.md    diseño de datos y preguntas abiertas
  propuesta-menus.md propuesta de menús por pasos
scripts/
  demo-tunel.sh      levanta la demo y abre un túnel de Cloudflare (Codespaces)
  generar_logo.py    genera el logotipo de la marca ficticia
docker-compose.yml   servicios odoo y db
```

## Licencia

[LGPL-3.0](LICENSE), la misma licencia de los módulos de Odoo Community.
