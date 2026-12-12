# EcoBlend Linux · revisión del 12 de diciembre de 2026

## Receptor

El panel 0.9.25 responde en /health con receiver=false. La rama incorpora 0.9.25-link1 con persistencia voluntaria y consulta cada 10 segundos. El botón de recepción permite consultar. La autorización para ejecutar es independiente. Verificar last_success, last_error y last_job antes de ejecutar. No repetir la prueba polygon_frame de noviembre. El error 429 del conector visual se diagnostica por separado.

Desde la raíz, python3 direct/receiver_check.py consulta solo el equipo local. Cinco casos simulados de clasificación pasaron. El umbral de 40 segundos es orientativo. La versión antigua carece de marcas de tiempo. Pendiente prueba en el equipo.

## Selección técnica

Revisión preliminar de README.md y LICENSE en la rama predeterminada, hasta 60 líneas por archivo. El identificador es el prefijo del blob del README. Un guion indica lectura no obtenida. La primera línea de LICENSE solo sirve de pista. Falta revisar textos completos, activos, dependencias, versiones y ejecutar pruebas aisladas antes de distribuir.

| Fuente | README | Inicio de LICENSE | Uso propuesto y prueba |
|---|---|---|---|
| [CadQuery/cadquery](https://github.com/CadQuery/cadquery) | 090c3514 | CadQuery | Comparar volumen y reimportación STEP con FreeCAD |
| [DeepMotionEditing/deep-motion-editing](https://github.com/DeepMotionEditing/deep-motion-editing) | 38b71dd0 | — | Medir contactos, escala y deformación en copia de marcha |
| [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | cc90f580 | MIT License | Solo guía. Validar API en Blender 4.0.2 antes de portar |
| [FreeCAD/FreeCAD](https://github.com/FreeCAD/FreeCAD) | 243cb03c | GNU LESSER GENERAL PUBLIC LICENSE | Comparar volumen y reimportación STEP con FreeCAD |
| [IfcOpenShell/IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) | e21f8f9a | — | Probar escala, coordenadas y aberturas en escena reducida |
| [KBSBAUDRICE/Retarget](https://github.com/KBSBAUDRICE/Retarget) | 4770267a | GNU GENERAL PUBLIC LICENSE | Medir contactos, escala y deformación en copia de marcha |
| [KhronosGroup/glTF-Validator](https://github.com/KhronosGroup/glTF-Validator) | 3e0e5c77 | Apache License | Comparar GLB original y copia, materiales, escala y clips |
| [KittyCAD/modeling-app](https://github.com/KittyCAD/modeling-app) | 605c711b | The MIT License (MIT) | Comparar volumen y reimportación STEP con FreeCAD |
| [Mwni/blender-animation-retargeting](https://github.com/Mwni/blender-animation-retargeting) | bf4c072f | — | Medir contactos, escala y deformación en copia de marcha |
| [TokisanGames/Terrain3D](https://github.com/TokisanGames/Terrain3D) | 86e9e004 | — | Probar escala, coordenadas y aberturas en escena reducida |
| [domlysz/BlenderGIS](https://github.com/domlysz/BlenderGIS) | 36fb7e71 | GNU GENERAL PUBLIC LICENSE | Probar escala, coordenadas y aberturas en escena reducida |
| [donmccurdy/glTF-Transform](https://github.com/donmccurdy/glTF-Transform) | ec532bce | — | Comparar GLB original y copia, materiales, escala y clips |
| [freemocap/freemocap](https://github.com/freemocap/freemocap) | 707eee3d | GNU AFFERO GENERAL PUBLIC LICENSE | Medir contactos, escala y deformación en copia de marcha |
| [godotengine/godot-blender-exporter](https://github.com/godotengine/godot-blender-exporter) | b9c95c5c | — | Comparar GLB original y copia, materiales, escala y clips |
| [google/model-viewer](https://github.com/google/model-viewer) | 8fa28b8d | Apache License | Comparar GLB original y copia, materiales, escala y clips |
| [grgr/no_slide](https://github.com/grgr/no_slide) | 926c480d | GNU GENERAL PUBLIC LICENSE | Medir contactos, escala y deformación en copia de marcha |
| [guillaumeblanc/ozz-animation](https://github.com/guillaumeblanc/ozz-animation) | 15311e86 | — | Medir contactos, escala y deformación en copia de marcha |
| [gumyr/build123d](https://github.com/gumyr/build123d) | — | — | Resolver ruta y versión |
| [jrouwe/JoltPhysics](https://github.com/jrouwe/JoltPhysics) | edf527f0 | Copyright 2021 Jorrit Rouwe | Simular colisión y recorrido por una puerta en motor separado |
| [knee-koh/MarIOnette](https://github.com/knee-koh/MarIOnette) | 51ec9c4b | — | Simulación y revisión de dimensiones con KiCad |
| [libevm/agent-skills](https://github.com/libevm/agent-skills) | 203530fc | — | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [luckystrker/blender-skill](https://github.com/luckystrker/blender-skill) | 7f32f4c5 | MIT License | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [mattjamo/bpy_skill](https://github.com/mattjamo/bpy_skill) | 26867f82 | Apache License | Solo guía. Validar API en Blender 4.0.2 antes de portar |
| [mifsopo1/MifBlender](https://github.com/mifsopo1/MifBlender) | 56ab79eb | — | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [mozman/ezdxf](https://github.com/mozman/ezdxf) | bddd26af | MIT License | Probar escala, coordenadas y aberturas en escena reducida |
| [mrdoob/three.js](https://github.com/mrdoob/three.js) | 7237aa51 | The MIT License | Comparar GLB original y copia, materiales, escala y clips |
| [neka-nat/freecad-mcp](https://github.com/neka-nat/freecad-mcp) | a86b8c9c | MIT License | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [nortikin/sverchok](https://github.com/nortikin/sverchok) | ff282d93 | GNU GENERAL PUBLIC LICENSE | Probar escala, coordenadas y aberturas en escena reducida |
| [oh-ashen-one/blender-agent-skills](https://github.com/oh-ashen-one/blender-agent-skills) | 1161321d | MIT License | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [opengeos/segment-geospatial](https://github.com/opengeos/segment-geospatial) | 5d638377 | MIT License | Probar escala, coordenadas y aberturas en escena reducida |
| [openscad/openscad](https://github.com/openscad/openscad) | 68e05c3e | — | Comparar volumen y reimportación STEP con FreeCAD |
| [opensim-org/opensim-core](https://github.com/opensim-org/opensim-core) | bd4f7487 | — | Medir contactos, escala y deformación en copia de marcha |
| [recastnavigation/recastnavigation](https://github.com/recastnavigation/recastnavigation) | db009aa9 | — | Simular colisión y recorrido por una puerta en motor separado |
| [remiehneppo/blender-skills](https://github.com/remiehneppo/blender-skills) | 20aa3990 | — | Solo guía. Validar API en Blender 4.0.2 antes de portar |
| [scenario-labs/scenario-agent-skills](https://github.com/scenario-labs/scenario-agent-skills) | — | — | Resolver ruta y versión |
| [scenario-labs/skills](https://github.com/scenario-labs/skills) | 63a3d172 | MIT License | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [tangency-labs/solidcore](https://github.com/tangency-labs/solidcore) | 85a2ef5c | Copyright (c) 2020-2026 NVIDIA CORPORATION & AFFILIATES. All righ | Comparar volumen y reimportación STEP con FreeCAD |
| [tangency-labs/solidcraft](https://github.com/tangency-labs/solidcraft) | 6998d7ca | — | Comparar volumen y reimportación STEP con FreeCAD |
| [tomana/agent_skills](https://github.com/tomana/agent_skills) | 66a16284 | MIT License | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |
| [wrong-nebula/sculta](https://github.com/wrong-nebula/sculta) | 9f1bac41 | GNU GENERAL PUBLIC LICENSE | Solo guía. Validar API en Blender 4.0.2 antes de portar |
| [xenoaitham/riggermortis](https://github.com/xenoaitham/riggermortis) | 6825cc7b | MIT License | Medir contactos, escala y deformación en copia de marcha |
| [yaqwsx/KiKit](https://github.com/yaqwsx/KiKit) | a4778d57 | — | Simulación y revisión de dimensiones con KiCad |
| [yaqwsx/PcbDraw](https://github.com/yaqwsx/PcbDraw) | 0c7b0fb0 | MIT License | Simulación y revisión de dimensiones con KiCad |
| [zeux/meshoptimizer](https://github.com/zeux/meshoptimizer) | c82078c9 | — | Comparar GLB original y copia, materiales, escala y clips |
| [zixwei/Skillpedia](https://github.com/zixwei/Skillpedia) | 5d0e292b | MIT License | Extraer operaciones JSON y comprobar reversión sin ejecutar servicios externos |

## Revisión visual de 49 capturas

- Arquitectura. Adoptar secuencia plano, escala, muros, luz, mobiliario, sonido y comparación fotográfica. BlueprintTo3D, Treepedia, detectree y DeepForest requieren confirmar origen y datos. Probar una parcela con escala conocida.
- Animación. OpenToonz, Friction y Synfig como editores externos de capas 2D. FreeMoCap para movimiento. Effekseer y OpenVDB bajo demanda. Comparar duración y FPS con FFmpeg.
- Juegos. Evaluar GameFactory-3A, Godot AI, gamedev-skills, awesome-gamedev-skills y Claude-Code-Game-Studios como guías. Posponer Unity MCP y Unreal MCP. Terrain3D, Jolt, Recast y ozz-animation requieren verificar motor y versión. No asumir compatibilidad con Godot 3.5.
- Referencia e investigación. ShaderAgent, Gaussian-Splat-Lite, Nerfstudio, HelixWorld y FOCUS requieren revisar costos de memoria y derechos de datos. Separar investigación de producción. Damage Control y los ejemplos urbanos son referencias visuales.
- Sin identidad o pertinencia confirmada para el núcleo 3D. Ultron, OpenBot, OpenMontage, NVAI-open, Pooled, Harness2, Sellbird y Uberdesigner. No instalar desde capturas.
- Mantener el perfil de dos hilos, pruebas secuenciales y texturas iniciales de 1024 px. Conservar originales. No se han instalado componentes externos.
