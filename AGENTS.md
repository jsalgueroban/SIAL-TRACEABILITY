# Instrucciones para agentes

## Instalación y actualización

Aplicar este procedimiento manual cuando el usuario pida instalar o actualizar. Desde v1.6.0, la comprobación automática previa al reporte se rige por SKILL.md y scripts/auto_update.py. No abrir SIAL, leer otros chats ni solicitar contraseñas. Usar Git con el acceso del usuario.

1. Verificar Git y Python 3.11+. En una carpeta temporal nueva clonar el origen oficial con historial y etiquetas. Sustituir CARPETA por una ruta libre. No cambiar el checkout de trabajo del usuario.

       git clone https://github.com/jsalgueroban/SIAL-TRACEABILITY.git CARPETA
       cd CARPETA
       git tag --sort=-version:refname --list "v*"

2. Elegir la primera etiqueta estable con formato vMAYOR.MENOR.PARCHE. Ignorar candidatas y ramas de desarrollo. Sustituir ETIQUETA y verificar que el commit pertenece a main. Si falla detenerse.

       git merge-base --is-ancestor ETIQUETA origin/main
       git switch --detach ETIQUETA
       git status --porcelain

3. Leer el AGENTS.md de la etiqueta y comprobar que el clon está limpio. Localizar la raíz activa de skills según el entorno. En la instalación corporativa usar D:/Plataforma/Codex/skills si está confirmada. En Codex personal se puede omitir --root para usar ~/.agents/skills. RAIZ es la carpeta madre, no la de la skill. Si hay varias instalaciones distintas, resolver la ambigüedad con el usuario.

       python -B install.py --root "RAIZ" --check
       python -B -m pip show PyMuPDF

4. Si falta PyMuPDF, instalar los requisitos en el entorno Python destinado al reporte con python -m pip install -r sial-operations-intelligence/scripts/requirements.txt. Comprobar que hay navegador compatible para imprimir. Ejecutar con el mismo intérprete.

       python -B install.py --root "RAIZ"

5. Comprobar código de salida, versión y ruta mediante --check. El instalador coteja archivos con Git, ejecuta pruebas y respalda la instalación anterior fuera del catálogo. Ante cambios locales o errores, no forzar. Informar versiones, pruebas, ubicación del respaldo si existe y recomendar un chat nuevo. Si se pide revertir, comparar primero el destino con la versión instalada y preservar ambas carpetas antes de restaurar el respaldo.

## Publicación para mantenedores

Actualizar la versión en SKILL.md y CHANGELOG.md. Ejecutar desde la carpeta de la skill python -B -m unittest discover tests y la prueba de references/setup.md fuera del repositorio. Revisar únicamente código y ejemplos sintéticos. Excluir perfiles, conversaciones, credenciales y reportes reales. Crear un commit y una etiqueta estable inédita. Probar instalación limpia, actualización y segunda ejecución desde un clon de la etiqueta. Publicar main y la etiqueta sin reescribir versiones existentes solo cuando se solicite.
