# Odoo 19 · Gestión de proyectos financiados y núcleos para ONG

Módulos para **Odoo 19.0 Community** que modelan el ciclo de una organización sin fines de lucro que
recibe fondos de financiadores (cooperación, fundaciones, empresas, gobierno y donantes individuales) y
los distribuye a sus sedes locales, los **núcleos**: desde el registro del proyecto financiado y su
convenio hasta el marco lógico y la rendición de cuentas al financiador.

Vocabulario: **proyecto** = lo que financia un financiador bajo un convenio (en el código, `ong.fondo`);
**núcleo** = sede local que ejecuta (en Odoo, un `project.project`); **rubro** = línea del presupuesto
del proyecto (`ong.partida`).

Todo el proyecto corre en local con Docker, se instala con unos pocos comandos y trae un escenario de
datos **ficticio** para recorrerlo de inmediato.

- [Estado del proyecto](#estado-del-proyecto)
- [Stack](#stack)
- [Instalación](#instalación)
- [Recorrido por la aplicación](#recorrido-por-la-aplicación)
- [Recorridos de usuario](#recorridos-de-usuario)
- [Desarrollo](#desarrollo)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Licencia](#licencia)

## Estado del proyecto

| Área | Módulo | Estado |
|---|---|---|
| Proyectos financiados: código, convenio, financiador por tipo, multimoneda, próximo informe | `ong_fondos` | ✅ Disponible |
| Escenario de demostración con datos ficticios | `ong_demo_datos` | ✅ Disponible |
| Asignación de cada proyecto a núcleos, saldo y matriz núcleo × financiador en USD | `ong_asignaciones` | ✅ Disponible |
| Beneficiarios anónimos por núcleo (código, rango de edad; sin nombres ni fotos), asistencia y riesgo de deserción | `ong_beneficiarios` |
| Actividades, rubros del presupuesto y marco lógico (resultados R1–R5 con meta, logro y fuente) | `ong_actividades` | ✅ Disponible |
| Verificaciones y monitoreo con evidencias | — | 🔜 Planificado |
| Cronograma de pagos: programado → aprobado → pagado → justificado, con alertas; caja comprometida y disponible | `ong_pagos` | ✅ Disponible |
| Trazabilidad contable de cada gasto hasta su proyecto (analítica multiplan) | — | 🔜 Planificado |
| Rendición al financiador en PDF (convenio, rubros, marco lógico, pagos justificados) | `ong_rendicion` | ✅ Disponible |
| Tablero de inicio: cifras, informes por vencer, gráficos, próximos pagos y justificaciones pendientes | `ong_tablero` | ✅ Disponible |
| Identidad visual de la organización ficticia *Acorde360* (colores, logotipo, informes) | `ong_marca` | ✅ Disponible |

El diseño de datos y las decisiones pendientes están en [`docs/modelo-datos.md`](docs/modelo-datos.md).

## Stack

| Pieza | Versión | Para qué |
|---|---|---|
| [Odoo Community](https://github.com/odoo/odoo) | 19.0 (imagen oficial, fijada por fecha y digest) | ERP: ORM en Python, vistas en XML, interfaz web |
| PostgreSQL | 16 (imagen oficial, fijada por digest) | Base de datos |
| Docker Engine + Docker Compose | Compose v2 | Levanta los dos servicios sin instalar nada más |

```
Navegador ──► 127.0.0.1:8069 ──► contenedor odoo ──► contenedor db (PostgreSQL)
                                   │                   red interna, sin salida a internet
                                   └─ ./addons montado en solo lectura
```

Medidas de seguridad del entorno local:

- Odoo publicado solo en `127.0.0.1`: no es accesible desde otras máquinas de la red.
- PostgreSQL sin puerto publicado.
- Contraseñas generadas en cada máquina y fuera de git (`secrets/`, `config/odoo.conf`).
- Código de los módulos montado en solo lectura dentro del contenedor.

## Instalación

### Requisitos

- **Docker Engine y Docker Compose v2.** En Linux, desde el gestor de paquetes de tu distribución. En
  macOS o Windows, Docker Desktop.
- **git** y **openssl**. En Windows, usa WSL o Git Bash para los comandos de abajo.
- Unos **2,5 GB** de disco para las imágenes.

> Los comandos usan `docker compose`. Si tu usuario no tiene permiso sobre Docker, antepón `sudo`.
>
> Recomendación de seguridad en Linux: no agregues tu usuario al grupo `docker` (equivale a darle
> permisos de root); usa `sudo`. Si solo usas Docker para este proyecto, no lo habilites al arranque:
> actívalo al empezar (`sudo systemctl start docker`) y apágalo al terminar
> (`sudo systemctl stop docker.socket docker containerd`).

### 1. Clonar

```bash
git clone https://github.com/JoseAndresDurand/odoo-ong-demo.git
cd odoo-ong-demo
```

### 2. Generar las contraseñas locales

```bash
openssl rand -hex 24 > secrets/db_password.txt
cp config/odoo.conf.example config/odoo.conf
sed -i "s/CAMBIAR/$(openssl rand -hex 24)/" config/odoo.conf
```

- `secrets/db_password.txt`: contraseña de PostgreSQL. Nunca se sube a git.
- `config/odoo.conf`: configuración de Odoo con la **contraseña maestra** del gestor de bases.
  Para verla: `grep admin_passwd config/odoo.conf`.

> En macOS, `sed -i` necesita un argumento vacío: `sed -i '' "s/CAMBIAR/..."`.

### 3. Levantar los servicios

```bash
docker compose up -d
docker compose ps
```

Espera a que `db` aparezca como `healthy` y `odoo` como `Up`.

### 4. Crear la base de datos

1. Abre <http://127.0.0.1:8069/web/database/manager>.
2. Completa el formulario:
   - **Master Password:** la contraseña maestra del paso 2.
   - **Database Name:** `demo`.
   - **Email:** el usuario con el que entrarás, por ejemplo `admin@example.com`. No dejes espacios
     antes ni después.
   - **Password:** la contraseña de ese usuario.
   - **Language:** Español (PE) u otro. **Country:** Perú u otro.
   - **Demo data:** sin marcar. El escenario del proyecto se carga en el paso 5.
3. Pulsa **Create**.

### 5. Instalar los módulos

```bash
docker compose run --rm odoo odoo -d demo -i ong_demo_datos --stop-after-init
```

`ong_demo_datos` depende de todos los módulos `ong_*` (y estos instalan Proyecto y Conversaciones),
así que este comando instala todo y carga el escenario ficticio.

### 6. Entrar

Abre <http://127.0.0.1:8069/web/login?db=demo> e ingresa con el email y la contraseña del paso 4.

Entras como *Lucía Paredes* (usuaria ficticia de la organización *Acorde360*, en hora de Perú) y llegas al
**Tablero**.

### Apagar y volver a levantar

```bash
docker compose down     # apaga los contenedores; la base de datos se conserva
docker compose up -d    # los vuelve a levantar
```

Para borrar todo, incluidas las bases de datos: `docker compose down -v`.

## Recorrido por la aplicación

Desde el menú de aplicaciones (la cuadrícula arriba a la izquierda), entra a **ONG**.

En pantallas grandes, la navegación está en una **barra lateral fija** (se minimiza con el botón ☰ y
recuerda la elección). Abajo muestra a la persona conectada, su rol, *Mi perfil* y *Cerrar sesión*. La
barra superior solo tiene el **buscador** (proyectos por nombre, código o financiador, núcleos y códigos de
beneficiarios, según los permisos de cada quien) y las notificaciones. En el celular se mantiene el
menú normal de Odoo.

| Menú | Qué hay |
|---|---|
| **ONG → Tablero** | La pantalla de inicio: cifras de los proyectos vigentes, informes al financiador por vencer, pagos por mes, distribución del proyecto principal, próximos pagos, beneficiarios por núcleo y justificaciones pendientes |
| **ONG → Proyectos → Proyectos** | La lista de proyectos con código, financiador, monto, moneda, vigencia, próximo informe y estado |
| **ONG → Proyectos → Asignaciones** | Todas las asignaciones de cada proyecto a los núcleos, agrupadas por proyecto; y la matriz núcleo × financiador en USD |
| **ONG → Pagos → Cronograma de pagos** | Los pagos a los núcleos, agrupados por núcleo, con su estado y plazo de justificación |
| **ONG → Beneficiarios** | Los beneficiarios anónimos, agrupados por núcleo, con vista de gráfico |
| **Proyecto** (app de Odoo) | Los núcleos: cada proyecto de Odoo es un núcleo que recibe dinero de uno o más proyectos financiados |

**En la lista:**

- Los colores indican el estado: azul para borrador, verde para vigente, gris para cerrado.
- **Filtros:** *Vigentes* y *Archivados*.
- **Agrupar por:** *Financiador* y *Estado*. Para comparar montos, agrupa también por moneda: cada grupo
  muestra su subtotal y no se mezclan monedas distintas.
- La búsqueda encuentra por nombre o código del proyecto, o por financiador.

**En el formulario de un proyecto:**

- **Encabezado:** los botones **Activar** y **Cerrar**, más la barra de estado.
- **Cuerpo:** código, financiador, convenio, origen, monto y moneda (con su tipo de cambio a USD), fondos
  restringidos o de libre disposición, vigencia, frecuencia e idioma de los informes, **próximo informe**,
  **monto asignado**, **saldo** y la **caja** (pagado, comprometido y disponible).
- **Pestaña "Asignaciones":** las asignaciones del proyecto a cada núcleo, con su total. Solo se puede
  editar mientras el proyecto está vigente.
- **Pestañas "Rubros" y "Marco lógico":** el presupuesto por rubro y los indicadores por resultado.
- **Pestaña "Condiciones del financiador":** rubros permitidos, plazos de rendición, idioma, etc.
- **Panel derecho (chatter):** historial de cambios, mensajes y actividades.

**Escenario incluido** (todo ficticio):

Una ONG genérica de formación musical (orquestas y coros infantiles y juveniles) con 12 núcleos, 7
financiadores de 5 tipos y 8 proyectos en USD, EUR y soles.

| Código | Proyecto | Financiador (tipo) | Monto | Estado |
|---|---|---|---|---|
| PRY-024 | Orquestas Escolares Andinas 2026-2027 | Agencia Boreal de Cooperación (cooperación) | 100 000 USD | Vigente |
| PRY-031 | Coros que Suenan 2026 | Fonds Méridien pour l'Enfance (fundación) | 60 000 EUR | Vigente · informe el 23-12 |
| PRY-018 | Música para Crecer 2026-2027 | Fondo Comunitario Kallpa (fundación) | 180 000 S/ | Vigente |
| PRY-027 | Ensamble Juvenil del Altiplano | Cementos del Altiplano S.A. (empresa) | 120 000 S/ | Vigente |
| PRY-035 | Temporada de Conciertos Barriales | Municipalidad Provincial de Valle Alto (gobierno) | 64 000 S/ | Vigente · informe el 30-12 |
| CAM-001 | Apadrina un Instrumento | Amigos de Acorde360 (personas) | 30 000 S/ | Vigente · libre disposición |
| PRY-040 | Instrumentos para Todos 2027 | Fundación Aurora del Sur (fundación) | 45 000 EUR | Borrador |
| PRY-012 | Coro Comunitario 2025 | Fundación Aurora del Sur (fundación) | 20 000 EUR | Cerrado |

| Núcleo | Asignado desde *Orquestas Escolares Andinas 2026-2027* |
|---|---|
| Núcleo Río Claro | 35 000 USD |
| Núcleo Valle Alto | 30 000 USD |
| Núcleo Las Lomas | 20 000 USD |

Del proyecto vigente quedan 15 000 USD de saldo por asignar.

Cada asignación tiene su cronograma de pagos: hay al menos un pago en cada estado, y uno de *Núcleo Río
Claro* tiene la justificación vencida.

Hay unos 970 beneficiarios anónimos (114 en *Núcleo Río Claro*, 99 en *Valle Alto*, 66 en *Las Lomas*…).
Cada núcleo registra además su asistencia promedio y cuántos alumnos están en riesgo de deserción, como
cifras del núcleo y nunca por alumno. Cada proyecto vigente o cerrado trae su marco lógico (R1 Formación
musical, R2 Desarrollo socioemocional, R3 Familias, R4 Presentaciones y comunidad, R5 Gestión del núcleo).

## Recorridos de usuario

Cada recorrido se puede seguir paso a paso en la aplicación con el escenario incluido.

### 1. Registrar el proyecto de un nuevo financiador

*Como responsable de finanzas, quiero registrar el proyecto comprometido por un financiador para tener una
única fuente de verdad sobre cuánto dinero llega, en qué moneda y para qué.*

1. **ONG → Proyectos → Nuevo.**
2. Escribe el código (PRY-0xx) y el nombre del proyecto. En **Financiador**, escribe un nombre nuevo y elige *Crear*.
3. Indica el monto, la moneda y la vigencia. En **Condiciones del financiador**, anota las condiciones del financiador.
4. Guarda. El proyecto queda en **Borrador**.

**Validaciones:** el monto debe ser mayor que cero y el fin de vigencia no puede ser anterior al inicio.
Si no se cumplen, el proyecto no se guarda.

### 2. Activar un proyecto cuando se firma el convenio

*Como responsable de finanzas, quiero marcar el proyecto como vigente para que el equipo sepa que ya puede
asignarse.*

1. Abre **Instrumentos para Todos 2027**, que está en borrador.
2. Pulsa **Activar**. El estado pasa a **Vigente** y el chatter registra quién lo hizo y cuándo.

Solo un proyecto en borrador puede activarse. La regla se valida en el servidor, no solo ocultando el botón.

### 3. Consultar los proyectos disponibles

*Como dirección, quiero ver de un vistazo cuánto tenemos vigente por financiador y por moneda.*

1. **ONG → Proyectos**, filtro **Vigentes**.
2. **Agrupar por → Financiador**, y luego por moneda, para ver los subtotales.

### 4. Cerrar un proyecto al terminar su vigencia

*Como responsable de finanzas, quiero cerrar un proyecto ya rendido para que nadie lo use por error.*

1. Abre un proyecto **Vigente** y pulsa **Cerrar**.
2. Un proyecto cerrado no puede volver a activarse.

### 5. Auditar quién cambió qué

*Como auditor o financiador, quiero saber quién modificó el monto o el estado de un proyecto y cuándo.*

1. Abre cualquier proyecto y cambia su monto.
2. En el chatter queda el registro con autor, fecha, valor anterior y valor nuevo. Lo mismo ocurre con
   el nombre, el financiador y el estado.

### 6. Archivar un proyecto

*Como administrador, quiero sacar de la vista un proyecto registrado por error sin perder su historial.*

1. En el formulario, menú **⚙ Acciones → Archivar**.
2. El proyecto deja de aparecer en la lista. Con el filtro **Archivados** se puede ver y restaurar.

### 7. Asignar un proyecto a un núcleo

*Como responsable de programas, quiero asignar parte de un proyecto vigente a un núcleo y ver al instante
cuánto queda por asignar.*

1. Abre **Orquestas Escolares Andinas 2026-2027**, pestaña **Asignaciones**.
2. Agrega una línea: núcleo, monto (por ejemplo 10 000), fecha y concepto. Guarda.
3. El **saldo** baja de 15 000 a 5 000, en el formulario y en la lista de proyectos.

**Validaciones:**

- No se puede asignar más que el saldo disponible: con 20 000 sobre un saldo de 15 000, el registro no
  se guarda.
- Solo se asigna desde un proyecto **vigente**. En un proyecto en borrador o cerrado la pestaña es de solo lectura.
- Tampoco se puede reducir el monto de un proyecto por debajo de lo ya asignado.
- Un proyecto con asignaciones no puede cambiar de moneda, y las asignaciones de un proyecto cerrado ya no
  se modifican.

### 8. Ver qué proyectos financian un núcleo

*Como coordinador de un núcleo, quiero saber de qué proyectos viene mi presupuesto.*

1. **Proyecto**, y en la tarjeta de *Núcleo Río Claro* abre el menú **⋮ → Ajustes**.
2. Arriba a la derecha, el botón **Proyectos asignados** muestra cuántas asignaciones tiene. Al pulsarlo se
   abre la lista, y desde ahí se puede crear una nueva con el núcleo ya elegido.

### 9. Revisar la distribución de un proyecto

*Como dirección, quiero ver cómo se repartió cada proyecto entre los núcleos.*

1. **ONG → Proyectos → Asignaciones.** La lista viene agrupada por proyecto.
2. **Agrupar por → Núcleo** para verlo desde el lado de los proyectos.

### 10. Pagar a un núcleo por cuotas

*Como responsable de finanzas, quiero programar los pagos de cada asignación y registrar cuándo se
aprueban y se pagan.*

1. **ONG → Proyectos → Asignaciones**, abre la de *Núcleo Valle Alto*.
2. Pestaña **Cronograma de pagos**: dos cuotas de 15 000, una aprobada y otra programada.
3. Abre la cuota aprobada y pulsa **Registrar pago**. Queda la fecha de pago y la fecha límite para
   justificar (30 días después).
4. En el reloj de la barra superior aparece la actividad **Justificar pago**.

**Validaciones:**

- Las cuotas no pueden sumar más que lo asignado, y la asignación no puede bajar de lo programado.
- No se paga sin aprobar, y solo se aprueba o paga con cargo a un proyecto vigente.
- Un pago aprobado ya no cambia de monto ni de asignación, y no se puede eliminar.
- Al agregar cuotas que superan lo asignado, el aviso aparece de inmediato y *Por programar* se pone en rojo.

### 11. Justificar un pago

*Como responsable de un núcleo, quiero rendir cuentas de un pago recibido con un texto y sus evidencias.*

1. Abre el pago recién registrado, pestaña **Justificación**: describe en qué se usó.
2. Adjunta las evidencias con el clip del chatter (boletas, fotos de entregas; sin fotos de menores).
3. Pulsa **Marcar justificado**. La actividad se cierra y queda en el historial.

Sin texto de justificación, el pago no puede marcarse como justificado.

### 12. Perseguir las justificaciones vencidas

*Como dirección, quiero saber qué núcleos no han rendido cuentas a tiempo antes de aprobar un nuevo pago.*

1. **ONG → Pagos → Cronograma de pagos**, filtro **Justificación vencida**.
2. El pago de octubre de *Núcleo Río Claro* aparece en rojo. Su actividad también está en rojo en el reloj.

### 13. Registrar a un beneficiario sin exponer sus datos

*Como coordinadora de un núcleo, quiero registrar a cada niña o niño que atendemos para informar cuántos
son, sin guardar datos que los identifiquen.*

1. **ONG → Beneficiarios → Nuevo.**
2. Elige el núcleo, el rango de edad y la fecha de ingreso. El código (`BEN-0037`) se asigna solo.
3. No hay campos de nombre, documento, fecha de nacimiento, foto ni notas: lo que no se guarda no se filtra.
4. Cuando el beneficiario egresa, desactívalo: deja de contarse pero no se borra.

**Quién ve qué:** el grupo *Coordinación de núcleo* ve solo los beneficiarios de los núcleos que dirige;
*Dirección* ve todos. Un usuario sin estos grupos no ve ninguno, pero el número de beneficiarios
sí aparece en el botón **Beneficiarios** de cada núcleo (es una cifra agregada).

### 14. Rendir cuentas al financiador

*Como responsable de monitoreo y rendición, quiero enviar al financiador un informe de qué se hizo con su dinero sin
armarlo a mano en una hoja de cálculo.*

1. **ONG → Proyectos**, abre *Orquestas Escolares Andinas 2026-2027*.
2. Pulsa **Rendición al financiador** (también está en el menú **Imprimir**).
3. El PDF muestra el monto, lo pagado, lo justificado y los beneficiarios; la distribución por núcleo con
   lo pendiente de justificar en rojo; la ejecución por rubro; el marco lógico con meta, logro y fuente de
   verificación; cada pago con su justificación; y las condiciones del financiador. El encabezado trae el
   código, el convenio, la frecuencia e idioma del informe y el tipo de cambio de referencia.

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

Las pruebas corren en una base desechable (`test_ong`), sin tocar `demo`:

```bash
docker compose run --rm odoo odoo -d test_ong -i ong_fondos --test-enable --test-tags /ong_fondos --stop-after-init 2>&1 | grep -E "ong_fondos|ERROR|FAIL|tests"
```

- `--test-tags /ong_fondos` limita la ejecución a las pruebas de ese módulo. Sin esa opción corren
  también las de sus dependencias, y las pruebas de navegador del núcleo fallan porque la imagen no trae
  un navegador.
- Si el módulo ya está instalado en `test_ong`, usa `-u` en vez de `-i`. Con `-i` sobre un módulo
  instalado no corre ninguna prueba y el resultado dice `of 0 tests`.

### Una base para experimentar

Para probar sin tocar `demo`, crea una segunda base (por ejemplo `practica`) **con** los datos de
demostración de Odoo marcados. Para tener las dos abiertas a la vez en el navegador, usa
`127.0.0.1:8069` para una y `localhost:8069` para la otra: cada nombre guarda su propia sesión.

### Código de Odoo para consulta

Una copia local del núcleo sirve para buscar cómo resuelve Odoo un problema. Queda fuera de git
(`.odoo-src/` está en `.gitignore`):

```bash
docker compose cp odoo:/usr/lib/python3/dist-packages/odoo .odoo-src
```

### Logs

```bash
docker compose logs -f odoo
```

### Convenciones

- Solo **Odoo Community**: sin código ni dependencias de Odoo Enterprise.
- **No se modifica el núcleo:** todo cambio va por herencia (`_inherit`, `xpath`).
- Orden de decisión: configuración estándar → módulo [OCA](https://github.com/OCA) maduro → desarrollo
  propio mínimo.
- Un módulo por carpeta en `addons/`, con prefijo `ong_`, `security/ir.model.access.csv` para todo modelo
  y pruebas en `tests/`.
- Los datos de demostración son código (XML), nunca se cargan a mano, y son siempre ficticios.

## Estructura del repositorio

```
addons/
  ong_fondos/         proyectos financiados y financiadores: modelo, vistas, menús, permisos y pruebas
  ong_asignaciones/   asignación de cada proyecto a núcleos, saldo y matriz núcleo × financiador
  ong_actividades/    actividades de los núcleos, rubros del presupuesto y marco lógico
  ong_pagos/          cronograma de pagos, alertas de justificación y caja del proyecto
  ong_beneficiarios/  beneficiarios anónimos con reglas de acceso por núcleo
  ong_rendicion/      informe PDF de rendición al financiador
  ong_tablero/        tablero de inicio (acción de cliente OWL + Chart.js)
  ong_marca/          identidad visual: colores, logotipo, ícono y formato de informes
  ong_demo_datos/     escenario ficticio de demostración
config/              odoo.conf.example (odoo.conf real: fuera de git)
secrets/             contraseña de PostgreSQL (fuera de git)
docs/
  modelo-datos.md    diseño de datos y preguntas abiertas
scripts/
  generar_logo.py    genera el logotipo y el isotipo de la marca ficticia
docker-compose.yml   servicios odoo y db
```

## Licencia

[LGPL-3.0](LICENSE), la misma licencia de los módulos de Odoo Community.
