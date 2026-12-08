# EcoBlend — análisis de recursos externos y matriz de licencias (2026-12-08)
Estado: candidatos, no activos adquiridos. Verificar licencia primaria por archivo y versión antes de uso.
| Fuente | Licencia orientativa | Académico | Comercial | Redistribución |
|---|---|---|---|---|
| [Poly Haven](https://polyhaven.com/license) | CC0 activos | Sí | Sí | Sí; API tiene términos separados |
| [ambientCG](https://ambientcg.com/) | CC0 activos | Sí | Sí | Sí; verificar ficha |
| [Quaternius](https://quaternius.com/) | CC0 histórico o QAL según paquete | Sí condicionado | Productos finales según licencia | QAL restringe reventa y redistribución de activos |
| [BlenderKit](https://www.blenderkit.com/) | CC0 o licencia propia | Según activo | Según activo | No revender activos bajo licencia restrictiva |
| [Sketchfab](https://sketchfab.com/) | Variable CC / editorial / otras | Según activo | Solo licencia compatible | Verificar atribución, NC, ND, SA y derechos de terceros |
| [Kenney](https://kenney.nl/assets) | CC0 en paquetes identificados | Sí | Sí | Sí, no implica derechos de marca |
| [OpenGameArt](https://opengameart.org/) | Variable | Según activo | Según activo | Según licencia |
| [Mixamo](https://www.mixamo.com/) | Términos Adobe | Condicionado | Productos finales condicionado | No distribuir modelos/animaciones como activos independientes sin permiso |
| NASA 3D / Wikimedia Commons | Variable | Condicionado | Condicionado | Revisar ficha, marcas y derechos de terceros |
## Complementos evaluados
BlenderKit, HardOps/BoxCutter, Quick Fur, DECALmachine, UVPackmaster 3, MESHmachine, Curvy 3D, MACHIN3tools, Node Wrangler, KIT OPS Lite, Lighter, Simply Cloth, Spring Bones, Disarray, Animax. No asumir gratuidad ni licencia de redistribución. HardOps/BoxCutter, DECALmachine, UVPackmaster y MESHmachine tienen ofertas comerciales; verificar versión y licencia de cada complemento. Alternativas nativas: Boolean, UV, Geometry Nodes, curvas, Cloth, Hair Curves, Rigify, Asset Browser, Python y presets PBR. No copiar código comercial sin autorización.
## GeoStudio
BlenderGIS, Blosm, QGIS, OSM, Copernicus/SRTM, CesiumJS, OpenDroneMap: verificar licencia de software y datos por separado; OSM ODbL con atribución y obligaciones aplicables a bases derivadas. Google Maps/teselas 3D: no extraer ni revender geometría sin permiso contractual. Fotogrametría propia con derechos y privacidad.
## Integración propuesta
ChatGPT Web -> Direct Engine autorizado -> catálogo -> validación -> Blender/FreeCAD/Godot -> GLB/AR. Biblioteca bajo demanda, caché local, perfiles 512–1024 px para pruebas, instancias y LOD. Arquitectura: geometría medida, colores, PBR, luces, vegetación, cámara y render; conservar versiones. UI lateral compacta, un lanzador Windows/Linux. Anatomía: consultar registro especializado del repositorio liber-anatomiae-remlo (privado). Ingeniería: recursos visuales no certifican tolerancias. Juegos: validar rig, clips y exportación.
## Auditoría
Registrar por activo ID, URL exacta, autor, versión, fecha, licencia y evidencia, SHA256, permisos académico/comercial/modificación/redistribución/IA, cambios, derivados, revisor y decisión. Bloquear exportación comercial si NC, editorial o licencia desconocida; ND bloquea distribución de adaptaciones; SA exige licencia compatible para derivados distribuidos. CC0 no garantiza derechos de marca, imagen o privacidad. No subir activos restringidos ni datos privados. Licencias de API, software y contenido se revisan por separado.
Fuentes consultadas: https://polyhaven.com/license ; https://teskooano.space/licences (secundaria); https://lucky.graphics/learn/free-3d-models-commercial-use-guide-2026/ (secundaria). Las demás condiciones son orientativas hasta revisión primaria individual.