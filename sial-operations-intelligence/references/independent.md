# Ejecución independiente

## Punto de partida
Comenzar desde cero en una carpeta nueva y privada. No abrir informes, imágenes de resultados, JSON anteriores, bitácoras de otras sesiones, memorias ni scripts de una ejecución previa. No usar como insumo el reporte de otro día o el que alguien haya reenviado al grupo, ni siquiera como guía de cantidades. El ejemplo aislado solo ilustra la estructura. La opción de comparación solo se usa a petición expresa y después de terminar y validar la nueva extracción. No reconstruir datos ausentes a partir de porcentajes esperados. Registrar límites y hora por vista. Nunca copiar rutas o fechas del ejemplo.

## Control directo y recuperación
En el navegador interno redescubrir por dominio y perfil autorizado. No usar el cliente de extensión para pestañas internas. El ejemplo siguiente es exclusivo de Chrome externo cuando se haya seleccionado esa alternativa.

En entornos con el cliente anterior ejecutar esta función en el mismo entorno JavaScript del cliente y pasarle el runtime, una función que identifica la pestaña inequívocamente, la lectura y la verificación de contexto. Para otros conectores aplicar el mismo ciclo con su interfaz oficial. No ejecutar sobre acciones de escritura.

```js
async function readWithRecovery(runtime, matches, read, verify) {
  let failure;
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const choices = [];
      for (const info of await runtime.browsers.list()) {
        if (info.type !== 'extension' || !/chrome/i.test(info.name)) continue;
        const chrome = await runtime.browsers.get(info.id);
        await chrome.nameSession('📊 Seguimiento SIAL');
        for (const tab of await chrome.user.openTabs()) {
          if (matches(tab)) choices.push({chrome,tab});
        }
      }
      if (choices.length > 1) throw Error('Aclarar perfil o pestaña');
      if (!choices.length) throw Error('Chrome unavailable');
      const {chrome,tab} = choices[0];
      const live = await chrome.user.claimTab(tab);
      if (!await verify(live)) throw Error('Confirmar sesión, filtros y punto de lectura');
      return await read(live);
    } catch (err) {
      failure = err;
      if (/takeover|cancel|denied|permission|user control|interrupted/i.test(String(err)) ||
          !/pipe|not available|unavailable|disconnected|closed before response|stale|tab not found|timeout/i.test(String(err))) throw err;
    }
  }
  throw failure;
}
```

En cada página guardar localmente la última clave confirmada de la ejecución actual, por OP, equipo, SSCC o intervalo, sin credenciales ni transcripciones. Tras una desconexión comprobar los filtros y la última clave en pantalla. Si se perdieron, restaurarlos con controles de lectura y reanudar desde el último bloque verificado, deduplicando. Ante intervención del usuario, permisos, inicio de sesión, ambigüedad o dos reintentos fallidos, pausar solo esa fuente, conservar el avance, continuar las otras vistas y comunicar qué falta. Aplicar el [protocolo de acceso](chrome.md) para cualquier alternativa. Si se pidió Chrome exclusivamente, detener la fuente bloqueada sin usar el escritorio.

## WhatsApp y discrepancias
Revisar primero el grupo autorizado desde el día anterior al inicio de la ventana hasta el último mensaje pertinente posterior al cierre. Identificar el separador de fecha o la primera hora accesible y el último mensaje accesible. Recorrer hacia arriba en bloques pequeños con solapamiento. Distinguir mensajes originales, citas, reenvíos y respuestas. Evitar duplicados por autor, hora y contexto. No leer otros chats. Inspeccionar fotos ampliadas y escuchar audios de la operación si el entorno lo permite, sin guardar el archivo. Si falta el medio o no se puede reproducir, marcar partial o unavailable, nunca absent. No inferir contenido de miniaturas. Los mensajes de la siguiente jornada solo acreditan el cierre previo cuando lo indican expresamente.

Si dos fuentes difieren, verificar primero OP, fecha y lugar. Diferenciar una acción física de su registro en SIAL. Si persiste una diferencia que cambia causa, cantidad, destino, vínculo o clasificación, preguntar al responsable con el formulario nativo antes de publicar. Agrupar discrepancias, identificar ambas versiones de forma neutral y ofrecer «No se puede confirmar». Esperar respuesta. Conservar ambas fuentes en detalle y mostrar solo los hechos sustentados en el resumen. Si ya existe una aclaración explícita en esta ejecución, registrarla. Una explicación verbal no reemplaza el hito de vehículo. Incluir también las observaciones ambiguas aunque no haya contradicción. Usar conflicts vacío solo cuando tampoco haya dudas. Seguir el protocolo de [conciliación](completion.md).

## Control previo a entrega
Completar audit según daily.md. Validar desde la carpeta extraída con --validate-only, generar y examinar el resultado. El control automático verifica la huella de los recursos aprobados, barras, matrices, detalle, franja azul, texto, ancho y fuente. No regenerar las huellas para ocultar diferencias. Revisar adicionalmente el PNG completo, desbordes de texto, PDF, móvil y filtro HTML. Conservar las horas de consulta y precisar qué no se pudo verificar. No exponer el JSON privado.
