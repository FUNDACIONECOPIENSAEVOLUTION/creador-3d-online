# Integración de motores y skills externos — fase 1
Estado: candidatos, no instalados ni certificados.
Mantener Direct Engine, trabajos JSON autorizados, sin MCP para Blender/FreeCAD ni ejecución remota arbitraria.
## Registro
| Proyecto | URL | Decisión |
|---|---|---|
| Blender Skills | https://github.com/EL4CTEO/blender-skills | Auditar licencia, versión y scripts; adaptar procedimientos a STUDIO_SKILLS |
| FreeCAD MCP | https://github.com/neka-nat/freecad-mcp | Referencia de operaciones; adaptar a CLI local, no instalar servidor |
| build123d | https://github.com/gumyr/build123d | Primer motor CAD opcional; entorno Python aislado |
| CadQuery | https://github.com/CadQuery/cadquery | Alternativa CAD, evitar duplicar dependencias |
| OpenSCAD | https://github.com/openscad/openscad | CLI opcional |
| SolidCraft | https://github.com/tangency-labs/solidcraft | Evaluar CLI y STEP |
| SolidCore | https://github.com/tangency-labs/solidcore | Evaluar como dependencia, no instalar separado |
| Sculta | https://github.com/wrong-nebula/sculta | Evaluar CLI y memoria |
| FreeCAD | https://github.com/FreeCAD/FreeCAD | Conservar versión funcional |
| Zoo | https://github.com/KittyCAD/modeling-app | Diferir por dependencia externa potencial |
## Puerta de aceptación
Inventario local Windows/Linux: versiones, rutas, RAM, Python y motor de juegos. Verificar licencias y fijar revisiones antes de incorporar código. Prueba CAD: bloque 40x30x10 mm con agujero pasante de diámetro 8 mm; volumen esperado 12000-160*pi mm³. Validar sólido, STEP reimportado, GLB en metros, memoria y tiempo. No cambiar job.json ni instalar dependencias hasta comprobar agente local. Mantener archivos privados locales.
## Skills por módulo
Architecture: dimensiones verificadas, IDs de superficies, UV y revisión visual.
Anatomy: capas, procedencia, licencia y revisión anatómica.
Engineering: unidades, tolerancias, sólidos válidos y reimportación STEP.
Games: topología, rig, clips y prueba en motor.
Product: PBR, iluminación, cámaras y exportación.
