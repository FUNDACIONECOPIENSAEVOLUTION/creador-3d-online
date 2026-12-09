# Registro de continuidad EcoBlend / ECOIA — 2026-12-09
Consultar antes de diagnosticar o instalar. Un probe fallido no invalida evidencia histórica. No confundir presencia, ejecución y validación.
## Evidencia
- Linux: Blender 4.0.2, Godot 3.5.2, KiCad 7.0.11 registrados en INTEGRATION_ROADMAP_20261208.md.
- FreeCAD Flatpak org.freecad.FreeCAD; CLI interno /app/freecad/bin/FreeCADCmd; adaptador direct/freecad_linux.sh. No reinstalar por ausencia en PATH.
- Conversación 8 dic: ejecución cad_visual_v0929.py job-cad-63eb7ccbc7c266a690c12f07 --apply. Resultado exitoso referido en conversación posterior; conservar como antecedente, falta adjuntar informe original para auditoría independiente.
- 9 dic: salida terminal del usuario confirma FFmpeg smoke true, Blender/Godot/KiCad/Node probes true, SQLite test OK, alias abre diseno y abre estudio guardados, acceso directo instalado. FreeCAD false en diagnóstico anterior por omisión del adaptador; corregido en código, nueva prueba pendiente.
- ECOIA original ~/ECOIA/ecoia.py, Vosk español, eSpeak, Qwen 0.5B, llama.cpp; memoria SQLite comprobada; install_ecoia_voice.py publicado, prueba de voz pendiente.
## Integración por módulos
| Candidatos | Adaptación | Aceptación |
|---|---|---|
| MifBlender https://github.com/mifsopo1/MifBlender | Solo addon MIT, revisar avisos y fijar versión; no copiar servidor restrictivo ni manual NC-ND | Operaciones tipadas, lectura posterior, rollback de copia, prueba bpy 4.0/4.4 |
| Bruno Builders https://bruno.builders/skills y skills Blender del roadmap | Convertir guías a procedimientos JSON/CLI, no depender de Claude Code | Caso de arquitectura con medidas y revisión |
| ezdxf, IfcOpenShell, BlenderGIS, Sverchok, Blosm, OpenTopography, Copernicus, Open-Meteo | Importación selectiva y datos con licencia | Escala, CRS, aberturas, atribución |
| build123d, CadQuery, OpenSCAD, SolidCraft, Sculta | Evaluar sin sustituir FreeCAD validado | STEP, volumen, tolerancias |
| Rigify, Retarget, NoSlide, Riggermortis, FreeMoCap, Deep Motion Editing, Polyfork, Effekseer | Rig y clips bajo demanda | Contactos, deformación, licencia |
| Three.js, model-viewer, glTF Validator, meshoptimizer, glTF Transform, KTX2, PWA, WebXR | Visor móvil y libro QR; HTTPS para WebXR cuando requerido | GLB válido, prueba Android, offline, escala |
| OpenSim, Liber Anatomiae | Capas anatómicas, procedencia por activo | Revisión especializada, no uso clínico implícito |
| KiKit, PcbDraw, micro-ROS, Open Duck Mini V2 | Electrónica y robótica simulada | ERC/DRC, seguridad |
| Impeccable, UI UX Pro Max, Taste Skill | Guías de interfaz, no instalar agentes redundantes | Accesibilidad y móvil |
| Agent Reach, arXiv, Paper Orchestra, AutoInvent | Investigación mediante EcoAgent, fuentes verificadas | Trazabilidad y permisos |
| Vosk, eSpeak, SQLite, Piper, openWakeWord | ECOIA, conservar originales, aprendizaje autorizado | Voz, persistencia, revocación |
| Kimi K3, Lupa, ComfyUI, Nerfstudio | Aplazar por recursos o dependencia | Evaluación aislada antes de instalar |
Todos los candidatos externos siguen pendientes de auditoría individual de licencia, versión y prueba. Complementos comerciales y activos: consultar docs/auditoria/fuentes-licencias-2026-12-08.md. Inventario complementario: INTEGRATION_ROADMAP_20261208.md e integration_phase1.py.
## Regla de actualización
ChatGPT Web dirige, Direct Engine ejecuta JSON autorizado, sin MCP Blender/FreeCAD. No modificar stable_release.json ni job.json. No publicar datos privados. Una actualización no equivale a instalación de todos los candidatos. Mantener 2 hilos y pruebas secuenciales.

## Confirmación local posterior — 2026-12-09
Salida de terminal aportada por el usuario tras actualizar a 1081559: siete probes correctos (Blender, FFmpeg, FFprobe, Godot, KiCad, Node, FreeCAD); FFmpeg smoke true; SQLite test OK; FreeCAD Flatpak instalado y CLI exit 0, FreeCAD 1.1.4 Revision 45039 (Git). ECOIA integral generado y compilado; voz aún no probada. Accesos directos instalados. Puertos sin escucha durante diagnóstico; no implica fallo. No reinstalar FreeCAD por ausencia en PATH. Esta confirmación sustituye el estado pendiente del probe anterior, no constituye una nueva prueba de conversión CAD.

## QA Blender — 2026-12-09
Usuario ejecutó studio_mesh_audit.py --self-test en Blender 4.0.2, dos hilos, commit 979ea42. Resultado ECOBLEND_QA_OK y Blender quit. Validados conteo de 12 triángulos y ausencia de bordes abiertos en cubo de prueba; no implica validación de todos los campos ni modelos complejos.
