# Seguimiento diario · estándar de barras

Aplicar el perfil corporativo Banasan–SIAL descrito aquí. El generador local scripts/standard.py, scripts/approved.css y scripts/render.py es la fuente del diseño diario.  Mantener local el corte y sus archivos, sin subirlos a Canva.

## Identidad y lectura
Banasan es el propietario. Usar el logo a la izquierda y el producto SIAL con su isotipo y descriptor a la derecha. Usar los originales incluidos en assets y las cuatro variantes Poppins locales. Si faltan, localizar los originales antes de emitir. No dibujar sustitutos.
Blanco, borde azul #005CAA, título azul y porcentaje a la derecha. Fecha de programación, semana operativa y hora colombiana del corte son independientes. Preservar fechas en el detalle para cruces de medianoche. Sin adornos ni tarjetas de fondo en los cinco indicadores. El color identifica la categoría, nunca el desempeño.

## Cálculo desde el corte
- Titular calculado sobre OP únicas del día y marca closed respaldada por salida vehicular. No excluir silenciosamente OP sin actividad, sin traza o interrumpidas. No sumar visitas, fincas, equipos o arrastres como viajes. Si la cobertura vehicular está incompleta, no presentar una tasa global como definitiva. Documentar el alcance de la muestra.
- Barras en orden fijo. Viajes totales azul oscuro por OP única. Camiones azul y tractomulas verde por OP de cada tipo. Contenedores de origen ocre por equipo único con origin_closed, incluidos los que carecen de vehículo. Crossdocking turquesa por equipo con cross y cierre cross_closed acreditado. Mostrar exportación aparte, únicamente con evidencia. No deducir un indicador de otro aunque coincidan sus valores.
- Cada segmento representa una unidad del denominador, no una identidad ni un orden cronológico. Por encima de 40 usar barra proporcional continua. Mostrar fracción y porcentaje con hasta un decimal. Distinguir cero confirmado, universo vacío y cobertura sin verificar. Evitar 0/0. No inventar horas, porcentajes ni causas.
- Resumen específico basado en los hechos del día. Matrices solo para tipos presentes. Agrupar las fases de tractomula en programación, origen, finca, cargue y salida, retorno. Leyenda según símbolos presentes. Una línea por hecho en las notas, sin repetir el titular. Interrupciones por finca con causa e impacto completos. Equipos sin vehículo por separado. Omitir grupos vacíos sin ocultar falta de cobertura.
- Diez columnas de pallets, total por SSCC único, asterisco y explicación exacta de diferencias. Después crossdocking, pie y detalle HTML. Horas del registro vehicular según sources.md. Distinguir físico y digital, hechos, hipótesis y datos ausentes.

## Control de aceptación
Usar la misma entrada validada para los tres formatos. Revisar las cinco fracciones contra sus conjuntos y las salidas frente a la traza. Comparar sumas de pallets, inspecciones por lugar y casos sin OP. Revisar títulos, nombres largos, notas, pie, ausencia de recortes y filtros interactivos. No reutilizar textos de jornadas anteriores. En revisiones visuales mantener datos y explicaciones del corte original, versionar salidas. Verificar con casos sintéticos de volumen variable y sin programación.

## Matriz corporativa
Conservar las matrices por visita, los traslados por separado y la primera fase pendiente. La conciliación extensa se consulta en el HTML. Para cada equipo de crossdocking registrar en units[].movements los enteros unloaded y reloaded si están acreditados al mismo cierre que load_snapshot. Verificar origen menos descargas más recargas contra saldo. Sin evidencia omitir movements y mostrar s/v. Distinguir cierre operativo de exportación.

### Notas y pie
Mostrar la finca, el cargue en puerto y el cierre con día y hora en la matriz de crossdocking. Usar cross_notes para hechos adicionales y cross_pending para verificaciones pendientes, ambas listas de textos independientes. No repetir balances ni hitos tabulados. Diferenciar hora de cargue de hora de recarga individual. Conservar literalmente los textos aprobados. Separar las definiciones de carga, recorrido y estado de la línea de fuente, programación y corte.

### Lectura por sección
En cada matriz ubicar primero los registros, luego los hechos adicionales en azul y las verificaciones abiertas en ámbar. Omitir bloques vacíos. Los pendientes de cada visita se presentan junto a su tipo de vehículo. No duplicarlos en las notas. Reservar Camiones y Tractomulas para hechos complementarios. Los traslados muestran el tiempo desde el último hito o la programación. La conciliación completa se conserva en el HTML. Para pallets usar pallet_notes y, si hay acciones verificadas, pallet_pending como listas de texto. No deducir pendientes de la cantidad de cajas.
