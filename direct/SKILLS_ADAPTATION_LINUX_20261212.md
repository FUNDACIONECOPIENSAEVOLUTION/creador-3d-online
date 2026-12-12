# Integración Linux — continuación de skills, 12 diciembre 2026

No sustituye CAPABILITY_LEDGER.md ni INVENTARIO_ECOBLEND_LINUX.md. Usar Blender 4.0.2 local (Windows separado); 2 hilos, sin servicios nuevos, sin cambiar stable_release.json ni job.json.

## Adaptación implementada en esta rama
- studio_mesh_audit.py: conserva métricas originales; agrega triángulos y límites mundiales del resultado evaluado de modificadores, detecta coordenadas no finitas, libera cada malla temporal. Prueba del cubo con Array y traslación. No modifica la escena.
- ecoagent_views_linux.mjs: revisión de un proyecto y revisión exacta del catálogo antes y durante las capturas; rutas exactas, bloqueo de redirecciones y descargas; conserva capturas locales y registra revisión. No expone servicios ni habilita control remoto.
- ecoagent_views_linux.test.mjs: dos pruebas de contrato. Prueba real del visor y de Blender local todavía pendiente.

## Fuentes prioritarias y licencias consultadas
| Repositorio | Evidencia LICENSE (blob) | Uso |
|---|---|---|
| https://github.com/EL4CTEO/blender-skills | MIT, 3f709c423026e30972b83813fc8a58a71495abf0 | README 2.0.0: 32 skills, 45 herramientas; Blender 5.2/5.3. Adaptar metodología de inspección y exportación, no instalar runner incompatible |
| https://github.com/oh-ashen-one/blender-agent-skills | MIT, 05d1ce25f2348e67b9e4317be6fc51da30f12d4b | Construcción por etapas, control visual, verificación de rig |
| https://github.com/luckystrker/blender-skill | MIT, d34731a75ce1456f77d233c8e182d9de988ffed9 | Inspección de dimensiones, materiales y cuatro vistas |
La implementación de esta rama es propia, inspirada en esos flujos; no incorpora código upstream ni modelos externos. Si se copian porciones sustanciales MIT en otra fase, conservar copyright y permiso completos. Revisar licencias de dependencias y activos por separado.

## Matriz de continuidad
| Grupo | Fuentes | Decisión / próxima prueba |
|---|---|---|
| Automatización | Blender Skills, EL4CTEO, Blender Agent Skills, Blender Skill, CLI-Anything, MifBlender | Extraer acciones tipadas y QA, conservar CLI Direct Engine. CLI-Anything necesita identificar y auditar versión exacta. |
| Rig y movimiento | Riggermortis, Rigify, NoSlide, MediaToPose, Deep Motion Editing, FreeMoCap | Probar Rigify disponible y métricas de contacto de pie sobre clip local. No instalar todos. MediaToPose requiere identidad y licencia. |
| Anatomía | OpenSim, MPFB2, 3D Slicer, Liber Anatomiae REMLO | Geometría educativa y biomecánica separadas; inventario y licencia por archivo antes de uso comercial. No inferir exactitud clínica. |
| GIS/BIM | BlenderGIS, Blosm, IfcOpenShell | Primero intercambio IFC/DXF en copia; controlar unidades y licencia de geodatos. |
| CAD | FreeCAD MCP, SolidCraft, SolidCore, Sculta, build123d, CadQuery, OpenSCAD | Conservar FreeCAD Flatpak y OpenSCAD; comparar volumen/STEP con un candidato. No duplicar kernel. |
| Web | Three.js, Meshoptimizer, WebXR, glTF Validator | Three.js existente; validación GLB opcional ya publicada; medir tamaño y tiempo antes de optimizar copias. |
| Geometría | Open3D, MeshLab, CloudCompare | Comparar operaciones específicas de malla y nube de puntos sin instalar tres suites. |
| Asistente | Agent Reach, Ultron | ECOAGENT existente; recuperar identidad exacta de Ultron; no instalar agente no auditado. |
Los candidatos no marcados como existentes o implementados siguen sin aceptación. Fuente de cada activo anatómico y derecho de redistribución pendientes.

## Aceptación en Linux
Desde raíz de esta rama:
```bash
node --test direct/ecoagent_views_linux.test.mjs
blender --background --factory-startup --disable-autoexec --threads 2 --python-exit-code 1 --python direct/studio_mesh_audit.py -- --self-test
ECOBLEND_REVIEW_JOB=job-studio-uy64pzow python3 direct/review_linux.py
```
Usar Node portátil de ECOAGENT si Node no está en PATH. La revisión no regenera la vivienda. No publicar PNG privados. Validar todas las vistas antes de declarar hiperrealismo. Si cambia la revisión del GLB, repetir la captura de esa revisión de forma explícita.

## Segunda adaptación: contacto de pies
Inspirada en el problema abordado por NoSlide y Retarget (implementación propia, no código copiado). contact_drift.py calcula distancia horizontal máxima, recorrido acumulado, deriva final, rango vertical y velocidad media en metros. studio_contact_audit.py muestrea el marcador de un hueso del rig en intervalos de apoyo definidos explícitamente, evalúa transformaciones mundiales, respeta unidades y restaura el fotograma. No detecta apoyos automáticamente ni modifica animaciones; el marcador no es una medición de colisión de la suela. Tres pruebas de matemáticas, una prueba Blender sintética y workflow Linux dedicado. También se restringe el visor al GLB seleccionado y se rechazan informes con errores JS. Pendiente CI y prueba de clip/modelo real.
