# EcoBlend Linux · Contrato de continuidad Web
     
ChatGPT Web dirige el diseño y la evaluación; Work apoya código y pruebas. Este documento describe objetivos, no certifica conexiones.
     
## Identificación y evidencia
- Consultar STUDIO_SKILLS.md, OS_PROFILES.md y WORK_WEB_HANDOFF_LINUX.md antes de operar.
- Seleccionar explícitamente instalación Linux, proyecto y revisión; nunca seleccionar el último proyecto por defecto.
- Conservar identificadores de componente, nombre, clase, material, dimensiones, coordenadas y orientación cuando estén disponibles.
- Relacionar cada evidencia visual con proyecto, revisión, cámara y SHA-256. Diferenciar captura WebGL de render Cycles.
- No publicar modelos, fotografías, identificadores privados, rutas personales ni credenciales.
     
## Integraciones pendientes y aceptación
| Capacidad | Estado | Criterio de aceptación |
|---|---|---|
| Catálogo de componentes | ampliar | localizar una pieza por ID, devolver límites mundiales y materiales de la revisión solicitada |
| EcoRender | verificar | inventariar servicio existente antes de crear adaptador; render de una cámara autorizada mediante Direct Engine |
| Fotografía por superficie | pendiente | importar imagen local autorizada, rectificar, asignar UV y exportar copia BLEND/GLB coherente |
| LLM local | pendiente | traducir instrucciones a acciones tipadas del protocolo existente, sin shell arbitrario ni autoaprobación |
| ECOAGENT | bloqueado | recibir una imagen autorizada con identidad y revisión coincidentes; último error remoto observado HTTP 404 en sondeo SSE |
     
## Continuidad
Cada cambio debe registrar commit, prueba, resultado, limitaciones y siguiente paso. Mantener el registro en GitHub y sincronizar Jira únicamente si está autorizado y disponible. No modificar Windows. No confundir prueba de laboratorio con ejecución en el equipo real. No sustituir el buzón histórico compartido.
     
Siguiente acción: verificar actualización local y catálogo; validar identidad y autorización; solicitar evidencia visual de la revisión elegida. Si el transporte falla, conservar resultados y avanzar con pruebas aisladas sin eludir controles.

## Avance del catálogo
- Commit bf4dc1a: nombres privados editables, fecha GLB, formatos detectados, enlace con revisión exacta y selectores con nombre. El API anterior conserva su contrato.
- Se agregó una prueba de regresión para persistencia, escape HTML, revisión obsoleta y conservación de originales. Pendiente ejecutar en ASUS; no se declara validación funcional.
- Pendiente: miniaturas, categorías, inventario de componentes y comprobación de EcoRender. No publicar nombres privados.

## Inspector y galería de renders
- 27e11de: búsqueda de piezas, foco de cámara y ficha de componente ligada a revisión. Descarga local confirmada; inspección visual pendiente.
- 59a1d67 y 6d07fb3: galería local de PNG registrados en manifiesto de revisión y verificación SHA-256. No publica archivos ni concede permiso remoto. Solo revisiones con manifiesto render/integral.
- e01e9bb: prueba de revisión obsoleta, alteración de PNG y enlaces simbólicos. Pendiente ejecución. Las 18 pruebas anteriores pasaron en ASUS; no incluyen esta nueva prueba.
- EcoRender como servicio independiente y devolución remota siguen pendientes de verificar.

## Reality Painter · preparación fotográfica
- Validación local comunicada por el operador: 19 pruebas Integral superadas en ASUS, revisión 2046d92.
- 52a0a72: endurecimiento del rectificador existente (cuadriláteros convexos ordenados y resolución máxima 2048). Reutiliza Reality Painter y no crea otro motor. Nuevos casos en --selftest, pendientes de ejecución en ASUS.
- Pendiente: vincular fotografías autorizadas a revisión y componente del motor Integral, conservar procedencia y sincronizar BLEND/GLB; no confundir este cambio con integración PBR fotográfica completa.

## Control de revisiones fotográficas
- Operador confirmó SELFTEST OK de Reality Painter en f33fb32 (perspectiva, esquinas y resolución).
- 1aec98a y f2e9ede: el panel transmite la revisión GLB seleccionada, el preparador la comprueba antes de procesar y antes de invocar el motor; la salida registra proyecto, revisión y superficies. Se añadió prueba de revisión obsoleta. Pendiente ejecución en ASUS.
- Limitaciones: revisión basada en mtime GLB, no huella integral de BLEND, inventario y fotos; queda pendiente copia de entradas y comprobación de integridad de todos los activos, integración con cola Integral y ensayo visual. La CLI anterior conserva compatibilidad sin revisión explícita. No se modificaron modelos privados.

## Detalle fotográfico
- Operador confirmó SELFTEST OK en 4a00a23: perspectiva, revisión y huellas de entrada.
- f0a9cba: normales tangenciales aproximadas desde luminancia de alta frecuencia, máximo 512 px, intensidad 0–4, desactivado por defecto. Reutiliza el soporte normal del motor Reality. No representa relieve físico medido; sombras pueden producir artefactos.
- Panel añade control por superficie. Pruebas sintéticas nuevas pendientes en ASUS; falta prueba de exportación BLEND/GLB y evaluación visual. No se añadió rugosidad derivada ni se modificaron originales.

## Rugosidad y comprobación PBR
- SELFTEST de normales confirmado en ASUS, aecd8d3.
- 3847a3b y fa97518: rugosidad base y variación aproximada por contraste local, 512 px máximo, opcional y desactivada por defecto. No es medición óptica. Nuevos casos sintéticos pendientes.
- Exportación Reality exige presencia de slots normal y metallicRoughness cuando se solicitaron; no prueba todavía calidad ni correspondencia visual del mapa. Falta ensayo real Blender/GLB y revisión de Casa 48. Los modelos originales siguen intactos.

## Validación PBR, render y planificación ECOIA
- Operador confirmó 9551886: prueba real Blender, F01/P01, seis imágenes incrustadas, ningún mapa solicitado faltante, BLEND reabierto, originales conservados.
- Operador confirmó 4040d77: 20 pruebas Integral OK (4.138 s). Perfiles de calidad y cámara aún requieren render real.
- Catálogos Prompt Studio: 306+69 referencias; aviso MIT del catálogo principal no acredita derechos individuales de medios ni del catálogo adicional. No ejecutar referencias ni confundirlas con adaptadores funcionales.
- 3ab9a4e: ECOIA Companion añade plan local mediante Prompt Studio; no autoriza ni ejecuta operaciones. Prueba CLI añadida; pendiente validación ASUS. El clasificador sigue siendo heurístico; no hay entrenamiento LLM ni traducción automática a cola Integral.

## Relevancia de ECOIA
- Operador confirmó 24 pruebas OK en 152c3ca, pero la consulta de vivienda devolvió referencias irrelevantes por empate de puntuación cero.
- 5859958: vocabulario bilingüe y filtro de dominio/motor, sin selección automática de coincidencias vacías. Pruebas de regresión añadidas. No es comprensión semántica entrenada; puede omitir referencias pertinentes.
- prompt_execute.py ya prepara encargos architecture, roof y polygon_frame con especificación explícita y validación del panel histórico. No ejecuta por sí mismo ni sustituye la cola privada Integral Linux. No duplicar adaptador ni publicar encargos privados. Pendiente prueba local y conexión tipada con Integral.

## ECOIA y cola privada Integral
- Operador confirmó 26 pruebas OK en c9fd793 (5.280 s) y referencias de arquitectura pertinentes para la consulta en español.
- 6879a66 amplía prompt_execute con propuestas Integral tipadas para proyectos existentes, revisión explícita, catálogo vigente y opciones permitidas. No sustituye los adaptadores de geometría nueva.
- 0ef5941 añade comando ECOIA queue con JSON explícito. No infiere acción, proyecto ni consentimiento; inserta solicitudes pendientes y conserva la autorización del panel. Dos pruebas de regresión añadidas; pendientes en ASUS. No se envían encargos privados a GitHub ni se inicia Blender por esta interfaz sin aprobación.

## ECOIA en panel web Linux
- Operador confirmó de0bc4e: 28 pruebas OK; c558fbf: 31 pruebas OK (4.812 s).
- 3e657b7 integra el intérprete existente en Integral, con selector de revisión y campo de instrucciones en español. La propuesta queda pendiente; reutiliza POST protegido y autorización de la cola. No añade procesos ni puertos.
- Dos pruebas de regresión del formulario añadidas; requieren validación en ASUS y reinicio normal del panel cuando no existan tareas activas. No se ha probado interacción de navegador real ni voz. No se modifican proyectos ni rama Windows.

## Atmósfera procedural EcoRender Linux
- Operador confirmó cc8f09a: 37 pruebas OK y renders sintéticos day, sunset, night e interior correctos; original validado previamente. No son pruebas de hiperrealismo de Casa 48.
- 4faac16 incorpora Nishita para day/sunset/interior, AgX y exposición por perfil; noche conserva ambiente constante. Disco solar procedural desactivado para evitar duplicación con el sol existente. Configuración artística, sin norte geográfico ni cálculo lumínico certificado.
- Regresión real amplía comprobación de nodos y exposición reabriendo BLEND. Pendiente ejecutar en ASUS. GLB no garantiza equivalencia de atmósfera o gestión de color con Cycles; no publicar modelos privados.
