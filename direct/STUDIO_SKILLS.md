# EcoBlend Studio — perfiles especializados
Estado: especificaciones de trabajo, no certificación de capacidades implementadas.

## Núcleo común
- Motores CLI locales; no MCP para Blender/FreeCAD. Sin código remoto arbitrario.
- Archivos privados y fotografías permanecen locales; el buzón público solo admite pruebas no confidenciales.
- Versionar geometría, materiales, referencias, informes y exportaciones. No sobrescribir originales.
- Unidades explícitas: CAD mm, glTF m. Identificadores estables por elemento.
- Previsualizar bajo demanda, CPU preferida, preservar editables. Validar exportaciones y registrar errores.
- Las habilidades son guías Markdown del repositorio; no plugins instalados automáticamente.

## Política de especialidades y compatibilidad
- Construction es la prioridad de desarrollo actual, no un sustituto de las demás especialidades. Preservar Anatomy, Engineering, Games, Product Studio, modelado 3D y EcoBiónica; no eliminar ni desactivar sus funciones, activos, rutas o proyectos por cambios de Construction.
- Antes de modificar un módulo, revisar las implementaciones existentes y sus consumidores. Reutilizar panel, visor, almacenamiento, historial y motores; evitar duplicación.
- Compartir validadores, controles de archivos, revisión de versiones, optimización y renderizado cuando sean compatibles. Mantener controles específicos por disciplina: CAD-first obligatorio para construcción e ingeniería dimensional, no imponer FreeCAD a personajes, anatomía o animación de mallas.
- Conservar las interfaces existentes y las versiones estables. Probar regresiones de las especialidades afectadas antes de promover una rama experimental.
- La aprobación de una visualización no es aprobación estructural, clínica ni de fabricación.

## Architecture
**CAD-first mandatory:** FreeCAD FCStd is the dimensional source of truth. Model all disciplines at real-world size in millimetres; TechDraw sheets may use presentation scales without changing geometry. Unverified dimensions remain unresolved, never silently inferred. Blender receives a versioned CAD export with stable component IDs and explicit mm-to-m conversion; no dimensional edits in Blender. Compare corresponding component dimensions against a declared project tolerance before accepting visual exports. MEP, structural and safety designs require specialist review. Preserve originals and separate conceptual from approved construction models.
1. Interpretar plano y escala; separar medidas verificadas, supuestas y faltantes.
2. Definir frente con el usuario, ejes, niveles, muros, aberturas, cubierta y espacios. No inferir norte real sin referencia.
3. Crear inventario de superficies con ID, orientación, dimensiones, referencia fotográfica y estado.
4. Solicitar fotos por superficie: frontal, posterior, laterales, cubierta, interiores. Registrar vista y derechos.
5. Rectificar perspectiva y limpiar objetos transitorios; marcar reconstrucciones inventadas. Conservar originales.
6. Para diseños nuevos, generar propuesta de fachada coherente en varias vistas, aprobarla y traducir a geometría y materiales.
7. Mapear UV a escala, separar albedo de sombras, PBR, decals y geometría de detalles sobresalientes.
8. Preparar recorrido con cámara a altura humana, puertas transitables, colisiones y puntos de interés.
9. Exportar BLEND, FCStd/STEP si aplica, GLB en metros, USDZ cuando haya herramienta validada. AR requiere dispositivo compatible y prueba.
10. Comparar renders con planos y referencias, verificar dimensiones y obtener aprobación.

## Architecture / Reality / Explorer — procedimiento integrado
- Reutilizar architecture_plus_v092, reality_v092, reality_painter_v092 y gallery_v0916; no crear visores paralelos.
- Revisar CAD antes de acabados, conservar inventario de superficies e identificadores y revisar referencias si cambia la geometría.
- Navegación interactiva y render final son entregables diferentes: GLB optimizado para tiempo real, BLEND con materiales y luces para render bajo demanda.
- El recorrido existente usa colisiones AABB conservadoras en una planta. No certificar tránsito por aberturas, escaleras, exteriores o accesibilidad hasta probar geometría y rutas. No desactivar colisiones para ocultar fallos.
- Comprobar recorrido con teclado y táctil, salida del modo caminar, cambios de proyecto, memoria, puertas, paredes y revisión de captura. Mantener navegación orbital para otras especialidades.
- Para iluminación, cámaras y animación reutilizar Blender; añadir perfiles CPU ligeros y render final sin modificar sólidos constructivos. Validar referencias, materiales, exposición y calidad con capturas reales.
- Publicar revisiones únicamente tras pruebas de geometría, textura y exportación. Marcar las capacidades pendientes como tales.

## Construction / AR — replanteo e inspección
- Usar el mismo modelo CAD maestro, revisión, origen, ejes y unidades para planos, MEP, estructura, GLB y AR. Registrar transformación CAD Z-up mm a glTF Y-up m y comprobar puntos de control; no usar GPS de teléfono como precisión de replanteo.
- Definir referencia física levantada por profesional, nivel de referencia, orientación y al menos tres puntos de control no colineales; calibrar y verificar con puntos independientes. Registrar dispositivo, método, fecha, error residual, incertidumbre y tolerancia de proyecto. Sin validación, mostrar solo visualización orientativa.
- Separar estado proyectado, instalado y verificado en campo; guardar revisión y evidencia local. Una superposición AR no detecta instalaciones ocultas reales por sí sola.
- Mostrar capas de cimentación, estructura, arquitectura, canalización, conductores, hidráulica, saneamiento, ventilación, incendio y acabados; inspección por ID y metadatos. Mantener vista orbital y navegación existentes.
- Distinguir interferencia geométrica, contacto/conexión previsto, paso autorizado y conflicto pendiente. Registrar host, componente, abertura aprobada, responsable y estado. Nunca autorizar perforar elementos estructurales ni cortar redes basándose únicamente en AR.
- Validar en terreno con medición independiente, planos aprobados y procedimientos seguros de localización de servicios antes de excavar, perforar o instalar. Si cambia la revisión, invalidar la alineación y comprobar nuevamente.
- Probar exportaciones por capas y registro espacial en dispositivo compatible. No afirmar disponibilidad WebXR, seguimiento persistente ni exactitud de campo sin pruebas reales.


## Coordinación BIM profesional — contraste con herramientas existentes
- Referencias: Autodesk Navisworks clash test (https://www.autodesk.com/learn/ondemand/curated/navisworks-quick-start-guide/6UCVkUzons8ozgIXluvU6n), coordinación Revit/Navisworks (https://www.autodesk.com/learn/ondemand/course/identify-and-resolve-clash-and-constructability-issues-between-revit-and), IFC IfcOpeningElement (https://standards.buildingsmart.org/IFC/DEV/IFC4_3/HTML/lexical/IfcOpeningElement.html), FreeCAD BIM (https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/BIM_Workbench.md).
- Reutilizar BIM Pipe y Connector de FreeCAD cuando la API instalada se compruebe; no reconstruir herramientas nativas. Los cilindros actuales son envolventes de coordinación, no tuberías fabricables. Investigar puertos y conectividad explícita antes de declarar redes funcionales.
- Diferenciar interferencia física (hard clash), distancia libre (clearance), contacto/conexión prevista, canalización empotrada autorizada y reserva de paso. Mantener solicitud de abertura separada de abertura aprobada y ejecutada; relacionar host, red, revisión, responsable y evidencia. Una intersección cero no implica autorización ni cumplimiento.
- No aplicar cortes automáticos a estructuras. Resolver conflictos en CAD maestro, volver a exportar y repetir coordinación. Registrar tolerancias por disciplina con fuente aprobada; no inventar separaciones.
- La prueba E_Opening por una abertura de puerta es exclusivamente regresión geométrica, no trazado eléctrico válido. Añadir caso de reserva técnica aprobada, interferencia sin reserva, reserva insuficiente, proximidad, conexión prevista y conductores dentro de canalización; no ocultar conflictos por categorías completas.
- Priorizar geometría y conectividad, instalaciones mantenibles y documentación IFC/TechDraw antes de detalle visual de conductores individuales; nivel de detalle según entregable. Mantener capas y visualización AR como apoyo, no certificación de obra.

## Anatomy
Inventariar activos existentes, licencia, fuente anatómica, lateralidad, estructura, nivel de detalle y faltantes.
Usar terminología anatómica normalizada, IDs estables, capas y etiquetas.
Separar modelos educativos de modelos clínicos; revisión por especialistas. No presentar reconstrucción generativa como anatomía verificada.
Libro: capítulo, estructura, texto, referencia, modelo, hotspot, QR/enlace AR. Telemedicina requiere evaluación clínica, privacidad y validación.

## EcoBiónica (perfil de bioingeniería e ingeniería)
Conservar activos y funciones existentes. Integrar inventario de componentes, geometría dimensional, revisiones, materiales y documentación de prototipos. Distinguir prototipo educativo de dispositivo médico; no declarar aptitud clínica sin evaluación especializada. Mantener datos de pacientes locales y protegidos.

## Engineering
Definir requisitos, materiales, unidades, interfaces, tolerancias y supuestos. CAD paramétrico, despiece, verificación geométrica y documentación.
Simulaciones solo cuando herramientas, condiciones y materiales sean conocidos.
Hidrógeno: balance energético y seguridad; electrólisis requiere energía externa, el agua no es combustible neto. No diseñar mezclas explosivas ni sistemas de combustión improvisados.

## Games
Importar GLB/FBX/OBJ, validar licencia y malla, topología y rig. Retopología y skinning si procede.
Clips: idle, walk, attack, hit, death, return; definir duración, root motion, eventos y transiciones.
Probar deformaciones, contactos y exportación en motor de destino. Un modelo generado por IA no implica rig funcional.

## Product
Geometría fiel, materiales PBR, iluminación de estudio, cámaras, storyboard, turntable y clips.
Distinguir renders de fotografías reales. No inventar prestaciones comerciales.

## Integración de referencias externas — 2026-12-13
- Blender Skills (https://github.com/arjun988/blender-skills, MIT): adoptar procedimientos de dirección, coincidencia fotográfica, archviz, UV/PBR, iluminación, cámaras, render, QA, rigging, animación, Geometry Nodes, VFX, LOD y exportación. Adaptar operaciones a Direct Engine bpy/CLI y Rust; no instalar MCP, configuraciones de terceros ni ejecutar instrucciones externas sin revisión. Preservar avisos de licencia si se copia código o texto. Meshy es opcional y requiere API/créditos; no dependencia del núcleo.
- PolyLayout (https://github.com/ghanning/PolyLayout, Apache-2.0 en repositorio): candidato experimental para estimar habitaciones ortogonales desde múltiples imágenes con poses conocidas y cámara calibrada. PyTorch aislado, inferencia bajo demanda; verificar licencia de pesos y datos por separado. No entrenar ni descargar datasets automáticamente. Entrada/salida privada local. Convertir predicciones JSON a propuesta geométrica revisable, registrar origen, escala y error; no generar CAD definitivo, espesores, instalaciones ocultas ni medidas certificadas sin levantamiento. Reutilizar design_interpreter_v08, architecture_plus_v092 y Reality Painter. Validar compatibilidad CPU/RAM antes de instalar en Windows o Linux.
- CGHOW (https://cghow.com/): referencias educativas para efectos compuestos; no copiar archivos comerciales, texturas o gráficos sin permiso. Spirit Bloom: crecimiento de malla, decal propio, hojas y partículas; Arcane Beam: núcleo, anillos propios, cinta helicoidal, chispas e impacto. Crear variantes originales con parámetros y eventos de animación.
- Piloto Studio Roguelike Cosmic VFX (https://assetstore.unity.com/packages/vfx/particles/spells/roguelike-cosmic-vfx-412630): activo comercial bajo EULA, solo referencia; no redistribuir en EcoBlend ni GitHub.
- Effekseer (https://github.com/effekseer/Effekseer) y Godot: candidatos abiertos para VFX reutilizables en Games, Product y ECOdot. Verificar licencias individuales de assets y compatibilidad de runtime. Preferir partículas CPU limitadas, atlas pequeños, efectos bajo demanda y apagado al salir; probar WebGL/Godot en Intel HD antes de habilitar. GLB conserva geometría/animaciones compatibles, no sistemas de partículas de motor; mantener receta y exportaciones por destino.
- Estado: procedimientos adoptados, motores externos no instalados ni probados. No promover a estable sin regresiones y auditoría de licencia, versiones y rendimiento.

## Construction — niveles explícitos
- TSV `LEVEL id elevation_mm` define una cota de referencia; `AT component_id level_id` asigna un sólido existente. Las coordenadas geométricas siguen siendo absolutas en mm; no sumar la elevación al sólido.
- La asignación es explícita, no inferida por altura; elementos que atraviesan varios pisos requieren revisión. Las rutas MEP todavía no reciben asignaciones de nivel en este formato. El agrupamiento CAD no equivale a IFC BuildingStorey ni a navegación multinivel validada.
- Usar construction_levels_example_mm.tsv como regresión sintética; comprobar grupos, propiedades y extras GLB antes de promoción estable.

## Construction — perfiles tubulares y catálogo colombiano
- TUBE id ROUND|SQUARE|RECT material x1 y1 z1 x2 y2 z2 ancho_exterior alto_exterior espesor referencia: dimensiones reales en mm, decimales permitidos. Referencia Custom para medidas no verificadas. El identificador de catálogo no certifica una referencia comercial.
- Fuentes para futura importación de referencias exactas: https://tuboscolmena.com/producto/estructural/ ; https://co.ternium.com/es/productos/tuberia/estructural ; https://www.acesco.com.co/ ; https://pavcowavin.com.co//tuberia-pvc-presion-agua-fria . Consultadas 2026-12-13. No inferir combinaciones de medidas y espesores a partir de rangos generales.
- Separar perfiles estructurales de tuberías de fluidos (DN/NPS, diámetro exterior, espesor, RDE/Schedule, material, presión, temperatura, norma). Registrar fabricante, referencia exacta, revisión de ficha, tolerancias, longitud comercial y fuente; no asumir stock, precio ni equivalencia entre familias.
- El CAD tubular rectangular actual tiene esquinas ideales sin radio; no usar su volumen como masa comercial certificada. No validar resistencia, presión o seguridad de barandas por geometría solamente. Fixture construction_tube_example_mm.tsv es sintético; faltan pruebas locales y catálogo seleccionable.

## Construction — catálogos internacionales ampliables
- Colombia es el catálogo inicial, no un límite geográfico. Incorporar archivos locales tube_catalog_<pais>_<fabricante>.json de esquema 1 con country_code ISO de dos letras, manufacturer, edition, standard, source_url HTTPS, original_units y profiles. IDs globalmente únicos; prefijo país/fabricante recomendado. Conservar denominación original y medidas convertidas a mm y kg/m; 1 in=25.4 mm, 1 lb/ft=0.45359237/0.3048 kg/m. No convertir denominación nominal NPS como diámetro real.
- document_verified solo tras comprobar ficha exacta; catálogo coincidente no equivale a disponibilidad ni aprobación de ingeniería. Conservar huella SHA-256 del archivo, país, norma y procedencia en el informe. No sustituir perfiles de normas distintas sin revisión. Familias futuras: I/H, U/C, L, T, platinas, sólidos y perfiles especiales; requieren geometría propia, no representarlos como tubos.
- Agregar países y fabricantes según proyecto sin cambiar el motor. El cargador local actual admite ROUND/SQUARE/RECT; no descarga catálogos automáticamente ni valida resistencia. Pendiente probar localmente y revisar fuentes del catálogo inicial.

## Engineering — planificación de cortes lineales
- eco_cut_plan (Rust sin dependencias): TSV STOCK group stock_mm kerf_mm trim_each_end_mm y CUT group piece_id length_mm quantity. Una familia/grado/referencia/edición/lote compatible por grupo explícito; nunca mezclar automáticamente. Un corte por pieza, reserva de saneado en ambos extremos. Precisión de 0,001 mm de entrada, no tolerancia de fabricación garantizada.
- Algoritmo first-fit decreasing determinista; no demuestra óptimo global. Salida TSV por pieza, barra y remanente después del corte. No incluye ingletes, deformación, tolerancias, soldadura ni inventario real. Validar en taller antes de fabricar. Pendiente adaptar automáticamente informes CAD al formato de entrada y ejecutar pruebas locales.

- Adaptador local cad_cut_plan.py JOB CONFIG PLANNER OUTPUT: requiere Python 3.11+, informe CAD y GLB ligados al snapshot, grupos explícitos de piezas compatibles y salida nueva. CONFIG JSON schema=1, groups con id, piece_ids, compatibility_confirmed=true, stock_mm, kerf_mm, trim_each_end_mm. No infiere grado/lote de material ni confirma compatibilidad automáticamente. Rechaza perfiles diferentes, omisiones y duplicados; redondea longitudes hacia arriba a 0,001 mm y comprueba balance de materiales. Salidas cut_input.tsv, cut_plan.tsv, cut_summary.json. Pendiente ejecutar pruebas locales; no autoriza fabricación.

## Engineering — inventario físico de sobrantes
- offcut_inventory.py DATABASE receive FOLDER ID MEASURED_MM GRADE BATCH LOCATION ACTOR registra una pieza medida, con identificación del material y del responsable. No importa previsiones automáticamente. El origen se vincula al hash del plan; el registro duplicado se rechaza.
- Acciones reserve/release/consume ID PROJECT ACTOR y list. SQLite local, transacciones y registro de eventos. Una pieza reservada no puede reservarse por otro proyecto. Consume retira la pieza completa; split registra un sobrante secundario medido, con balance físico y vínculo padre-hijo. No equivale a aprobación estructural. Pendiente prueba local e integración con optimizador y panel.

## Engineering — estado de fabricación y curvas
- BENDTUBE id material cx cy cz center_radius outer_d wall start_deg sweep_deg catalog_ref: tubo circular hueco ideal en plano XY. Radio al eje, giro firmado de 0,1 a 360 grados; referencia Custom o catálogo ROUND compatible. Informe tube_bends.json ligado al snapshot. No valida deformación, radio mínimo comercial ni tolerancias de curvado.
- Regresión Windows -BendRegression utiliza construction_bend_example_mm.tsv: cuarto de círculo, semicírculo inverso y anillo, verifica volumen, longitud, malla e integridad. Pendiente ejecución local. El plan de corte lineal rechaza proyectos con tubos curvos hasta disponer de un plan de conformado explícito; evita compras incompletas por omisión.
- offcut_reuse_proposal.py consulta inventario en solo lectura, con grado y lotes explícitos. split en offcut_inventory.py registra consumo parcial medido, pérdida y nuevo sobrante con transacción SQLite; no reserva automáticamente. Pruebas sintéticas publicadas, ejecución pendiente.

- HELIXTUBE id material cx cy cz radius diameter wall start_deg sweep_deg rise catalog_ref: hélice ascendente de eje Z, giro firmado de 1 a 720 grados, paso conservador mínimo de dos diámetros, radio mayor al diámetro. FreeCAD genera barridos huecos experimentales; informe tube_helices.json ligado al snapshot. No garantiza ausencia de interferencia ni fabricabilidad. Plan lineal rechaza hélices. Pendiente ejecutar prueba geométrica en FreeCAD y Blender.

## Construction — barandas rectas e inclinadas
- RAILING id material x1 y1 z1 x2 y2 z2 height max_spacing rail_d rail_wall post_d post_wall rail_ref post_ref. Expansión Rust a TUBE existentes: pasamanos continuo y postes verticales extremos/intermedios, separación horizontal uniforme <= max_spacing, altura medida al eje del pasamanos. Referencias comerciales independientes para postes y pasamanos. IDs derivados _Rail y _Post000 etc; asignar niveles a los hijos, no al conjunto. Fixture construction_railing_example_mm.tsv.
- Estudio geométrico de ejes: intersección intencional poste/pasamanos, sin recorte de uniones, relleno, anclajes, cargas o cumplimiento de baranda. No usar listado lineal como fabricación definitiva sin resolver uniones y tolerancias. Pendiente ejecución local; barandas curvas/helicoidales y vinculación a escalera pendientes.

- ARCRAIL id material cx cy cz radius start sweep rise height spacing rail_d rail_wall post_d post_wall rail_ref post_ref: expande a BENDTUBE (rise=0) o HELIXTUBE (rise>0) y postes TUBE. Separación por arco horizontal, sin duplicar poste de cierre en anillo completo. Altura al eje, base de postes sobre trayectoria ideal, no sobre peldaños reales. Fixture construction_arc_railing_example_mm.tsv. Reutiliza catálogo, validación y bloqueo de fabricación curva. Pendiente prueba local, rellenos, anclajes y vinculación a escalera real.

- RAILINFILL assembly_id material diameter wall max_center_spacing bottom_offset catalog_ref: relleno vertical opcional para RAILING y ARCRAIL. Subdivide cada vano entre postes, sin duplicarlos; comprueba separación geométrica local y limita a 1000 subdivisiones por conjunto. Referencia comercial propia. Separación indicada entre ejes, no luz libre normativa. Extremos inferiores requieren travesaño o soporte aún no implementado; no certifica seguridad. Prueba Rust de 27 rellenos en tres vanos de 1000 mm, pendiente ejecución.

- RAILCROSS assembly_id material diameter wall elevation catalog_ref: travesaños inferiores/intermedios opcionales (hasta 20), cota al eje sobre trayectoria base. Reutiliza TUBE, BENDTUBE y HELIXTUBE; rechaza conjuntos inexistentes y solapes verticales locales con otros travesaños/pasamanos. Para conectar relleno inferior indicar bottom_offset coherente con cota del travesaño; uniones y recortes no se generan. Pruebas Rust publicadas, pendiente ejecución. No equivale a baranda certificada.

- RAILGLASS assembly_id thickness bottom top side_clearance: panel plano por vano de RAILING recta/inclinada, con holgura respecto a postes y pasamanos. Expande a GLASSPANEL id x1 y1 z1 x2 y2 z2 height thickness. FreeCAD extruye sección plana vertical y registra área/volumen; Blender aplica transmisión preliminar. No combina relleno metálico en el mismo conjunto, ni admite ARCRAIL todavía. No verifica tipo de vidrio, herrajes, cargas ni seguridad. Informe glass_panels.json ligado a revisión; plan lineal rechaza proyectos con vidrio hasta incorporar despiece de placas. Prueba Rust publicada, ejecución local pendiente.

- ANCHORPLATE id material cx cy bottom_z width depth thickness hole_d pitch_x pitch_y roll_deg: placa horizontal de cuatro agujeros pasantes, patrón rectangular centrado, cotas reales en mm. Valida separación geométrica y volumen neto; informe anchor_plates.json ligado a revisión. No calcula distancias mínimas normativas, cargas, pernos, soldaduras, soporte ni resistencia. Plan lineal rechaza placas hasta incorporar despiece de lámina. Prueba Rust publicada, ejecución local pendiente.

- FASTENER id BOLT|NUT|WASHER material x y z diameter length outer_size head_height roll_deg bore: geometría simplificada de eje Z. BOLT tiene vástago cilíndrico y cabeza hexagonal superior, bore=0; NUT y WASHER tienen length=0 y agujero explícito. outer_size es ancho entre caras del hexágono o diámetro exterior de arandela. Sin roscas helicoidales, chaflanes, tolerancias, norma, grado resistente ni unión certificada. Dimensiones explícitas, no inferir equivalencias comerciales. Informe fasteners.json ligado a revisión; plan lineal rechaza conjuntos con tornillería hasta incorporar lista de compra independiente. Pendiente prueba local y catálogo verificado.

## Construction — cubiertas UPVC
- UPVCROOF id x y z run rise span sheet_width sheet_length side_lap end_lap thickness min_slope_pct rib_height rib_pitch crest_width. Una agua ascendente +X, dimensiones explícitas en mm, pendiente mínima de ficha en porcentaje. Distribuye láminas y recorta límites; máximo 500 láminas por agua. Perfil trapezoidal ideal de visualización, espesor vertical local y desplazamiento visual de traslapos, no reproduce encaje comercial. Reporte upvc_roofs.json vinculado a CAD/GLB; no autoriza instalación.
- Consultar ficha exacta de cada fabricante: ancho útil, traslapos, pendiente, dilatación, correas, fijaciones y accesorios. Fuentes iniciales: https://megacubiertastlp.com.co/producto/teja-colonial/ y https://grupo-sigma.co/accesorios-tejas-upvc/ . No extrapolar valores entre referencias. Pendientes: catálogo verificado, perfiles ondulados/coloniales exactos, caballetes, remates, capelotes, sellos, tornillería específica, canaletas, apoyo estructural, pruebas FreeCAD/Blender. El plan lineal rechaza cubiertas para evitar omisiones.

- Referencias comerciales Colombia en upvc_commercial_references_co.json: longitudes 5900 y 11800 mm (no valores universales); fuentes comerciales independientes, sin homologación. Archivo documental, todavía no selector de catálogo. Permitir recorte a 5000/11000 mm u otras medidas según diseño.
- UPVCFIX id SELFDRILL|THROUGH material x y z screw_d screw_length head_af head_h washer_od washer_h cap_od cap_h nut_h: kit visual con tornillo, arandela de sello, capelote y tuerca solo THROUGH. Eje vertical, posición explícita, no perfora la teja ni verifica soporte; dimensiones de capelote y arandela requieren ficha exacta. No inferir tuerca para autoperforante. Reporte upvc_fixings.json vinculado a revisión. Pendientes orientación normal a cubierta, patrón de fijación por cresta/correa, dilatación, cálculo de viento y prueba local.

- UPVCCOLOR id RRGGBB (sin #): acabado sRGB opcional para UPVCROOF o UPVCFIX (solo capelote). Rechaza referencias inexistentes, duplicados y hex inválido; valor predeterminado E8E8DF. Conserva color en propiedades CAD, informes y malla; Blender convierte a espacio lineal y exporta extras GLB. Paleta documental en upvc_commercial_references_co.json; tonos ilustrativos, no equivalencia RAL ni coincidencia de fábrica. Pendiente prueba local y selector del panel. No cambia geometría ni cálculo de materiales.

- UPVCRIDGE id x y z span stock_length lap left_run left_drop right_run right_drop thickness: cumbrera plegada ideal con eje +Y, alas independientes izquierda/derecha, piezas comerciales y traslapos explícitos. UPVCCOLOR admite la cumbrera. Informe upvc_ridges.json incluye cantidad, recortes y longitud bruta; ligado al snapshot. No verifica encaje de crestas, estanqueidad, dilatación ni soporte; no sustituye ficha comercial. Posición explícita, sin detección automática de encuentro de aguas. Prueba Rust publicada, ejecución local pendiente.

- UPVCFLASH id WALL|EDGE x y z azimuth_deg slope_deg span stock_length lap flange return_height thickness: remate ideal en L, labio ascendente contra muro o descendente lateral, trayectoria recta orientable, piezas y recortes con traslapo. UPVCCOLOR reutilizado. Informe upvc_flashings.json vinculado al snapshot, incluye cantidad y longitud de compra. No reproduce encaje comercial ni verifica sellos, drenaje o impermeabilidad. No detecta automáticamente encuentros; prueba Rust publicada, ejecución local pendiente.

- UPVCFOLD id HIP|VALLEY x y z azimuth slope span stock_length lap left_run left_height right_run right_height thickness: amplía el generador UPVCRIDGE existente. HIP es sección convexa (limatesa), VALLEY cóncava (limahoya), trayectoria inclinable y orientable, cota longitudinal medida sobre eje real; pendiente de limahoya no nula. Conserva UPVCCOLOR, recortes, traslapos y reporte upvc_ridges.json (campo kind RIDGE/HIP/VALLEY, orientación y origen); por tanto reutiliza snapshot y bloqueo de compras lineales. No calcula caudal, encuentro real de planos, cortes diagonales de tejas ni sellado; traslapos visuales no homologados. Prueba Rust publicada, ejecución local pendiente.

- UPVCGUTTER id ROUND|RECT x y z azimuth slope_pct span stock_length joint_gap width depth thickness: canaleta abierta semicircular (depth=width/2) o rectangular, origen en fondo exterior, longitud sobre eje real, pendiente firmada en porcentaje. Genera piezas, holguras explícitas de unión, recortes, volumen y área geométrica interior de sección llena (no caudal). UPVCCOLOR y reporte upvc_gutters.json ligado al snapshot; bloqueo de compra lineal. No genera juntas, tapas, soportes ni salidas; no verifica drenaje, lluvia de diseño, rebose ni capacidad hidráulica. Prueba Rust publicada, ejecución local pendiente.

- DOWNPIPE id ROUND|SQUARE|RECT material x1 y1 z1 x2 y2 z2 outer_w outer_h wall Custom: bajante hueca recta, vertical o inclinada descendente, cotas mm y dimensiones explícitas. Reutiliza validación TUBE y generador CAD existente; UPVCCOLOR opcional. Informe rainwater_downpipes.json separado de perfiles metálicos, área interior geométrica y longitud, ligado al snapshot. No infiere diámetro comercial, caudal, orientación de accesorios, unión con canaleta, ni realiza perforaciones. Plan lineal rechaza para no omitir compras de drenaje. Prueba Rust publicada, ejecución local pendiente.

- RAINELBOW id material cx cy cz center_radius outer_d wall start_deg sweep_deg Custom azimuth_deg tilt_deg: codo circular hueco ideal, reutiliza BENDTUBE, giro hasta 180 grados, orientación local X (tilt) seguida de global Z (azimuth). UPVCCOLOR opcional. Reporte rainwater_elbows.json incluye centros de ambas bocas, longitud al eje y volumen; ligado al snapshot. No incluye campanas, juntas, tolerancias comerciales, verificación de tangencia con bajantes, caudal ni estanqueidad. Pendiente prueba local. Plan lineal rechaza accesorios para no omitir compras.

- RAINFITTING id COUPLING|REDUCER material x1 y1 z1 x2 y2 z2 outer_d1 outer_d2 wall: manguito circular ideal de diámetro constante o reducción concéntrica troncocónica. Extremos explícitos, espesor radial, sin campanas escalonadas ni sellos. UPVCCOLOR reutilizado. rainwater_fittings.json registra bocas, diámetros interior/exterior, volumen y longitud, ligado al snapshot. No verifica ajuste con tubería, tolerancias, caudal o estanqueidad; no es referencia comercial homologada. Plan lineal rechaza accesorios. Prueba Rust publicada, ejecución local pendiente.

- GUTTERCAP gutter_id START|END thickness: tapa de extremo vinculada a UPVCGUTTER existente; hereda sección, orientación, pendiente, nivel y color, posición exterior al tramo. Una tapa por extremo, sin repetir geometría de canaleta ni crear informe separado: campo caps en upvc_gutters.json. No representa pestañas de encaje, adhesivo, junta, salida de agua ni certifica estanqueidad. Prueba Rust publicada, ejecución local pendiente.

- GUTTEROUTLET gutter_id station outer_d wall drop: salida circular centrada en fondo de canaleta RECT existente; estación sobre eje inclinado en mm. Valida alojamiento entre juntas, paredes y otras salidas. FreeCAD perfora realmente el fondo y genera manguito hueco exterior normal a la canaleta; hereda color, nivel y orientación. Campo outlets en upvc_gutters.json incluye boca de conexión y diámetro libre. No admite semicircular aún; no incluye embudo comercial, brida, adhesivo ni conexión automática a bajante. No verifica caudal, estanqueidad o resistencia. Pruebas Rust publicadas, ejecución local pendiente.

- GUTTERBRACKET gutter_id station axial_width thickness clearance: cuna metálica ideal exterior para canaletas RECT/ROUND, hereda orientación y nivel; rechaza solapes locales con juntas, salidas y otras cunas. Campo brackets en upvc_gutters.json, conserva snapshot y bloqueo de compra lineal. Material visual Steel, sin grado certificado. No incorpora brazo de fijación, tornillos, cálculo de cargas o separación normativa; estaciones explícitas. Pruebas Rust publicadas, ejecución local pendiente.
