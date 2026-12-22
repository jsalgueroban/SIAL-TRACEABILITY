# Controles de publicación

Antes de abrir otras fuentes, verificar fecha, empresa y sesión interna. Nunca inferir la jornada a partir de informes o conversaciones. Si falta contexto, preguntar al solicitante. El arranque recomendado es invocar la skill por su nombre en una conversación nueva.

## Recuperación de armados
Verificar rango y semana. Antes de recorrer toda la lista, abrir una ficha y comprobar que pertenece al SSCC seleccionado. Buscar la fecha y hora de creación o armado en los eventos individuales. Si falla, regresar al listado, restaurar filtros, buscar el código exacto y abrir de nuevo. Contrastar con el detalle de origen o exportación visible autorizada cuando identifique explícitamente el mismo evento y SSCC. Si falla una vista para varios códigos, pasar a la alternativa antes de continuar. Reanudar solo los pendientes por lote. No deducir horas por orden de filas, salida, carga, sincronización o última actualización.
En memoria aplicar recover_times de scripts/review.py a las filas de armado y los eventos recuperados antes de reconcile. Cada evento requiere sscc textual, source creation o assembly y at ISO con zona. Una discrepancia requiere contraste, nunca elegir la fecha más favorable. Conservar null para lo que siga faltando. Indicar en HTML cuántas horas se verificaron, cuántas faltan, vistas probadas y viajes afectados.

## Resumen
Usar título y lead breves centrados en hechos operativos. En audit.summary_limit resumir el efecto concreto de las limitaciones y las fuentes excluidas en una frase. Reservar los diagnósticos técnicos para audit.limitation en HTML. No inventar causas. No presentar un cierre administrativo como salida. Mantener las nueve columnas. El cargue sin salida se cuenta una vez en el total de la finca y se explica debajo. Desglosar otros estados siempre que estén acreditados. El cierre operativo de consolidación y la exportación son hitos independientes.
Ante demora de impresión, el motor verifica el PDF generado y reintenta con un perfil limpio si es necesario. No editar salidas a mano ni omitir controles de diseño. Revisar los tres archivos antes de entregar.
