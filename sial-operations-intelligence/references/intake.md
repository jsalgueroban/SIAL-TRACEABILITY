# Decisión de inicio

El asistente usa el formulario nativo de Codex. El auxiliar local scripts/intake.py reproduce la decisión sin acceder a cuentas. Puede usarse para resolver fechas y comprobar escenarios. No es un inicio de sesión. No ejecutar una consulta en vivo para probar la instalación.

## Reglas de conversación
- Usar la hora de Colombia al formular las opciones. Fijar la fecha ISO resuelta al responder. Si cambia el día entre la pregunta y una respuesta ambigua, aclarar la fecha exacta. Una fecha futura, inválida o contradictoria exige aclaración. No deducir jornada por la semana ni por el último archivo.
- Preguntar la fecha si falta. Con la jornada definida, comprobar SIAL directamente. Comunicar el alcance y ofrecer contexto opcional según [navegación interna](internal.md). No esperar respuesta al aviso opcional.
- Si falta SIAL, abrir la página oficial y solicitar al usuario que inicie sesión antes de leer conversaciones. Si pide trabajar con un corte web existente, confirmar su fecha y marcarlo como histórico sin afirmar que hubo actualización en vivo.
- Sin WhatsApp disponible o indicado, continuar con SIAL, declarar el alcance y no pedir aprobación de observaciones inexistentes.
- Con respuestas completas, indicar brevemente jornada y fuentes y verificar las sesiones en pantalla. No pedir una segunda aprobación. Si la sesión expiró o hay un selector de identidad, dejar al usuario iniciar sesión. No pedir contraseñas ni códigos.
- Verificar empresa y entorno antes de leer datos. Si hay varios perfiles, sesiones o grupos plausibles, preguntar solo cuál corresponde. No explorar conversaciones ajenas. Si la empresa no coincide, detener la lectura. Si una fuente falla durante la consulta, informar la cobertura obtenida y aplicar las mismas reglas de continuación.
- Registrar horas de lectura por fuente. Distinguir día programado y hora de consulta. Si hoy sigue en curso, indicar avance al corte. Para ayer comprobar movimientos de la jornada que ocurrieron después de medianoche. No declarar cierre por el paso del tiempo.

## Prueba local
Ejecutar python -B scripts/intake.py con --dia ayer, hoy o fecha ISO y --sial si o no según la sesión observada. Sin estado devuelve DETECTAR. --whatsapp login indica que se solicitó contexto y falta vincular la cuenta. Usar --whatsapp si solo si se ofreció acceso. --solo-sial prevalece. La ausencia de respuesta sobre WhatsApp no impide VERIFICAR.
