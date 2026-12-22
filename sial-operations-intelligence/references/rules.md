# Reglas de conciliación

Separar la fecha de programación visible en Transporte, la hora de cada hito y la hora de consulta. Una placa o equipo repetido no identifica por sí solo el mismo viaje. El primer disponible identifica el origen del equipo. Verificar asignaciones, cambios y consolidaciones en el recorrido.

Contar SSCC una vez, por finca de armado y último evento al corte. En empate contradictorio o finca ambigua marcar sin verificar. El total exportado vinculado requiere último evento EXPORTED de pallet. No derivarlo del contenedor. Las variaciones son diferencias de cantidades entre cortes comparables. No sumar equipos a viajes.

## Condiciones para futura certificación

- Camión, verificar cada visita, ingreso, armado, cargue, salida, ingreso cargado, descarga completa y salida de puerto o ZE.
- Tractomula, verificar programación de ambos, ingreso, inspecciones del vacío en cualquier orden, despacho y salida. Por visita verificar ingreso, inspecciones, armado, cargue y salida. El armado puede preceder a la visita. En puerto o ZE exigir recibo y salida. En puerto final conciliar exportación por equipo y SSCC.
- Consolidación en el mismo equipo, verificar rearmado cuando corresponda, cargue o descargue, cierre e inspección externa aplicable. En otro equipo seguir descarga, rearmado, nuevo equipo, ambas inspecciones y recargue por SSCC. En ambos verificar despacho, ingreso y salida en puerto final y exportación.
- Revisar cancelaciones, reprogramaciones, visitas repetidas, faltantes y rutas indeterminadas con el responsable. Comparar contra registros del mismo corte en ambos canales. Distinguir operación abierta, incumplimiento exigible y evidencia ausente. No publicar porcentajes de cumplimiento hasta validar estas reglas.

El motor actual detecta hitos parciales. No certifica todas las visitas, las secuencias de inspecciones ni la terminación de cada ruta. No usar como SLA.
Para seguimiento diario aplicar [matriz](daily.md). Los porcentajes indican avance digital registrado, sin certificar cumplimiento.
