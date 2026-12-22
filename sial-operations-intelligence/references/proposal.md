# Captura independiente y revisión de WhatsApp

## Acceso y continuidad
Aplicar [navegación interna](internal.md). Con varios grupos plausibles preguntar solo por los candidatos pertinentes. Continuar SIAL sin esperar por el complemento.

## Extracción por lotes
Priorizar tablas y exportaciones nativas autorizadas de la vista filtrada cuando estén disponibles. Verificar encabezados, rango, total y claves antes de aceptar el lote. Conservar SSCC como texto de 18 cifras. Descartar exportaciones redondeadas o de alcance distinto. Revisar fichas solo para campos faltantes o discordantes, salvo eventos e inspecciones que exijan comprobación individual. No consultar interfaces internas.
Usar merge_batch de scripts/review.py en memoria por vista con un diccionario vacío al inicio, filas normalizadas y campo clave único. Aceptar un solapamiento idéntico una vez. Ante cambios detener esa vista y reconstruirla. Una clave compuesta debe identificar el evento, no solo la placa. Al terminar pasar las filas únicas de armado a reconcile y cruzar cada manifiesto original. No sumar recargas.
En cada bloque guardar en la carpeta privada de esta ejecución el corte agregado provisional, filtro, hora, rango y última clave permitida. No conservar conversaciones, medios ni SSCC individuales en disco. Si se pierde la memoria, releer los bloques necesarios para reconstruir vínculos. Reintentar por fuente según independent.md. Restaurar filtros y comprobar el borde anterior antes de continuar. Si el total cambió repetir solo la vista afectada. No mezclar cortes ni conservar datos de otra ejecución.

## Selección de contexto

Tras agotar SIAL, si quedan interrupciones, contradicciones o causas sin explicar, ejecutar python -B scripts/intake.py --incidencias con --contexto según la elección explícita de esta ejecución (omitir el parámetro si no existe). Hacerlo antes de pedir explicaciones por caso. Un horario ausente se investiga primero en la traza correspondiente.
- RECOMENDAR. Resumir las dudas y presentar las cuatro alternativas devueltas en una única ventana nativa. Recomendar la cuenta de soporte por su cobertura. Continuar las tablas sin esperar. Sin respuesta, limitarse a hechos de SIAL y declarar alcance.
- CONSULTAR. Verificar sesión interna según internal.md. Si falta, ofrecer vincularla o continuar sin ella. Leer solo el alcance autorizado y cruzar los casos antes de preguntar por vacíos concretos.
- MANUAL. Recoger solo el contexto faltante, incluidas llamadas fuera del chat.
- SOLO_SIAL. Respetar la exclusión sin reiterar la oferta ni solicitar causas. El modo inicial por defecto no equivale a una exclusión expresa.

## Antes de redactar observaciones
Revisar textos, citas, fotos y audios accesibles, contrastar con SIAL y buscar también evidencia contraria. Separar hecho físico, evento digital y explicación. No inferir causalidad por proximidad temporal ni atribuir responsabilidades por identidad del remitente. Si falta un medio, decir cuál y evitar inferir su contenido.
Presentar al solicitante una propuesta breve por finca e incidente, incluso cuando las fuentes coinciden. Mostrar el último hecho verificado, el respaldo de cada fuente, la incertidumbre y el texto literal propuesto. Agrupar en un formulario nativo con una decisión por caso. Ofrecer incluir como está, corregir en texto libre u omitir. Si responde que desconoce la causa, proponer solo el hecho comprobado para su decisión o excluir la interpretación. Si la corrección es ambigua o cambia la evidencia, volver a presentar solo el texto afectado. No tomar silencio como aprobación. No escribir al grupo. Seguir verificando las demás tablas mientras responde.
En audit.whatsapp registrar analysis_done true al completar el análisis disponible y proposals como lista de objetos con topic, basis (resumen sin datos personales), proposed, answered true, decision approved, corrected u omit y final (literal aceptado, corrección expresamente dada o vacío si omitido). Conservar los campos de auditoría solo en el corte privado. Con cero hallazgos usar lista vacía y empty_reason justificado. No usar esa salida si hubo propuestas descartadas. Si se excluyó WhatsApp respetar user_opt_out.
Integrar cada final en su bloque existente, sin crear secciones ni alterar el diseño. No repetir borradores, preguntas, hipótesis ni observaciones omitidas en ningún campo publicado. La aprobación editorial no cambia cifras ni hitos. Contrastar manualmente PNG, PDF y HTML con las decisiones antes de entregar.

## Cierre
Si únicamente faltan medios de WhatsApp o parte del registro de errores, agotar alternativas, registrar cobertura real, intentos y limitación visible. Emitir los datos comprobados tras la revisión editorial sin pedir además autorización de parcialidad. Conservar la autorización de completion.md para universos esenciales incompletos. Nunca convertir desconocidos en ceros ni omitir validaciones de integridad. No declarar cobertura completa por una aprobación editorial.
