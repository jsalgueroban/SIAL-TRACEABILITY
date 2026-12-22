# Viajes anteriores

Formar trips por fecha de programación de la OP en Colombia, nunca por fecha de creación, semana, modificación, cierre o estado abierto. Revisar movimientos de hoy sobre viajes previos y viajes abiertos de la ventana declarada en audit.trips.scope. No agregar los anteriores a trips, indicadores diarios, ni pendientes por defecto. Si no hay programación hoy, mantener el cero comprobado.

Declarar audit.carryover con coverage complete, partial o unknown e items. Cada elemento lleva id textual con la misma convención que trips, day ISO de programación anterior, state y basis con la evidencia concreta sin datos personales. Usar una sola fila por OP. Prevalece el último estado verificable al corte. El validador construye prior para HTML.
- closed requiere salida física acreditada. administrative corresponde a cierre administrativo sin salida final verificada. interrupted identifica interrupción definitiva confirmada.
- pending requiere un paso aún ejecutable y confirmado. Registrar actionable true, next con la acción y confirmed_by trace o responsible, además de la evidencia. Nunca inferirlo por falta de registro, por estado abierto o por el calendario.
- active requiere movimiento real durante la jornada. open identifica registro abierto sin actividad comprobada. unverified expresa información insuficiente. Una actualización técnica no es movimiento.
Si no se comprobó el universo usar partial o unknown. No introducir cantidades de arrastres como pendientes en título, notas, alertas ni respuesta del chat. Informar los estados por separado. Ninguna hipótesis acredita una acción física.
