# EcoBlend Studio | Plan de integración de Pascal para Instant

## Protocolo de ejecución

En GitHub revisa feature/pascal-architecture-engine, su PR, el último SHA, Actions y AUTONOMOUS_STATE.json. Retoma la primera tarea pendiente, implementa código y pruebas, corrige errores y sigue mientras haya capacidad. Comprueba si hubo cambios concurrentes antes de escribir. No fuerces actualizaciones ni dupliques PR. Base inicial feature/dxf-solid-pipeline (#19). Porta por separado a feature/windows-dxf-solid-pipeline (#20). Si la base fue fusionada, identifica la rama que recibió el código.

Registra etapa, SHA probado, comando, enlace CI, omisiones, bloqueos y siguiente tarea. Distingue contratos, motores, navegador y validación privada. Actualiza el estado y, según corresponda, ROADMAP.md, TEST_REPORT.md, CHANGELOG.md, PENDING_TASKS.md y KNOWN_ISSUES.md. Si falta hardware, continúa con otra mejora online. No declares resultados sin pruebas.

## P1 | Primer cambio implementable

- [ ] Leer direct/DXF_SOLID_PIPELINE.md, direct/dxf_solid_pipeline.py y direct/dwg_solid_pipeline.py. Crear direct/pascal_bridge.py y direct/test_pascal_bridge.py. Reutilizar prepare y mantener la comprobación de integridad del DXF derivado de DWG.
- [ ] Admitir primero muros rectangulares seleccionados explícitamente con eje, espesor, altura y nivel confirmados. Contrastar contorno y eje. Reportar perfiles ambiguos o incompatibles por ID, sin inventar datos ni omitir piezas en silencio.
- [ ] Generar scene.pascal.json con nodes, rootNodeIds, jerarquía site/building/level/wall e IDs estables. Validar contra una versión fijada de @pascal-app/core. No asignar linderos ficticios al predio. Transformar XYZ local CAD en mm a [X,Z,-Y]/1000 en metros. Aplicar la elevación una sola vez. Conservar origen reversible, unidades, handle e ID en mapa privado separado.
- [ ] Usar muro sintético de 4000 × 200 × 2700 mm, trasladado y rotado, repetido en mm y m. Verificar 4 × 0,2 × 2,7 m, volumen 2,16 m³, error de retorno de vértices ≤0,1 mm para esta prueba, IDs repetibles y original intacto. Rechazar duplicados, números no finitos, contornos abiertos, formas cóncavas como muro simple y escala sin confirmar.
- [ ] Ejecutar python -m unittest discover -s direct -p 'test_pascal_bridge.py' -v y regresiones DWG/DXF. Añadir CI que incluya las rutas nuevas en Linux y Windows. Comprobar carga real con Pascal además del JSON. No confundir CI de otra revisión con esta.

## P2 | Editor opcional

- [ ] Añadir «Editar en Pascal» al panel en página aislada con carga diferida, una escena por instancia y versiones fijadas de core, nodes, editor y viewer. Registrar builtinPlugin una vez. Mantener la galería disponible sin Node o WebGPU. Usar recursos locales.
- [ ] Guardar por proyecto y revisión. Probar editar espesor, deshacer, guardar, reabrir, rechazar cambios obsoletos y alternar proyectos sin mezclar escenas. Conservar plano y FreeCAD originales. Comparar cambios antes de regenerar sólidos.

## P3 | Edificación y Blender

- [ ] Añadir losas, columnas, puertas y ventanas vinculadas al muro, escaleras y cubiertas. Probar huecos, encuentros y cantidades. En IFC separar mallas y objetos paramétricos, informar pérdidas e inferencias.
- [ ] Evaluar pascalorg/pascal-blender para JSON y pascalorg/blender-addon para GLB por separado. Revisar licencias MIT y GPL respectivamente. Probar versiones, IDs, plantas, reimportación sin duplicados y materiales PBR. No asumir exportación inversa.
- [ ] Diferenciar exportación completa y selección visible. Verificar GLB, cotas, inventario y privacidad. Probar navegación en visor 8788 además de HTTP.

## P4 | Automatización y rendimiento

- [ ] Conectar ECOAgent mediante MCP local autenticado, un cliente por servicio. Aislar proyectos y probar lectura, edición, conflicto y recuperación.
- [ ] Medir carga, RAM, GPU y fluidez en 2D, móvil y escritorio. Probar controles táctiles, colisiones, puertas, RA y Quest por separado. Evaluar Rust donde las mediciones justifiquen el cambio.

## P5 | Entrega

- [ ] Verificar instaladores, actualización, respaldo y restauración en Windows y Linux sin mezclar lanzadores. Documentar versiones y limitaciones.
- [ ] Solo datos sintéticos en GitHub, incluidos logs y artefactos. En privado contrastar dos cotas independientes, niveles y cubierta con el expediente autorizado. Validar primero el modelo vacío y luego el amoblado. Registrar discrepancias. No certificar estructura. Mantener los demás objetivos de EcoBlend.

## Referencias

- https://github.com/pascalorg/editor/tree/main/fixtures/viewer-live
- https://github.com/pascalorg/editor/tree/main/packages/core/src/schema/nodes
- https://github.com/pascalorg/editor/tree/main/packages/editor
- https://github.com/pascalorg/editor/tree/main/packages/ifc-converter
