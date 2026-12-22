# Instalación y prueba de recepción

Al solicitar un reporte operativo, el asistente debe [confirmar la jornada y las sesiones](intake.md) antes de navegar. El generador local no interactúa con las sesiones.

1. Instalar desde Git siguiendo [el procedimiento del agente](https://github.com/jsalgueroban/SIAL-TRACEABILITY/blob/main/AGENTS.md). En Codex personal puede usarse `~/.agents/skills/sial-operations-intelligence`. Conservar copia de cualquier versión existente. Reiniciar la sesión para descubrir la skill.
2. Usar SIAL web en el navegador interno. WhatsApp Web es opcional. Consultar [alcance y alternativas](internal.md).
3. Para generar reportes, usar Python 3.11 o posterior, PyMuPDF y Chrome, Chromium o Edge. Desde la carpeta de la skill, con un entorno Python propio, ejecutar:

```text
python -m pip install -r scripts/requirements.txt
python -B -m unittest discover tests
python -B scripts/operations.py 2026-01-08 SALIDA_DE_PRUEBA --web-cut references/demo.json --validate-only
python -B scripts/operations.py 2026-01-08 SALIDA_DE_PRUEBA --web-cut references/demo.json
```

La demostración es ficticia y puede ejecutarse sin sesiones abiertas. Para repetirla elegir otra carpeta de salida. La validación de estructura no prueba que los eventos hayan ocurrido. La revisión de fuentes corresponde al operador y al asistente.

Si el navegador no se detecta, definir SIAL_CHROME con la ruta absoluta al ejecutable local. La generación usa un perfil temporal independiente y no precisa iniciar sesión. El directorio de salida debe permitir escritura. Se crea una subcarpeta por día y corte con ejecutivo.png, reporte.pdf, detalle.html y corte.json. Verificar que las marcas y barras sean visibles, el texto legible y el detalle filtrable.

Los originales de marca son para uso autorizado de Banasan y SIAL. Poppins se distribuye con su licencia en assets/Poppins-OFL.txt. No guardar cortes operativos, conversaciones ni perfiles de usuario en el paquete.

Para un chat nuevo, solicitar el seguimiento indicando el día. Atender el formulario inicial y las aclaraciones de discrepancias. Leer [ejecución independiente](independent.md). No suministrar informes anteriores.
