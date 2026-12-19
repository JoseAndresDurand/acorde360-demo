# Propuesta de menús: el ritmo de la gestión (v2, para iterar)

## La idea

La gestión de una ONG sigue el recorrido del dinero hasta el impacto, de arriba hacia abajo:

```
Llega el proyecto → se distribuye a los núcleos → ejecutan actividades → rinden sus pagos → se ve a quién llegó
```

El menú sigue ese mismo orden. Cada paso es un **compás numerado**, como una partitura que se lee de
izquierda a derecha: así se cumple "Marca el ritmo de tu gestión". Quien abre el sistema por primera vez
entiende dónde está y qué viene después, sin capacitación. La audiencia es de 30 a 60 años, así que
preferimos verbos y preguntas a nombres técnicos.

En una ONG la rentabilidad es social: el último compás no muestra utilidad en dinero, muestra **a quién
llegó el dinero**. "Sin fronteras" significa varios financiadores, varias monedas, núcleos en distintos
lugares y acceso desde cualquier dispositivo.

## Estructura propuesta

| # | Menú (barra lateral) | Submenús | Pregunta que responde | Voz del cliente | Hoy |
|---|---|---|---|---|---|
| — | **Inicio** | — | ¿Cómo vamos? | "Lo primero que quiero ver en la mañana es si algo se atrasó." | Tablero |
| 1 | **Proyectos** | Proyectos · Financiadores | ¿Cuánto llegó, de quién y con qué condiciones? | "La agencia nos aprobó 100 mil dólares para educación rural, pero solo para materiales y docentes." | Proyectos |
| 2 | **Distribución** | Asignaciones por núcleo | ¿Cuánto le toca a cada núcleo y cuánto queda? | "A Río Claro le damos 35 mil; todavía nos quedan 15 mil sin asignar." | Asignaciones |
| 3 | **Núcleos** | Núcleos · Actividades | ¿Qué está haciendo cada núcleo con su dinero? | "Valle Alto ya compró los cuadernos; falta la capacitación docente de marzo." | Núcleos (sin actividades) |
| 4 | **Pagos y justificaciones** | Cronograma · Por justificar · Seguimiento | ¿Qué se pagó y qué falta sustentar? | "Le pagamos a Río Claro en octubre y todavía no nos manda las boletas." | Pagos |
| 5 | **Impacto** | Beneficiarios · Impacto por núcleo | ¿A quién llegó el dinero? | "Con 35 mil dólares atendimos a 14 niñas y niños en Río Claro." | Beneficiarios |
| 6 | **Rendición** | Informe al financiador | ¿Cómo se lo cuento al financiador? | "La agencia me pide el informe del semestre para el viernes." | Botón dentro del proyecto |
| — | Herramientas | Conversaciones · Ajustes | — | — | Igual |

### Por qué cada cambio

1. **"Asignaciones" pasa a llamarse "Distribución".** Es el verbo del flujo ("se distribuye a los núcleos").
   "Asignación" queda como nombre del registro.
2. **Núcleos sube al paso 3 y gana "Actividades".** Hoy los núcleos están al final, pero son el corazón de
   la ejecución. Las actividades son las tareas del proyecto que ya trae Odoo (`project.task`): no hay
   modelo nuevo. Hoy la demo no tiene ninguna actividad cargada.
3. **"Pagos y justificaciones" (paso 4, casi al final).** Quien quiere justificar un pago va a este paso
   porque ocurre después de ejecutar. Tiene tres vistas:
   - **Cronograma:** la lista actual.
   - **Por justificar:** solo los pagados cuyo plazo corre, ordenados por vencimiento. Es la bandeja de
     trabajo del núcleo.
   - **Seguimiento:** un tablero kanban por estado (Programado → Aprobado → Pagado → Justificado), para
     ver de un vistazo en qué paso está cada pago.
4. **Tracking dentro del pago.** Al abrir un pago se ve:
   - la barra de estados arriba (ya existe);
   - una **línea de tiempo**: programado el 1/10 → pagado el 2/10 → plazo hasta el 1/11 → justificado el ...,
     con los días que faltan o los días de atraso en color;
   - el historial y las evidencias adjuntas en el chatter (boletas, fotos de entrega).
5. **"Beneficiarios" pasa a "Impacto".** Mostrar personas es la "rentabilidad social". Se añade una vista
   de impacto por núcleo: monto pagado, beneficiarios, costo por beneficiario y % justificado.
6. **"Rendición" es su propio paso.** Hoy el PDF se esconde en un botón del proyecto. Como menú, cierra el
   ciclo: el financiador recibe la historia completa.
7. **El menú de Odoo (celular y barra superior) usa el mismo orden** que la barra lateral. Así el usuario
   ve una sola estructura en cualquier pantalla.

### Quién ve qué

| Paso | Dirección | Coordinación de núcleo |
|---|---|---|
| Inicio | Toda la ONG | Solo su núcleo |
| 1 Proyectos | Crea y edita | Solo lectura (o no lo ve: pregunta abierta) |
| 2 Distribución | Crea y edita | Ve lo asignado a su núcleo |
| 3 Núcleos | Todos | El suyo: registra actividades |
| 4 Pagos | Aprueba y paga | Justifica y adjunta evidencias |
| 5 Impacto | Todo | Registra sus beneficiarios |
| 6 Rendición | Genera el PDF | No lo ve |

## Recorrido de la demo con este menú

"Llegaron 100 mil dólares de una agencia" (1) → "los repartimos entre tres núcleos" (2) → "Valle Alto
compró los cuadernos" (3) → "Río Claro no justificó a tiempo: aquí está en rojo y aquí su historial" (4) →
"llegamos a 36 niñas y niños" (5) → "y este es el informe para la agencia" (6).

## Decisiones de la iteración 1

- Nombres: **Distribución** e **Impacto**.
- La coordinación de un núcleo solo ve los proyectos que le asignaron (regla de registro).
- Las actividades llevan monto: presupuestado y ejecutado.
- La justificación se aprueba: Pagado → Justificación enviada → **Aprobada** u **Observada** (con motivo).

## v2: tres roles y un selector de vista

En la barra superior, al lado de las notificaciones, un selector "Ver como" cambia de usuario sin pedir
contraseña. Cada rol ve sus propios menús, cifras y gráficos, porque el cambio usa los permisos reales.

| Persona (ficticia) | Rol | Qué hace en el sistema | Voz del cliente |
|---|---|---|---|
| Lucía Paredes | Dirección | Recibe proyectos, distribuye, aprueba pagos y justificaciones | "Yo decido a qué núcleo va cada sol y firmo los pagos." |
| Francisco (apellido por definir) | Coordinación de núcleo | Registra actividades, beneficiarios y justificaciones de su núcleo | "Solo necesito ver mi plata, mis chicos y lo que me falta sustentar." |
| Por definir | Monitoreo y rendición de cuentas | Relación con los financiadores, impacto e informes | "La agencia me pide cifras por sexo y edad, y el avance del presupuesto." |

- Este rol no es de relaciones públicas ni la gerencia general. En las ONG suele llamarse "Responsable
  de cooperación" u "Oficial de monitoreo, evaluación y rendición de cuentas".
- El selector se activa solo con un parámetro de sistema de modo demo, y solo entre estos tres usuarios.
  Lucía no es administradora técnica: los ajustes del servidor quedan con un usuario aparte, que no
  aparece en el selector. Así, en una URL pública, nadie llega a la configuración por el selector.

## v2: datos ficticios ampliados

| Dato | Hoy | Propuesta |
|---|---|---|
| Financiadores | 1 | 4 |
| Proyectos | 3 | 5, en USD, EUR y S/ |
| Núcleos | 3 | 7, en distintas regiones |
| Actividades | 0 | Alrededor de 30, con monto presupuestado y ejecutado |
| Pagos | 7 | Alrededor de 25, en todos los estados, algunos vencidos y algunos observados |
| Beneficiarios | 36 | Alrededor de 180, con rango de edad y **sexo** |
| Tipos de cambio | — | Ficticios, para consolidar en USD |

El sexo es el único dato nuevo de los menores, y nunca se muestra uno por uno: solo se usa para contar.

## v2: Impacto (la rentabilidad social)

El impacto se muestra a dos niveles:
- **Global:** para Lucía y para Cooperación.
- **Por núcleo:** cada núcleo ve solo lo suyo.

Todo se puede filtrar por período y por proyecto. Los indicadores siguen los criterios de evaluación del
CAD-OCDE: eficacia, eficiencia e impacto. Los demás criterios del CAD son cualitativos y quedan fuera.

| Indicador | Criterio | Gráfico | Voz del cliente |
|---|---|---|---|
| Beneficiarios alcanzados frente a la meta, por sexo y edad | Impacto y alcance | Barras apiladas por núcleo | "¿Llegamos igual a niñas que a niños?" |
| Beneficiarios por cada 1 000 USD | Eficiencia | Barra por núcleo | "¿Dónde rinde más cada dólar?" |
| Costo por beneficiario | Eficiencia | Barra por núcleo | "Valle Alto gasta el doble por niño: ¿por qué?" |
| Ejecución del presupuesto frente al tiempo transcurrido | Eficiencia | Medidor | "Va el 60 % del año y solo gastamos el 30 %." |
| Actividades cumplidas frente a programadas | Eficacia | Barras de progreso | "¿Se hizo lo que se prometió?" |
| % del monto pagado ya justificado, y días promedio para justificar | Rendición de cuentas | Línea mensual | "¿Quién se demora en sustentar?" |
| Proyectos por financiador y moneda, consolidados en USD | Sostenibilidad | Dona | "Dependemos demasiado de un solo financiador." |
| Alineación con los ODS (4: educación, 5: igualdad de género) | Pertinencia | Etiquetas | "El financiador pregunta a qué ODS aportamos." |

El SROI (retorno social de la inversión) no se incluye. Exige convertir resultados en dinero con
valores validados, y una cifra inventada le resta credibilidad ante un evaluador de cooperación.

## Otras mejoras propuestas

1. **Rubros del presupuesto por proyecto** (materiales, docentes, alimentación...). Los financiadores piden
   el informe por rubro. Las restricciones de uso pasan de texto libre a datos, y cada actividad se
   carga a un rubro.
2. **La justificación exige al menos un adjunto** (boleta o foto) antes de enviarse.
3. **Alertas automáticas:** se crea una actividad 7 días antes de que venza la justificación.
4. **PDF de rendición en español e inglés.** Es "sin fronteras" en concreto: el financiador lo lee en su idioma.
5. **Calendario de informes comprometidos con cada financiador,** con alertas. Hecho en parte: próximo
   informe, frecuencia e idioma por proyecto y la cifra «Informes por vencer» en el Inicio.
6. **Exportar a Excel** la rendición por rubro.
7. ~~Marco lógico (resultados e indicadores con meta y logro)~~: hecho en `ong_actividades`. Después de la
   demo: un portal para los núcleos.
