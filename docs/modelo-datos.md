# Modelo de datos (borrador)

Decisiones de diseño antes de escribir código. Las preguntas abiertas son las de un levantamiento típico
con una ONG de cooperación internacional.

| Necesidad | Pieza de Odoo | Modelo propio | Preguntas abiertas |
|---|---|---|---|
| Proyecto de un financiador (ej. 100k USD) | Contacto + plan analítico "Proyecto" | `ong.fondo` | ¿Restricciones de uso por financiador? ¿Vigencia? ¿Tipo de cambio al recibir o al gastar? |
| Asignación a núcleos | Proyecto + cuenta analítica por núcleo | `ong.asignacion` | ¿Un núcleo recibe de varios proyectos? ¿Reasignaciones? |
| Responsables, tiempos, objetivos | `project.project`, tareas, hitos | campos en `project.project` | ¿Qué roles existen (coordinación regional, docente, tesorería)? |
| Beneficiarios | — | `ong.beneficiario` | ¿Qué datos mínimos se necesitan realmente? |
| Verificaciones y monitoreo | Tareas + adjuntos | `ong.verificacion` | ¿Quién verifica y cada cuánto? ¿Qué evidencia? |
| Cronograma de pagos | Facturas de proveedor + pagos | `ong.cronograma.pago` | ¿Docentes por recibo por honorarios o en planilla? ¿Quién aprueba? |
| Trazabilidad | Distribución analítica multiplan (proyecto × núcleo) | — | |
| Rendición al financiador | Reporte QWeb (PDF) | — | ¿Formato exigido por cada financiador? |
| Tablero | — | Componente OWL | ¿Qué indicadores mira la dirección? |

Estados del pago: programado → aprobado → pagado → justificado (alerta si vence sin pagar o sin justificar).

Estados del proyecto (`ong_fondos`): borrador → vigente → cerrado.

## Datos de la demo

La base `demo` se creó sin datos de demostración, así que Odoo no carga la sección `demo` de ningún
manifiesto en ella. El escenario ficticio vive en el módulo `ong_demo_datos`, que lo carga en su sección
`data` con `noupdate="1"` (lo editado durante la demo no se pisa al actualizar).
