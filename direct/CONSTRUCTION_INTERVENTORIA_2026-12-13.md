# Interventoría Construction — 2026-12-13
## Alcance y evidencia
Auditoría estática de feature/windows-single-instance, inventario raíz/direct/ecocore/src/bin/src/tests y revisión de módulos activos. No certificación de ingeniería ni prueba de ejecución en Windows. Conservar release estable y todas las especialidades. Fuentes: STUDIO_SKILLS.md, architecture_plus_v092.py, design_interpreter_v08.py, cad_assembly_v0924.py, roof_engine_v099.py, roof_polygon_frame_v0921.py, reality_v092.py, reality_painter_v092.py, gallery_v0916.py, panel_v0925.py, studio_launcher_portable_v0925.py, stable_release.json, test_construction_windows.ps1, ecocore/src/bin/{eco_factory,eco_scale,eco_mep,eco_house_spec}.rs y ECOBLEND_DIGITAL_FACTORY.md.
## Hallazgos y acciones
| ID | Evidencia | Carencia / acción |
|---|---|---|
| A01 | Architecture Plus: planta rectangular, aberturas, divisiones, cubierta plana, inventario y exportación CAD-first | Extender a niveles, polígonos, escaleras, terreno, carpinterías y parámetros vinculados; IDs semánticos persistentes |
| A02 | Design Interpreter importa architecture_v05 y llama versión antigua | Migrar sin perder procedencia ni orientación de fotografías; pruebas regresión |
| A03 | Roof Engine, polygon frame, CAD Assembly (madera) | Integrar como submodelos CAD en mismo sistema XYZ; no duplicar; uniones y cálculo estructural pendientes |
| A04 | eco_mep: segmentos 12 sistemas, longitud y solape AABB entre sistemas diferentes | Corregir truncamiento de entrada por take(2001); conectividad, accesorios, capas y colisiones exactas; no es cálculo de ingeniería |
| A05 | eco_scale: AABB mm/m | Añadir control de topología/volumen y verificación GLB final; no equiparar AABB con equivalencia |
| A06 | Architecture revision_impact: comparación de registros de teselación | Persistencia de IDs, grafo de dependencias, regeneración por revisión, preservar versiones; no recalcula disciplinas |
| A07 | Reality: UV, fotos, PBR, normal/rugosidad, exportación | Preservar material por superficie estable; mapas físicos, iluminación, cámaras, animación y prueba de revisiones |
| A08 | Gallery: orbital, recorrido AABB de una planta, captura, capas de cubierta | Capas disciplinares, corte, transparencia, inspección, navegación exterior/multinivel, colisiones puertas y obstáculos reales |
| A09 | panel 0925 / launcher / test_construction_windows | Unificar rutas de binarios Rust; prueba de arranque, aprobación CAD, diagnóstico y render sin procesos duplicados |
| A10 | stable_release.json: 0.9.24; cambios experimentales | No promover hasta pruebas integrales y regresión en especialidades |
| A11 | Planes SVG y despieces existentes | TechDraw, plantas/cortes/fachadas, detalles, leyendas, escalas, cuadros y revisión; importación PDF/DXF/IFC aún no demostrada |
| A12 | src contiene personajes y animación; tests JS | Preservar Anatomy, EcoBiónica, Games, Engineering y Product; pruebas transversales sin imponer CAD a mallas |
## Modelo federado
Un proyecto con origen y niveles comunes, unidades CAD mm / visual m; grupos disciplinares y componentes únicos, relaciones host/puerto/red/circuito, fuente y revisión, estado de validación. No imponer diámetros, calibres, presiones ni capacidades ausentes. Mantener originales, versiones, modelo CAD maestro y exportación Blender sin rediseñar la geometría. Separar geometría constructiva de decoración y efectos.
## Inventario objetivo por disciplina
- Arquitectura: terreno, cimentaciones como referencia estructural, muros, losas, cubiertas, puertas/ventanas reales, escaleras, acabados, mobiliario, accesibilidad.
- Estructura: zapatas, vigas, columnas, losas, acero y conexiones; requiere cálculo y aprobación de especialista.
- Hidráulica: acometida, agua fría/caliente, válvulas, medidores, depósitos, bombas, accesorios, aparatos, aislamiento; pendientes y presiones según diseño aprobado.
- Saneamiento/pluvial: desagües, ventilación sanitaria, cajas, registros, drenajes, bajantes, canales y conexiones.
- Electricidad: acometida, medidor, tableros, protecciones, circuitos, conduits, cables diferenciados, cajas, interruptores, tomas, luminarias, tierra, rutas y mantenimiento. No confundir conduit con conductor.
- Datos/seguridad: canalización, cableado, red, sensores, comunicaciones, cámaras autorizadas.
- HVAC: ventilación, extracción de humo cuando aplique, aire acondicionado, ductos, rejillas, equipos, aislamiento y mantenimiento.
- Gas combustible: trazado y equipos según proyecto aprobado; no diseñar automáticamente.
- Incendio/emergencia: detección, alarma, iluminación de emergencia, señalización, evacuación, extintores, redes de agua y rociadores si corresponde; gases de extinción CO2 o agentes limpios solo como sistemas especiales en proyectos aprobados; riesgo de asfixia; no proponer retirar oxígeno de zonas ocupadas. Diferenciar ventilación/extracción de humo de reducción de oxígeno. Modelar datos aprobados sin instrucciones de descarga, concentración ni dimensionamiento automático.
- Coordinación: colisiones red-red, red-estructura y red-arquitectura; penetraciones autorizadas, tolerancias y espacios de acceso; distinguir cruces válidos y conexiones de conflictos. Revisar especialidades antes de aprobar.
- Documentación: plantas disciplinares y coordinadas, cortes, detalles, simbología, cuadro equipos, circuitos, cantidades y presupuesto unitario; fuentes y supuestos.
- Visual: texturas PBR, iluminación día/noche, cámaras, interiores/exteriores, decoración, render CPU bajo demanda, GLB ligero, navegación, selección de capas y realidad aumentada.
## Plan por dependencias y aceptación
P0 estabilizar rama: compilar Rust en ruta común, pruebas actuales, arranque panel/visor, demo CAD-first real; conservar release.
P1 modelo maestro: IDs estables, origen, nivel, grupos, fuente y revisión; importación controlada de planos, ediciones paramétricas, exportación y revisión.
P2 MEP: ampliar eco_mep existente con grafo y componentes, adaptador FreeCAD paramétrico, rutas autorizadas, conexiones y reporte de interferencias exactas; validar una instalación de prueba por disciplina. No generar ingeniería automáticamente.
P3 federación: incorporar cubiertas/ensamblajes existentes, coordinación de todas las disciplinas y regeneración de derivados con revisión de impacto.
P4 documentación: TechDraw y exportaciones comprobadas, cantidades de sólidos y redes, presupuesto con precios locales trazables, expedientes y estados.
P5 visualización: extender Gallery con filtros y secciones; Reality con materiales y cámaras/luces; render final y GLB navegable desde misma revisión.
P6 pruebas: vivienda sintética de una planta, después multinivel; recorridos, cambios de plano y redes, colisiones, materiales, consumo, archivo de evidencia, regresión de especialidades. Promover solo tras aprobación.
## Criterios de salida
No conflictos geométricos sin resolución/justificación; conexiones comprobadas por sistema; revisión profesional de especialidades según jurisdicción; correspondencia CAD/visual; planos y cantidades derivados de misma revisión; navegación sin atravesar obstáculos, puertas probadas; capturas reales interior/exterior; rendimiento medido localmente, sin objetivos inventados; originales intactos. No afirmar certificación por render, AABB, o simulación visual.
## Limitaciones de la auditoría
No se obtuvo árbol recursivo completo; inventario por directorios y lectura focalizada de archivos. No se inspeccionaron todos los activos históricos ni repositorios externos de especialidades. Sin acceso confirmado a ejecución Windows, ni planos reales aprobados ni normas de una jurisdicción específica verificadas. Las acciones propuestas son pendientes, no funcionalidades terminadas.

## Coordinación BIM profesional — contraste con herramientas existentes
- Referencias: Autodesk Navisworks clash test (https://www.autodesk.com/learn/ondemand/curated/navisworks-quick-start-guide/6UCVkUzons8ozgIXluvU6n), coordinación Revit/Navisworks (https://www.autodesk.com/learn/ondemand/course/identify-and-resolve-clash-and-constructability-issues-between-revit-and), IFC IfcOpeningElement (https://standards.buildingsmart.org/IFC/DEV/IFC4_3/HTML/lexical/IfcOpeningElement.html), FreeCAD BIM (https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/BIM_Workbench.md).
- Reutilizar BIM Pipe y Connector de FreeCAD cuando la API instalada se compruebe; no reconstruir herramientas nativas. Los cilindros actuales son envolventes de coordinación, no tuberías fabricables. Investigar puertos y conectividad explícita antes de declarar redes funcionales.
- Diferenciar interferencia física (hard clash), distancia libre (clearance), contacto/conexión prevista, canalización empotrada autorizada y reserva de paso. Mantener solicitud de abertura separada de abertura aprobada y ejecutada; relacionar host, red, revisión, responsable y evidencia. Una intersección cero no implica autorización ni cumplimiento.
- No aplicar cortes automáticos a estructuras. Resolver conflictos en CAD maestro, volver a exportar y repetir coordinación. Registrar tolerancias por disciplina con fuente aprobada; no inventar separaciones.
- La prueba E_Opening por una abertura de puerta es exclusivamente regresión geométrica, no trazado eléctrico válido. Añadir caso de reserva técnica aprobada, interferencia sin reserva, reserva insuficiente, proximidad, conexión prevista y conductores dentro de canalización; no ocultar conflictos por categorías completas.
- Priorizar geometría y conectividad, instalaciones mantenibles y documentación IFC/TechDraw antes de detalle visual de conductores individuales; nivel de detalle según entregable. Mantener capas y visualización AR como apoyo, no certificación de obra.
