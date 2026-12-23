# SIAL Traceability

Skill de Codex para el seguimiento de operaciones SIAL. Genera un resumen PNG, un PDF y un detalle HTML. Usa SIAL Web en el navegador interno. El contexto de WhatsApp y llamadas es opcional.

## Instalar con Codex

Copia este mensaje en un chat con acceso a Git y al repositorio.

> Instala la skill SIAL Traceability desde https://github.com/jsalgueroban/SIAL-TRACEABILITY.git. Lee AGENTS.md, usa la última versión estable, verifica la instalación y dime qué versión quedó activa.

## Actualizar con Codex

> Actualiza SIAL Traceability desde https://github.com/jsalgueroban/SIAL-TRACEABILITY.git siguiendo AGENTS.md. Conserva mis cambios locales, verifica la instalación e indica la versión anterior, la nueva y el respaldo.

El mismo instalador sirve para ambos casos. Si ya tienes la versión vigente, ejecuta las pruebas sin sustituirla. Si detecta cambios locales desconocidos, se detiene. Desde la versión 1.6.0, Codex comprueba la última etiqueta estable al comenzar cada reporte y aplica automáticamente las nuevas versiones compatibles desde el repositorio oficial. Se necesita acceso de lectura a GitHub, Git y Python. Las instalaciones anteriores deben actualizarse una vez con la instrucción anterior para recibir el mecanismo. No se instala un servicio en segundo plano. Si no hay conexión o hay cambios locales se conserva la copia instalada. La ejecución directa de operations.py no comprueba actualizaciones.

## Generar un reporte

Abre un chat nuevo después de instalar o actualizar y escribe lo siguiente.

> Usa $sial-operations-intelligence y genera el reporte de la operación.

Indica la jornada. El agente verifica la sesión de SIAL y la empresa en el navegador interno. Si falta autenticación, inicia sesión directamente allí. WhatsApp solo se comprueba si solicitas ese contexto. Nunca escribas contraseñas ni códigos en el chat. Si deseas contexto adicional, ofrece el grupo SIAL o los chats de soporte autorizados. Revisa las propuestas antes de incluirlas. El corte interno se conserva fuera del repositorio.

## Requisitos y mantenimiento

Git, Python 3.11 o posterior, PyMuPDF y Chrome, Chromium o Edge para renderizar. Consulta [instrucciones para agentes](AGENTS.md), [requisitos y prueba ficticia](sial-operations-intelligence/references/setup.md) e [historial de versiones](CHANGELOG.md). La fuente de distribución es la última etiqueta estable de Git.
