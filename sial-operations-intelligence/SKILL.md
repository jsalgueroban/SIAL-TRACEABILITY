---
name: sial-operations-intelligence
description: Activar para «genera el reporte de la operación» o seguimiento diario de operaciones SIAL. Genera y actualiza el seguimiento operativo diario de SIAL para Banasan. Usar para revisar WhatsApp Web y SIAL web, verificar viajes, inspecciones, novedades, pallets o crossdocking y producir reportes corporativos con trazabilidad vehicular. No usar para modificar operaciones ni enviar mensajes.
---

# Seguimiento de operaciones SIAL

Para incidentes, cortes y revisiones aplicar [perfiles y cronología](references/incidentes.md) tras resolver el inicio y antes de redactar. Conservar íntegros el control editorial y el diseño oficial.

## Actualización automática antes de iniciar

Para cada nueva solicitud de generación o actualización de reporte, antes del formulario, las sesiones y la captura, ejecutar una vez desde fuera de la carpeta de la skill `python -B "<ruta absoluta de esta skill>/scripts/auto_update.py"`. Usar la instalación activa y sustituir el marcador por su ruta real. No solicitar confirmación para este paso. No ejecutarlo durante una generación ya iniciada, al reanudarla, en consultas, pruebas, mantenimiento ni validaciones de archivos.
- VIGENTE: continuar con esta guía.
- ACTUALIZADA: releer inmediatamente el SKILL.md instalado y sus referencias nuevas en la misma solicitud, sin repetir esta comprobación. Indicar brevemente la versión y continuar con el reporte sin reiniciar el chat.
- SIN ACTUALIZAR: informar brevemente y seguir con la versión instalada si está íntegra. No forzar instalación, pedir credenciales ni interrumpir el reporte por falta de red. Si no existe una copia utilizable, informar del bloqueo.

## Mantenimiento
Si el usuario solicita actualizar o instalar SIAL Traceability, seguir AGENTS.md de https://github.com/jsalgueroban/SIAL-TRACEABILITY.git en su última etiqueta estable. No iniciar reportes ni actualizar durante un reporte.

## Control obligatorio
Versión 1.12.0. Antes de extraer viajes aplicar [conciliación de Transporte](references/transport.md). Aplicar la narrativa por evidencia de references/insights.md también al regenerar cortes. Aplicar [normalización por tema](references/insights.md#normalización-por-tema) antes de redactar el corte. Aplicar [interpretación operativa](references/insights.md) en captura y revisión. Para cada corte aplicar [visitas, cantidades y pendientes](references/visits.md). Abrir únicamente la copia instalada. Antes de calcular los indicadores aplicar [clasificación de arrastres](references/prior.md). Al recibir una orden breve de reporte, aplicar esta guía sin consultar historiales. Confirmar el producto si hay ambigüedad. Leer [controles de publicación](references/release.md) antes de extraer.
Aplicar primero [navegación interna y alcance opcional](references/internal.md). Prevalece sobre cualquier indicación de Chrome o WhatsApp obligatorio. Solo para Chrome externo aplicar [reserva y recuperación](references/chrome.md).
Antes de buscar contexto, limitarse a este paquete y las respuestas de la ejecución actual. No listar ni leer hilos, recuerdos, informes o carpetas de ejecuciones anteriores para identificar la operación. Si no está claro el producto, confirmarlo en el formulario inicial.
Leer [ejecución por lotes y aprobación editorial](references/proposal.md) antes de iniciar. Prevalece sobre instrucciones anteriores de consulta y cierre. Ningún texto derivado de WhatsApp entra en los entregables sin que el solicitante haya visto y decidido la propuesta exacta.
Tras el formulario y antes de extraer, leer [cobertura y conciliación](references/completion.md). Aplicar también al actualizar. Sus requisitos de evidencia y autorización de parciales prevalecen sobre las guías de captura. Usar el generador empaquetado sin alterar sus validaciones ni su diseño.

## Alcance
Trabajar en lectura con SIAL web en el navegador interno. WhatsApp Web y el contexto aportado por el solicitante son complementarios. Seguir [instalación y prueba](references/setup.md).

## Inicio obligatorio antes de consultar
Usar el formulario nativo de Codex para la fecha y las ambigüedades de alcance. Solo si no está disponible, preguntar en texto. El escritorio requiere autorización explícita según references/chrome.md.
Para cada nueva ejecución de un reporte o actualización, antes de controlar el navegador, extraer datos o generar archivos, preguntar en un único formulario todo lo que falte y esperar respuesta. No seleccionar opciones por defecto. No asumir que las sesiones de una jornada anterior siguen activas.

1. ¿Quieres el reporte de operaciones de ayer o el de hoy? Solo si el usuario no especificó la jornada. Mostrar las dos fechas completas de Colombia y admitir otra fecha. Si dice «actualiza el reporte» sin fecha, preguntar también. Una referencia explícita a un informe fechado identifica la jornada.
2. Con la jornada definida, comprobar directamente el estado visible de las sesiones según [verificación de acceso](references/internal.md). No preguntar si están abiertas cuando se pueden verificar. Pedir inicio de sesión únicamente si se requiere.
Avisar sin añadir una pregunta obligatoria al formulario. «Generaré el reporte con SIAL. Si quieres que contraste las novedades, abre WhatsApp Web con la cuenta de soporte e indica los chats de la jornada. También sirve tu cuenta para consultar solo el grupo SIAL. Si en llamadas se trataron situaciones que no aparecen en los chats, cuéntame qué ocurrió y a qué finca o viaje corresponde».

Aceptar respuestas ya dadas explícitamente para esta ejecución. Ante respuesta parcial preguntar solo lo faltante. Si el usuario excluye WhatsApp, respetar el alcance. No interpretar silencio, saludo o tiempo transcurrido como confirmación. Aplicar [decisión de inicio](references/intake.md) antes de avanzar. No continuar si falta una respuesta necesaria. La comprobación local de la instalación, el diseño de un informe existente y las pruebas ficticias no requieren sesiones.

## Ejecución desde cero
Leer y aplicar [extracción independiente y recuperación de Chrome](references/independent.md) antes de la primera lectura. Para cada reporte reconstruir todos los datos desde las fuentes autorizadas de esta ejecución. No buscar ni abrir informes previos, aunque existan. No usar adjuntos de reportes anteriores como fuente. Ante desconexión recuperar automáticamente el enlace de solo lectura con un máximo de dos reintentos. Solo con WhatsApp habilitado, revisar texto, respuestas, fotos y audios por separado. Tras agotar las evidencias accesibles, presentar todas las observaciones de WhatsApp y consultar al solicitante mediante el formulario nativo, incluso cuando solo haya una fuente. Seguir las comprobaciones independientes mientras responde. Esperar su respuesta para cerrar esa observación. Aplicar el protocolo de cobertura y conciliación. Completar audit y comprobar el diseño con el validador incorporado antes de entregar.

## Procedimiento
1. Resolver fecha de programación y hora de consulta en Colombia. Fijar la fecha acordada durante toda la ejecución, incluso después de medianoche. Confirmar empresa visible y grupo autorizado. Mantener el seguimiento dentro de la conversación, sin crear tareas, enviar mensajes o publicar archivos.
2. Seguir [control y extracción](references/sources.md). Verificar SIAL y, cuando esté habilitado, revisar el contexto antes de cerrar el corte. En consultas puntuales comprobar el evento pedido y responder con OP, fecha, hora, fuente y límite relevante. No generar un informe si solo se solicita un dato.
3. Para un informe, conciliar las fuentes con las [reglas de negocio](references/rules.md). Verificar cada ingreso y salida en el recorrido del vehículo. Separar estado digital y hecho físico. Aplicar las aclaraciones del responsable sin convertir hipótesis en hechos. Ante contradicciones, conservar la discrepancia y su alcance.
4. Preparar un archivo privado según el [contrato del corte](references/daily.md), fuera de esta carpeta. Declarar coberturas por separado. Consultar el [ejemplo ficticio](references/demo.json) solo para conocer la estructura. Nunca trasladar sus datos al reporte.
5. Ejecutar desde la raíz de la skill, sustituyendo fecha y rutas por las del corte. Validar primero con `--validate-only` y después ejecutar sin esa opción.

   ```text
   python -B scripts/operations.py AAAA-MM-DD CARPETA_SALIDA --web-cut CORTE.json
   ```

   Solo ante solicitud explícita de comparación, tras validar el corte independiente, agregar `--previous ANTERIOR.json` solo con empresa, jornada, fuente, formato y coberturas compatibles. Conservar el corte original y usar una nueva carpeta para revisiones de igual hora.
6. Aplicar el [estándar visual y control de aceptación](references/brand.md). Revisar PNG, PDF y HTML antes de enlazarlos. Informar fecha, hora y cobertura real de cada fuente. Reservar corte.json para uso interno. No adjuntar chats, identificadores personales, fotos ni audios a los entregables.

## Límites
Antes de preguntar por causas inciertas aplicar [selección de contexto](references/proposal.md). Si no hay elección previa, recomendar WhatsApp una vez en formulario nativo. La invitación inicial o el silencio no constituyen una elección. Verificar primero los hitos de aprobación con hora en Contenedores según [control de cobertura](references/completion.md).

Sin WhatsApp, generar el reporte normal de SIAL sin esperar autorización adicional. Declarar la limitación y excluir inferencias sobre mensajes no vistos. Si no hay sesión autorizada de SIAL ni corte verificable, solicitar acceso al navegador o un corte web compatible. No presentar un informe anterior como consulta nueva. Si el usuario pide una acción sobre registros, detener la consulta al informar el diagnóstico y separar esa petición del seguimiento.
