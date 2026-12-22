# EcoBlend: referencia obligatoria para pruebas funcionales
Decisión del operador, 2026-12-22. La finca sede campestre es el único caso de aceptación funcional para arquitectura, hiperrealismo, CAD, edición, visor y RA. Los planos, fotos, videos y modelos privados se mantienen en almacenamiento local y privado, nunca en GitHub ni en el buzón público. No sustituir la finca por Casa48/Casa60. Las pruebas unitarias mínimas solo verifican contratos de software, no constituyen aceptación arquitectónica.

## Diseño recuperado
- Documento arquitectónico oficial: dos niveles; trabajar siempre con DWG/DXF, escala, cotas y revisión confirmadas. Inventario de zonas, aberturas, desniveles, estructuras y materiales por identificador.
- Cubierta colonial PVC rojo/naranja; pendiente del 35% según plano. Secundarias 50×100 mm, 800 mm entre ejes en planta según revisión del diseño; paralelas a la dirección de caída/flecha de cada faldón; la cara de 50 mm toca la cubierta. Principales 100×100 mm preliminares para perímetros, encuentros, cumbreras, limatesas y cruces. Resolver limahoyas, apoyos, conexiones y sección por faldón con el plano y el profesional; no aplicar automáticamente espesores o perfiles genéricos. No emitir certificación estructural.
- Columnas, vigas, balaustradas en madera; muros ladrillo, piso rojo cuadriculado; mantener piezas, materiales, identificadores y direcciones editables.
- Primero espacio vacío, después amueblado; la geometría fuente no se sobrescribe.

## Gates de aceptación (por cada revisión)
1. Recuperar original DWG, PDF y DXF derivados; confirmar unidades, niveles, escala, límites, cotas, orientación y capas. Registrar SHA-256 y referencias de forma privada.
2. Separar geometría por plantas y elementos; validar muros, aberturas, escaleras, balcones, columnas y estructura. No inferir alturas ocultas a partir de fotos.
3. Recuperar cada polígono de cubierta y flechas de pendiente, unión a cotas absolutas; generar estructura con `roof_polygon_frame_v0921.py`; verificar separación, dirección, miembros principales, contacto real con teja, cruces y ausencia de piezas faltantes. Validar geometría con FreeCAD/Blender.
4. Preparar perfil colonial y montaje editable mediante módulos existentes de cubiertas. No asumir que el perfil provisional de `roof_colonial_v0920.py` es el del fabricante. Fotos y mediciones necesarias.
5. Reconstruir superficies y materiales PBR: madera con veta alineada por elemento, piso rojo con patrón a escala, ladrillo con juntas, cubierta con color y relieve, vidrio, iluminación natural. Usar cada foto/video con vista y zona registradas. Comparar referencias con capturas equivalentes: cuatro fachadas, vistas de cubierta (con y sin tejas), interiores y detalles.
6. Comparar tiempos, RAM, geometría, tamaños GLB y render entre motores sobre la misma revisión; QA independiente e inspección visual. Los previews no equivalen a hiperrealismo.
7. Exportar FCStd/STEP cuando corresponda, BLEND editable y GLB para visor/RA. Verificar en Windows y Linux de forma separada, cámaras y materiales, escala móvil, Oculus cuando disponible. Mantener originales y reportes independientes.
8. Aprobación de usuario de cada etapa antes de mobiliario y publicación.

## Pilot ligero
`light_engine_lab.py` requiere un manifiesto local de la finca con plano y especificación revisada. En render exige referencias fotográficas locales, pero todavía NO aplica esas fotos automáticamente: es un piloto de geometría rectangular y visualización. No representa las dos plantas, cubiertas irregulares, maderas orientadas, teja real o toda la finca. Próxima integración: piezas y faldones del modelo DWG/DXF real hacia los adaptadores y materialización PBR. Las pruebas históricas de 48/60 m² anteriores a esta decisión solo son evidencia de viabilidad del motor.
