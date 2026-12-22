# SIAL Traceability

Skill de seguimiento de operaciones para Codex. [Descargar v1.0.0](dist/sial-operations-intelligence-v1.0.0.zip) · [SHA-256](dist/SHA256SUMS)

## Instalación
Verificar el hash del ZIP. Extraer la carpeta sial-operations-intelligence en la ubicación de skills de Codex, respaldando y comparando cualquier copia anterior. Reiniciar el chat. Consultar [requisitos](sial-operations-intelligence/references/setup.md).

Invocar «Usa $sial-operations-intelligence y genera el reporte de la operación». Confirmar jornada y sesión interna. WhatsApp es opcional. Las observaciones requieren aprobación. No compartir credenciales, chats, cortes ni informes de producción en el repositorio.

## Versionado
La carpeta de la skill en este repositorio es la fuente de distribución. Usar versiones semánticas y etiquetas vMAJOR.MINOR.PATCH. Para publicar, actualizar SKILL.md, CHANGELOG.md y el enlace de descarga. Desde la raíz ejecutar python -B package_skill.py X.Y.Z. Revisar el ejemplo y los cambios antes de publicar el commit y la etiqueta. No sustituir versiones publicadas.
