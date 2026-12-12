# EcoBlend Linux · inventario de integración y recorridos · 12 diciembre 2026

Alcance verificable del [registro previo](AUDITORIA_LINUX_20261212.md), el catálogo de integration_phase1.py, las capturas analizadas y los [perfiles locales](STUDIO_SKILLS.md). Una referencia puede aparecer en varias categorías. Una guía orienta el trabajo y no equivale a una extensión activa. Las capturas sin autor ni URL quedan abiertas. El registro histórico no prueba que estén todos los enlaces de todas las conversaciones.

## Verificado

- Casa 48 en ASUS. Blender, visor Three.js, proyecto de 146 mallas y recorrido WebGL local con colisiones. Indexador Rust activado tras comparar 26,54 ms frente a 62,64 ms en Python. El ahorro se limita al empaquetado. Los complementos externos se auditan por separado.
- En laboratorio. Cycles CPU, auditoría de mallas, exportación GLB y rectificación fotográfica con dos imágenes de prueba. La página autónoma conserva colores base, no las fotos del GLB.
- Nuevo perfil de juegos aplicado a arquitectura. Máscara de contacto de 512 × 512 reutilizada, sombreado por fragmento, variación horaria manual, luces locales aproximadas y detalle procedural en suelo y madera. Solo para la distribución Casa 48. No calcula visibilidad de las lámparas a través de muros. GLES compilado y enlazado en Mesa. Validar FPS y apariencia en el ASUS. Se conserva la indexación. No se ha instalado ningún motor adicional.

## Procedimiento reutilizable

Desde la raíz ejecutar `python3 direct/studio_light_linux.py projects/job-studio-uy64pzow/recorrido.html` sobre el original sin indexar. Abrir recorrido-luz.html. Alternar los tres horarios y comprobar cinco vistas, cubierta, puerta de entrada y mobiliario. Mantener recorrido-ligero.html como control. Las demos nuevas toman la plantilla automáticamente. Para fotografías usar el panel 8789 y el GLB del visor 8788.

## Guías y candidatos por área

### Architecture

- Guías y referencias — Bruno Builders, 133 architecture skills.
- Recursos del catálogo — ezdxf, IfcOpenShell, BlenderGIS, Blosm, Sverchok, OpenTopography, Copernicus, Open-Meteo, Pocket City (identity pending).

### Engineering

- Guías y referencias — FreeCAD MCP (methods only), Patent Studio.
- Recursos del catálogo — build123d, CadQuery, OpenSCAD, SolidCraft, Sculta, SolidCore, KiKit, PcbDraw, Open Duck Mini V2, Stockpile (reference only).

### Anatomy

- Guías y referencias — asset provenance and clinical review.
- Recursos del catálogo — OpenSim, Liber Anatomiae, FreeMoCap.

### Games

- Guías y referencias — Game Studio skills, Blender Skills, ShaderAgent.
- Recursos del catálogo — Rigify, Riggermortis, Retarget, NoSlide, Deep Motion Editing, Marionette, Effekseer, Polyfork, Teardown (reference only).

### Product

- Guías y referencias — Blender Skills, Visual Audit.
- Recursos del catálogo — FFmpeg, OpenVDB, Nerfstudio.

### Web

- Guías y referencias — Impeccable, UI UX Pro Max, Taste Skill.
- Recursos del catálogo — Three.js, glTF Validator, meshoptimizer, glTF Transform, model-viewer, Tiiny Host (optional).

### Research

- Guías y referencias — AutoInvent, arXiv, Paper Orchestra.
- Recursos del catálogo — Agent Reach via ECOAGENT, Kimi K3 in C (deferred).

## Repositorios identificados

La columna de prueba describe el siguiente paso del registro original. Three.js tiene uso confirmado en el visor. El exportador de Blender ya entrega GLB. Esto no presupone haber instalado las demás herramientas. Antes de incorporar cada dependencia, comprobar versión de Blender, licencia íntegra del código y recursos, consumo y prueba reversible en una copia. Para las guías de versiones superiores, portar únicamente métodos compatibles.

| Repositorio | Prueba propuesta |
|---|---|
| [CadQuery/cadquery](https://github.com/CadQuery/cadquery) | Comparar volumen y reimportación STEP con FreeCAD |
| [DeepMotionEditing/deep-motion-editing](https://github.com/DeepMotionEditing/deep-motion-editing) | Medir contactos, escala y deformación en copia de marcha |
| [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | Solo guía. Validar API en Blender 4.0.2 antes de portar |
| [FreeCAD/FreeCAD](https://github.com/FreeCAD/FreeCAD) | Comparar volumen y reimportación STEP con FreeCAD |
| [IfcOpenShell/IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) | Probar escala, coordenadas y aberturas en escena reducida |
| [KBSBAUDRICE/Retarget](https://github.com/KBSBAUDRICE/Retarget) | Medir contactos, escala y deformación en copia de marcha |
| [KhronosGroup/glTF-Validator](https://github.com/KhronosGroup/glTF-Validator) | Comparar GLB original y copia, materiales, escala y clips |
| [KittyCAD/modeling-app](https://github.com/KittyCAD/modeling-app) | Comparar volumen y reimportación STEP con FreeCAD |
| [Mwni/blender-animation-retargeting](https://github.com/Mwni/blender-animation-retargeting) | Medir contactos, escala y deformación en copia de marcha |
| [TokisanGames/Terrain3D](https://github.com/TokisanGames/Terrain3D) | Probar escala, coordenadas y aberturas en escena reducida |
| [domlysz/BlenderGIS](https://github.com/domlysz/BlenderGIS) | Probar escala, coordenadas y aberturas en escena reducida |
| [donmccurdy/glTF-Transform](https://github.com/donmccurdy/glTF-Transform) | Comparar GLB original y copia, materiales, escala y clips |
| [freemocap/freemocap](https://github.com/freemocap/freemocap) | Medir contactos, escala y deformación en copia de marcha |
| [godotengine/godot-blender-exporter](https://github.com/godotengine/godot-blender-exporter) | Comparar GLB original y copia, materiales, escala y clips |
| [google/model-viewer](https://github.com/google/model-viewer) | Comparar GLB original y copia, materiales, escala y clips |
| [grgr/no_slide](https://github.com/grgr/no_slide) | Medir contactos, escala y deformación en copia de marcha |
| [guillaumeblanc/ozz-animation](https://github.com/guillaumeblanc/ozz-animation) | Medir contactos, escala y deformación en copia de marcha |
| [gumyr/build123d](https://github.com/gumyr/build123d) | Resolver ruta y versión |
| [jrouwe/JoltPhysics](https://github.com/jrouwe/JoltPhysics) | Simular colisión y recorrido por una puerta en motor separado |
| [knee-koh/MarIOnette](https://github.com/knee-koh/MarIOnette) | Simulación y revisión de dimensiones con KiCad |
| [libevm/agent-skills](https://github.com/libevm/agent-skills) | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [luckystrker/blender-skill](https://github.com/luckystrker/blender-skill) | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [mattjamo/bpy_skill](https://github.com/mattjamo/bpy_skill) | Solo guía. Validar API en Blender 4.0.2 antes de portar |
| [mifsopo1/MifBlender](https://github.com/mifsopo1/MifBlender) | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [mozman/ezdxf](https://github.com/mozman/ezdxf) | Probar escala, coordenadas y aberturas en escena reducida |
| [mrdoob/three.js](https://github.com/mrdoob/three.js) | Comparar GLB original y copia, materiales, escala y clips |
| [neka-nat/freecad-mcp](https://github.com/neka-nat/freecad-mcp) | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [nortikin/sverchok](https://github.com/nortikin/sverchok) | Probar escala, coordenadas y aberturas en escena reducida |
| [oh-ashen-one/blender-agent-skills](https://github.com/oh-ashen-one/blender-agent-skills) | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [opengeos/segment-geospatial](https://github.com/opengeos/segment-geospatial) | Probar escala, coordenadas y aberturas en escena reducida |
| [openscad/openscad](https://github.com/openscad/openscad) | Comparar volumen y reimportación STEP con FreeCAD |
| [opensim-org/opensim-core](https://github.com/opensim-org/opensim-core) | Medir contactos, escala y deformación en copia de marcha |
| [recastnavigation/recastnavigation](https://github.com/recastnavigation/recastnavigation) | Simular colisión y recorrido por una puerta en motor separado |
| [remiehneppo/blender-skills](https://github.com/remiehneppo/blender-skills) | Solo guía. Validar API en Blender 4.0.2 antes de portar |
| [scenario-labs/scenario-agent-skills](https://github.com/scenario-labs/scenario-agent-skills) | Resolver ruta y versión |
| [scenario-labs/skills](https://github.com/scenario-labs/skills) | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [tangency-labs/solidcore](https://github.com/tangency-labs/solidcore) | Comparar volumen y reimportación STEP con FreeCAD |
| [tangency-labs/solidcraft](https://github.com/tangency-labs/solidcraft) | Comparar volumen y reimportación STEP con FreeCAD |
| [tomana/agent_skills](https://github.com/tomana/agent_skills) | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [wrong-nebula/sculta](https://github.com/wrong-nebula/sculta) | Solo guía. Validar API en Blender 4.0.2 antes de portar |
| [xenoaitham/riggermortis](https://github.com/xenoaitham/riggermortis) | Medir contactos, escala y deformación en copia de marcha |
| [yaqwsx/KiKit](https://github.com/yaqwsx/KiKit) | Simulación y revisión de dimensiones con KiCad |
| [yaqwsx/PcbDraw](https://github.com/yaqwsx/PcbDraw) | Simulación y revisión de dimensiones con KiCad |
| [zeux/meshoptimizer](https://github.com/zeux/meshoptimizer) | Comparar GLB original y copia, materiales, escala y clips |
| [zixwei/Skillpedia](https://github.com/zixwei/Skillpedia) | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |

## Referencias adicionales de capturas

- Arquitectura. Adoptar secuencia plano, escala, muros, luz, mobiliario, sonido y comparación fotográfica. BlueprintTo3D, Treepedia, detectree y DeepForest requieren confirmar origen y datos. Probar una parcela con escala conocida.
- Animación. OpenToonz, Friction y Synfig como editores externos de capas 2D. FreeMoCap para movimiento. Effekseer y OpenVDB bajo demanda. Comparar duración y FPS con FFmpeg.
- Juegos. Evaluar GameFactory-3A, Godot AI, gamedev-skills, awesome-gamedev-skills y Claude-Code-Game-Studios como guías. Posponer Unity MCP y Unreal MCP. Terrain3D, Jolt, Recast y ozz-animation requieren verificar motor y versión. No asumir compatibilidad con Godot 3.5.
- Referencia e investigación. ShaderAgent, Gaussian-Splat-Lite, Nerfstudio, HelixWorld y FOCUS requieren revisar costos de memoria y derechos de datos. Separar investigación de producción. Damage Control y los ejemplos urbanos son referencias visuales.
- Sin identidad o pertinencia confirmada para el núcleo 3D. Ultron, OpenBot, OpenMontage, NVAI-open, Pooled, Harness2, Sellbird y Uberdesigner. No instalar desde capturas.
- Mantener el perfil de dos hilos, pruebas secuenciales y texturas iniciales de 1024 px. Conservar originales. No se han instalado componentes externos.

## Referencias de experiencia visual

- [3DVista](https://www.3dvista.com/es/project/visita-virtual-inmobiliaria/) para navegación inmobiliaria.
- [Matterport](https://discover.matterport.com/space/gdyQiVjtn9Z) para comparar con una vivienda capturada.
- [Mansion](https://editor.babylonjs.com/experiments/mansion) para materiales y efectos 3D de alta calidad. Evitar imponer 4K al ASUS.
- [Godot LightmapGI](https://docs.godotengine.org/es/4.x/tutorials/3d/global_illumination/using_lightmap_gi.html) como referencia para precalcular luz indirecta. Siguiente prueba propuesta con segunda UV y mapa de luz horneado en Blender. El sombreado actual no es un horneado físico.
