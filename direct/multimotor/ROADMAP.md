# EcoBlend — arquitectura multimotor, plan de ejecución
Estado: experimental; no integrado en main. Trabajar con datos sintéticos online.
El expediente de cualquier propiedad real, planos, imágenes, resultados, cotas y
logs sensibles se conserva exclusivamente en el espacio privado autorizado.

## Principio rector
Un modelo de ingeniería no es una malla visual. FreeCAD/OCCT y las selecciones
revisadas son autoridad dimensional (FCStd/STEP); Blender/Baku son la rama visual
(BLEND); Pascal es editor arquitectónico opcional con cambios propuestos; el GLB
es derivado y no reemplaza el CAD. Conservar DWG, DXF revisado, SHA-256, unidades,
origen local reversible, ID del componente y revisión. No fusionar por proximidad
ni inventar tamaños, niveles, huecos o materiales.

| Motor | Rol único | Modo |
| --- | --- | --- |
| LibreDWG | DWG a DXF revisable | proceso local explícito |
| FreeCAD/OCCT | perfiles, sólidos, precisión, parámetros | adaptador nativo por SO |
| Python | lógica de dominio y automatización existente | conservar los módulos verificados |
| Rust | planificador/contrato, presupuestos, caché y coordinación | biblioteca común opcional |
| Baku | sesión Blender persistente, edición tipada autorizada, restauración | opt-in, adaptador separado con prueba de sesión |
| Blender nativo | malla, PBR, exportación, render; fallback explícito | proceso por trabajo, sin escena del usuario |
| Pascal | revisión y edición arquitectónica opcional | continuar el PR #21 |
| Three.js | visualizador web, navegación y edición ligera | carga progresiva, sin motor CAD obligatorio |
| BOB/Sculta | candidatos a motores ligeros | evaluar PR #17/#18 y medir utilidad |
| ROS 2 | simuladores de robots/drones/sensores, no CAD principal | plugin posterior, no dependencia |
| Rattle / otros | investigar identidad, licencia y ganancia real | no integrar por nombre solamente |

Referencia Baku: https://github.com/anomalyco/baku. Confirmar licencia de la
versión elegida y compatibilidad CLI/MCP/Blender antes de distribuir. No ejecutar
instaladores obtenidos de Internet de forma automática en el PC. El planificador
no ejecuta scripts arbitrarios ni reemplaza los permisos temporales de EcoBlend.

## Flujo de datos propuesto
DWG original (solo lectura) → DXF revisado → plan dimensional por módulo →
FreeCAD/STEP → representación visual BLEND (Baku o Blender) → validación →
GLB por módulo + catálogo → visor web/móvil/RA. Cada modificación invalida solo
ese módulo y dependencias demostradas. Nunca sustituir el original ni el
último resultado aprobado hasta comprobar entradas, identidad, cotas, malla y
resultado reabierto. Mantener una transacción por trabajo, bloqueo del proyecto,
staging, manifest y commit de artefactos; no confundir snapshot de Baku con una
revisión durable del proyecto.

## Windows y Linux — separación obligatoria
- Este núcleo comparte solo fuente y contratos; no comparte binarios, procesos,
  rutas de instalación, dependencias, preferencias, entornos Python ni logs.
- Windows: adaptador .exe y PowerShell, detección de FreeCADCmd, Blender y
  LibreDWG nativos, rutas largas y con espacios. Datos por proyecto en carpeta
  independiente. Continuidad del PR #20 sobre feature/windows-light-engines-finca.
- Linux: adaptador ELF/CLI y shell cuando corresponda; detección de CLI nativa o
  Flatpak autorizada; permisos de archivos y rutas Linux. Continuidad PR #19.
- No modificar instaladores, servicios, puertos (incluido visor) ni equipos del
  usuario hasta nueva autorización. Baku debe tener perfil, runtime, sesiones
  y configuración por host; separación del proceso y del directorio por proyecto.
- No hacer merge cruzado de las ramas de lanzamiento. Tras CI verde, portar los
  cambios comunes por PR separados, ejecutar regresiones de cada plataforma y
  documentar qué versiones pasaron. PR #21 sigue siendo el piloto Pascal, no
  duplicarlo. Main permanece intacto hasta decisión y revisión.

## Trabajo por fases y puertas de aceptación

### P0 – Primer corte experimental (este PR)
- Contrato puro Rust de selección de motor según host, disponibilidad comprobada,
  revisión de ensamblaje, memoria y política de un motor pesado simultáneo.
  No inicia procesos ni detecta motores todavía.
- Generador de madera: layout en mm de un faldón rectangular revisado, con
  secundarias paralelas a caída, estaciones desde alero y separación máxima,
  secciones y apoyos explícitos. Cada viga, columna, cumbrera, limatesa,
  limahoya, correa o arriostramiento debe tener ID, ejes, sección y posición
  revisados. No deduce resistencia, cargas ni uniones; no certifica estructura.
- Worker Blender genera BLEND y GLB de madera, reabre ambos, comprueba
  inventario, cotas y volumen geométrico de cada prisma al construirlo. Mantiene
  la cubierta/teja en capa y exportación aparte. El resultado es geométrico y
  esquemático, no contiene cortes ni herrajes.
- Pruebas Python 9/9 aprobadas y smoke real sintético Blender 4.3.2 con seis
  miembros, delta de límites 0 m. CI nueva: contratos en Windows y Linux y
  smoke nativo Blender por plataforma. Rust no compilado en la sesión de
  desarrollo (no hay toolchain); verificar CI antes de considerar P0 cerrado.

### P1 – Contrato de proyecto y adaptadores
- Versionar manifest por módulo: source digest, review rev, units, origin,
  transforms, role, dependencies, engine/target, artifact hashes, status.
  Validar esquemas; impedir rutas fuera del proyecto, IDs duplicados, revisiones
  obsoletas, transformaciones no aprobadas y ensamblaje sin autorización de esa
  revisión. No cambiar el contrato de galería existente.
- Escribir puente JSON de Rust y adaptadores nativos con argumentos cerrados
  (no shell), allowlist, timeouts/cancelación, estado, registro de recursos y
  recuperación. Inventario de capacidades por host, no por nombre de archivo.
- Adaptar pipeline DWG/DXF existente en lugar de reescribirlo. Controlar
  concurrencia, locks, memoria antes de ejecutar y publicación atómica.
- Criterios: pruebas sintéticas de equivalencia mm/m, IDs estables, conflicto,
  timeout, fuente intacta y rutas Windows/Linux independientes.

### P2 – Piloto Baku
- Auditar versión, licencia, integridad de binario y API. Verificar Linux x64 y
  Windows x64 por separado; sin red por defecto, sin credenciales en CI ni logs.
- API tipo: abrir copia, inspeccionar, editar operación aprobada, snapshot,
  restaurar, exportar y cerrar. Mínimos permisos, allowlist de rutas,
  estado y control de error; no Python/JS arbitrario entregado por usuarios.
- Pruebas sintéticas: misma malla con Blender nativo y Baku, edición/reversión,
  caída de proceso, timeout, reinicio y proyecto independiente. Si falla Baku
  conservar Blender convencional, sin pérdida silenciosa. Medir frío/caliente
  y no prometer aceleración hasta obtener datos. Implementar adaptador real
  solamente tras descubrir y fijar las operaciones oficiales de CLI/MCP.

### P3 – CAD y arquitectura modular completa
- Separar por predio, edificación, planta, espacio y componente; cada
  elemento con origen local. El registro de plantas, nivel superior, alineación
  y relación de cubiertas se confirma expresamente; no inferir ensamblaje.
- Importación revisada de huecos, curvas, bloques, secciones y geometría
  inclinada. Recuperar y revisar planta, alzados y cotas independientes.
- Madera de cubierta: primero soportes primarios revisados, luego rafter/
  secundarias por faldón (paralelas a caída), correas/arrastramientos revisados,
  encuentros, cumbreras/limatesas/limahoyas, columnas y uniones. Luego teja por
  separado. V1 rectangular no sirve automáticamente para faldones irregulares:
  P3 amplía a polígono/recorte por aristas, preservando IDs, cortes y ejes; no
  crear piezas fuera del faldón. Contrastar secciones/espaciamiento y altura con
  planos y revisión profesional. Comparar malla y objetos editables.
- Piscina, cancha, senderos y terreno por módulos; nunca medir una imagen
  satelital sin calibración conocida. Validar vacíos antes de amoblar. Solo en
  entorno privado, usar proyecto real aprobado como caso de aceptación final.
- Continuar Pascal P1–P5 sobre PR #21. Cambios del editor son propuestas;
  no actualizan CAD sin revisión.

### P4 – Realismo y optimización
- Librería PBR privada o libre con procedencia; instancias para figuras
  repetidas. Separar geometría de ingeniería, LOD visual y colisiones.
- Perfiles Lite, Standard, Pro por presupuesto medido: GLB autocontenido, LOD,
  reutilización de materiales, texturas comprimidas si el visor lo soporta.
  Aceptación: reimportación, cuotas de memoria/polígonos, comparación visual
  contra referencia aprobada. Objetivos no garantizados: Lite <15 MiB, 30 FPS
  en dispositivos compatibles; no sacrificar cotas del modelo maestro.
- Benchmarks repetibles: tiempo frío/caliente, RAM máxima, tamaño, calidad de
  malla, errores, FPS en equipo de prueba; medir por plataforma y perfil.
  No reescribir en Rust una función sin cuello de botella reproducible.

### P5 – Visor, RA y entregas
- Visor 8788, carga progresiva por zonas, navegación, colisiones, táctil,
  RA y RV probados por separado. Nada de rutas/credenciales privadas en web.
- Instalar y actualizar solo al recibir autorización del usuario en PC.
  Verificar por separado cada sistema, rollback de la instalación, límites de
  RAM y ausencia de modificaciones a otros proyectos. Entrega estable solo
  tras CI, pruebas privadas y revisión; publicar release por plataforma.

## Comandos de P0
Ejecutar desde raíz del repo, exclusivamente con fixture sintética de ejemplo.
No requiere FreeCAD, Baku, internet ni procesos activos para las pruebas puras.

    python -m unittest discover -s direct/multimotor -p "test_*.py" -v
    cargo test --manifest-path engine-core/Cargo.toml --locked --offline
    python direct/multimotor/roof_timber.py direct/multimotor/fixtures/timber.synthetic.json timber-plan.json

Con Blender instalado y explícitamente autorizado, use una carpeta nueva:
    
    blender -b --factory-startup -t 2 --python-exit-code 1 --python direct/multimotor/blender_timber_worker.py -- direct/multimotor/fixtures/timber.synthetic.json timber-test

Con Windows usar la ruta absoluta de blender.exe y operador de llamada de
PowerShell. Linux usa ruta de binario Blender confirmada. No ejecutar el worker
en una sesión gráfica ni con un .blend existente. Un audit.json con
status verified_mesh_roundtrip marca éxito técnico; un trabajo sin audit.json
está incompleto, no se publica ni se usa como validación. No contiene pruebas del PC real.

## Continuidad autónoma
Retomar primera puerta no aprobada en STATE.json; leer SHA, PR, CI y logs,
corregir fallos, subir cambios con PRs, registrar prueba real vs sintética,
omisión y versiones. Actualizar plan/estado sin borrar historial ni
duplicar PR. Mantener las instrucciones de privacidad y las dos ramas de
plataforma independientes. No inventar integración funcional de Baku o Rust;
una prueba de contrato no es una prueba de motores, visor o propiedad real.
