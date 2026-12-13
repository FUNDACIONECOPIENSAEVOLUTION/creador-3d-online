# EcoBlend Integral para Linux · Continuidad de ChatGPT Web

**13 de diciembre de 2026 · Rama `feature/direct-engine`**

La siguiente sesión debe verificar la instalación del ASUS y recuperar una vista autorizada de la revisión correcta. El código está publicado y se probó en laboratorio. **El ASUS aún no está validado con estos cambios.** La herramienta remota de Linux devolvió `-32600 Session terminated`. No se observó un 429 nuevo en esta sesión. La causa histórica del 429 sigue sin atribuirse a un servicio concreto.

El proyecto de trabajo es la versión amueblada guardada en Linux y la referencia es su variante de materiales. Los dos identificadores exactos figuran en la entrega privada de Geovanny. Mantenerlos fuera de cualquier buzón público, junto con claves, fotografías, planos, modelos e informes con rutas locales. No reutilizar los ID del laboratorio en el ASUS.

## Entrega de código

| Repositorio y revisión | Qué contiene | Verificación |
| --- | --- | --- |
| [EcoBlend 747c870](https://github.com/FUNDACIONECOPIENSAEVOLUTION/creador-3d-online/commit/747c8703d6fdfae2a2045fe5d15c914057a7d18d) | [PR 16](https://github.com/FUNDACIONECOPIENSAEVOLUTION/creador-3d-online/pull/16) integrada sobre 3ffd039 con la revisión f0573eb. Protección de salidas y detección de OpenImageDenoise. | Ensayo de fusión sin conflictos, cuatro vistas CPU, GLB, BLEND y auditoría. GitHub confirmó la fusión. |
| [EcoBlend b4e1bcd](https://github.com/FUNDACIONECOPIENSAEVOLUTION/creador-3d-online/commit/b4e1bcd6a194a730db68721bade503c7a64b3567) | Panel, cola, motor, revisión con baño, materiales, planos, intercambio BIM/CAD, visor y recorrido portátil. | 17 acciones probadas individualmente o en la ejecución integral. La batería se ejecutó localmente. El flujo de calidad de esta rama se activa por PR o manualmente. |
| [EcoAgente ba66b2c](https://github.com/FUNDACIONECOPIENSAEVOLUTION/ECOAGENT-Open-Source-Browser-Automation/commit/ba66b2c97fc96dd966f2ff3d24d8b7016e00751f) | Identidad por instalación, supervisor del transporte e imágenes recuperables tras reconexión. | Diagnóstico local, prueba de escritorio y pruebas de regresión. |
| [EcoAgente b7cb17b](https://github.com/FUNDACIONECOPIENSAEVOLUTION/ECOAGENT-Open-Source-Browser-Automation/commit/b7cb17bdcd3534bd0a5cc1540593377e763f8813) | Permiso visual asociado al proyecto y a la revisión elegida en el panel. | [Verificación de EcoAgente](https://github.com/FUNDACIONECOPIENSAEVOLUTION/ECOAGENT-Open-Source-Browser-Automation/actions/runs/49143221458) y [recuperación Linux](https://github.com/FUNDACIONECOPIENSAEVOLUTION/ECOAGENT-Open-Source-Browser-Automation/actions/runs/49143221454) correctas. |

No se tocó la rama de publicación de Windows, su instalación ni el archivo compartido histórico `direct/job.json`. Los receptores Linux anteriores a la actualización siguen leyendo el buzón antiguo hasta que se cambie la versión y se reinicie el panel.

## Qué hacer al recuperar la sesión

1. Consultar [perfiles](OS_PROFILES.md), [procedimientos](STUDIO_SKILLS.md) y la [guía de recuperación](https://github.com/FUNDACIONECOPIENSAEVOLUTION/ECOAGENT-Open-Source-Browser-Automation/blob/feature/linux-ecoblend/docs/RECOVERY_WEB_LINUX.md). Confirmar el perfil `ecoagent-linux`, la plataforma y el valor `installation` en `ecoagent_local_health`. Compararlo con `device` del panel. Es aleatorio y persistente por instalación, compartido entre las dos aplicaciones. No es una credencial ni una identidad de hardware. Una copia completa del perfil requiere revisar su identidad.
2. Con acceso local autorizado, verificar los árboles de trabajo y sus ramas antes de actualizar. Si hay modificaciones locales, preservarlas y resolver la divergencia. Solo en árboles limpios, actualizar por avance rápido las dos ramas indicadas. Recargar una sola vez los procesos de Linux que aún estén usando la versión anterior cuando terminen las tareas activas. El lanzador Integral reutiliza servicios ya identificados y omite pestañas adicionales. La opción local `--open-tabs` repone las pestañas cerradas. Si detecta una instalación parcial, detiene el arranque y conserva los procesos ajenos.
3. Consultar el panel del propio equipo en [8787](http://127.0.0.1:8787/) y su [estado](http://127.0.0.1:8787/health). Verificar el perfil `ecoblend-linux`, el protocolo `ecoblend.linux/1`, el identificador de instalación y las 17 acciones. Los enlaces de bucle local funcionan en el equipo del operador. La respuesta local no acredita conexión con ChatGPT Web.
4. Consultar el [catálogo de Integral](http://127.0.0.1:8787/api/integral/projects) o el [catálogo del visor](http://127.0.0.1:8788/api/projects). Comparar los dos ID privados con los asignados por el ASUS y usar las revisiones actuales como cadenas de texto en nanosegundos. Verificar que existan el BLEND y GLB de origen y el GLB de referencia. Confirmar localmente procedencia y derechos de los materiales. Si falta un origen o hay dudas, detener ese encargo. No usar automáticamente el último proyecto.
5. Para el piloto, elegir la operación **Casa 48** del panel con ambas revisiones, agregarla, revisar el contenido y autorizar la ejecución una sola vez. Conservar el manifiesto de la nueva carpeta. Para resultados visuales, elegir el proyecto de salida y autorizar expresamente sus imágenes en el panel. El permiso corresponde a ese proyecto y revisión, dura veinte minutos y permite hasta tres intentos. Cada intento de captura consume uno, incluso si falla.
6. En ChatGPT Web, pedir `ecoagent_ecoblend_live_review` con `action=status`. Comprobar instalación, proyecto y `expectedRevision`. Si `available` contiene la revisión correcta, pedir `action=view` y una vista. Si hace falta una captura nueva y queda permiso, pedir `action=capture` una vez y volver a consultar. Las vistas son `front`, `side`, `top`, `iso` y, cuando hay cubierta, `top_open` e `iso_open`. Comprobar ID y SHA-256 del PNG. Ante una desconexión volver a consultar antes de consumir otro intento. Nunca conceder autorización desde el canal remoto.
7. Comparar con la revisión anterior, registrar hallazgos por pieza y acordar el siguiente encargo. Las solicitudes redactadas en el visor permanecen en la bandeja privada de revisiones. No se convierten en código ni en permiso. Antes de cerrar, registrar revisión inicial, revisión resultante, acción, prueba, fallo, evidencia y decisión. El permiso local debe poder revocarse en cualquier momento.

## Interfaces y autorización

- [Panel principal](panel_v0925.py) y [controles de Integral](integral_panel_linux.py). Formularios locales con validación de origen y token. El panel utiliza el lanzador [Integral Linux](studio_launcher_integrated_linux.py). El servicio de materiales por superficie permanece en [8789](http://127.0.0.1:8789/).
- [Cola](integral_queue_linux.py). SQLite privado en `~/.local/state/ecoblend/integral-linux.sqlite3`. Guarda la solicitud completa, su huella, fechas, estado, huellas de entrada, resultado y referencia de evidencia. La revisión del visor corresponde a la marca de tiempo del GLB. El manifiesto conserva huellas de contenido. La autorización se vuelve a comprobar frente a las entradas antes de iniciar y al terminar.
- [Ejecución](integral_runner_linux.py). Un trabajador en serie usa procesos CLI locales con acciones fijas, dos hilos de Blender, ejecución automática de scripts del modelo desactivada y plazos limitados. El canal de imágenes inspecciona el visor. Blender y FreeCAD se ejecutan únicamente desde Direct Engine. No hay comandos de shell, ejecutables ni rutas de archivo en la solicitud.
- [Buzón exclusivo de Linux](jobs-linux.json). Acepta un lote de hasta 20 solicitudes con destino explícito. Está vacío al publicar. Para pruebas no confidenciales se conserva la lectura de solicitudes antiguas en el canal de Linux. No enviar encargos Linux al archivo histórico. Una prueba de lectura nunca debe cambiar el buzón de Windows.
- Para datos privados, usar el panel local o el importador `http://127.0.0.1:8787/private-import#<base64url>` con el JSON UTF-8 codificado solo en el fragmento. El fragmento se elimina de la barra al abrir. Es codificación reversible. No enviar enlaces privados a repositorios, chats públicos, registros ni terceros. Una operación de previsualización añade la solicitud a la cola para revisión local.
- El canal nuevo registra los estados `pending`, `approved`, `running`, `done`, `rejected`, `interrupted` y `blocked`. Repetir un ID idéntico conserva su estado. Reutilizarlo con cambios se rechaza. Un trabajo interrumpido durante el proceso queda registrado y no se relanza automáticamente. Los trabajos ya aprobados y aún sin iniciar se conservan. Para reintentar uno bloqueado se requiere comprobar la causa y aprobar una solicitud nueva.
- Las carpetas de trabajo incompletas `.working-*` quedan fuera del catálogo. La publicación de una revisión final se realiza renombrando la carpeta completa. Las entradas permanecen intactas. El manifiesto local es la referencia para comparar resultados.

### Solicitud de ejemplo con datos ficticios

```json
{
  "protocol": "ecoblend.linux/1",
  "jobs": [{
    "protocol": "ecoblend.linux/1",
    "device": "linux-00000000000000000000000000000000",
    "id": "example-001",
    "action": "integral",
    "project": "job-example-source",
    "revision": "1000000000000000001",
    "reference": "job-example-pbr",
    "reference_revision": "1000000000000000002"
  }]
}
```

El panel admite también la solicitud individual. Reemplazar cada valor por los datos de una revisión autorizada y comprobar el destino. Un dispositivo ajeno, campos adicionales o revisiones numéricas se rechazan.

| Acción | Resultado y límites |
| --- | --- |
| `projects` | Listado del catálogo local. Se representa con proyecto `catalog` y revisión `0`. |
| `audit`, `inspect` | Auditoría de mallas evaluadas, imágenes, topología y comprobaciones de referencia. No altera el archivo de entrada. |
| `materials`, `recolor` | Transferencia de color base desde GLB incrustado, mapas de normales y rugosidad con escala física o acabado simple por ID de pieza. La primera requiere referencia y revisión. La segunda requiere `piece` y `color` hexadecimal de seis cifras sin prefijo. |
| `plan`, `dxf` | Planta SVG de sección y huellas. DXF usa milímetros, capas y relectura con ezdxf. |
| `bim`, `ifc` | IFC4 en metros, jerarquía espacial y geometría triangulada evaluada. No equivale a una familia BIM paramétrica completa. |
| `step` | FreeCAD prepara la envolvente prismática en mm, vuelve a abrirla y verifica cantidad de sólidos, validez y volumen. Excluye mobiliario, vegetación y redondeos. |
| `blend`, `glb`, `render`, `walk` | Editable, GLB autocontenido, render de la cámara activa o recorrido por la misma revisión. El visor usa Three.js. Para HTML portátil se necesita una copia local compatible con su licencia. Si falta, el manifiesto marca `portable=false` y el enlace requiere el visor local. |
| `repair`, `services`, `integral` | Operaciones limitadas a la plantilla amueblada original de Casa 48. La reparación y las redes producen variantes independientes. La operación integral genera también acabados, siete cámaras, renders, IFC, STEP, SVG, DXF y recorrido. No volver a ejecutar la plantilla sobre un modelo ya ensamblado. |

## Recuperación sin duplicar trabajo

El [supervisor de Linux](https://github.com/FUNDACIONECOPIENSAEVOLUTION/ECOAGENT-Open-Source-Browser-Automation/blob/feature/linux-ecoblend/scripts/recovery_linux.py) comprueba credenciales y transporte por separado. Un 403 en el catálogo de modelos no demuestra por sí solo falta de permiso del túnel. El rechazo de autenticación del transporte y las cuotas detienen los reintentos. Ante una salida transitoria reconocida del cliente propio se permiten hasta dos reintentos con espera creciente. Se respeta Retry-After o se detiene el intento si el valor es desconocido o supera 120 segundos. Una sesión ya terminada en el servidor externo puede requerir reconexión desde el cliente autorizado. El supervisor solo recupera el proceso que inició. No intenta renovar permisos, terminar otros procesos ni reproducir encargos.

## Evidencia de laboratorio

Se usó una copia del respaldo recuperado. La referencia PBR se reprodujo con el generador sintético del repositorio. No se presume equivalencia binaria con las carpetas del ASUS. Se inspeccionaron las variantes privadas de jardín e iluminación y se reutilizaron sus procedimientos. El trabajo parte del BLEND anterior. El STEP se deriva de esta revisión como aproximación geométrica. Para obra nueva de precisión, iniciar la definición paramétrica en FreeCAD y comprobar cotas antes del acabado en Blender.

| Comprobación | Resultado observado |
| --- | --- |
| Entorno aislado | Blender 4.3.2, FreeCAD 1.0.0, Python 3.12, Node 24, Chromium en software. Perfil objetivo aún pendiente de ensayo en Mint con Blender 4.0.2 y FreeCAD 1.1.4. |
| EcoBlend | 35 pruebas Python, incluidas 17 nuevas. Cuatro pruebas Node. Pruebas independientes de panel y receptor. Dos autopruebas Blender. Ejecución satisfactoria de las 17 acciones con datos de laboratorio. |
| EcoAgente | 11 pruebas Python y 255 correctas de 257 pruebas Node. Dos específicas de Windows omitidas en Linux. El proceso local anunció 67 herramientas. |
| Revisión final | 444 mallas de Blender, 30 imágenes empaquetadas y diez materiales con tres mapas. Cero errores y cero advertencias en el validador Khronos 2.0.0-dev.3.10. Se verificaron el contenido GLB integrado en el HTML y las huellas de las entradas. |
| Intercambio | 193 elementos IFC4, cero incidencias en el validador de esquema de IfcOpenShell, 52 sólidos STEP y DXF reabierto sin errores de auditoría. |
| Navegación | Chromium abrió el visor local y el HTML sin servidor. Se probaron cámaras, movimiento, capas, color y captura con ID de proyecto y revisión. Un ID inexistente dejó el visor sin selección. |
| Transporte local de imágenes | Se concedió acceso en un perfil de laboratorio, se capturaron seis vistas, se reinició el cliente stdio y se recuperaron seis PNG con ID y huellas coincidentes. Quedaron dos intentos. La revocación bloqueó la siguiente lectura. Falta la recepción en ChatGPT Web desde el ASUS. |

### Resultados de diseño y límites

- El [ciclo de corrección](integral_rules_linux.py) identificó ocho interferencias por cajas envolventes con el nuevo tabique. Se recolocaron escritorio, pantalla, pie de pantalla, silla, respaldo, teclado, cuadro y lámina con sus piezas asociadas. La segunda prueba registró cero cruces del mismo conjunto. Una sola corrección determinista está autorizada por encargo. Si quedan cruces se bloquea la salida.
- La revisión de planta con malla de 5 cm comprobó rutas a sala, cocina, dormitorio, estudio y baño para radios de 22 y 36 cm. Se ajustó el punto del estudio al ubicar la biblioteca. Quedan pendientes giros, desnivel de acceso, privacidad del baño a través del estudio y verificación de puertas cerradas. Las posiciones y medidas del prototipo requieren validación de diseño.
- Las tres redes conceptuales comprenden siete trazados y catorce segmentos. Dos recorridos, RED_A1_7 y RED_E3_5, atraviesan M03. Confirmar pasos y separación con los responsables del proyecto antes de diseñar instalaciones. No son cálculos constructivos.
- Las vistas de presentación ocultan las redes, que se activan en el visor. El jardín se despeja en las vistas de control sin cubierta. Los tonos de los materiales procedurales se aproximan en GLB. La iluminación en tiempo real y el render Cycles no son fotométricamente equivalentes.
- La validación del GLB y sus unidades prepara el intercambio con visores compatibles. Quedan pendientes el rendimiento en el ASUS, Firefox, los dispositivos móviles y la prueba de realidad aumentada. No se produjo un USDZ ni se certificó WebXR.

## Dependencias y decisiones de integración

No instalar complementos en bloque. Antes de activar un recurso en producción, conservar versión, licencia y origen del activo, comprobar compatibilidad del intérprete y medir tiempo, RAM y tamaño de salida con una copia. Los derechos del código y de cada objeto o textura se revisan por separado.

| Recurso | Evaluación para este perfil |
| --- | --- |
| [Blender Skills](https://github.com/EL4CTEO/blender-skills) y [blender-skill](https://github.com/luckystrker/blender-skill) | Guías MIT según [inventario previo](SKILLS_ADAPTATION_LINUX_20261212.md). La primera ya contempla versiones posteriores de Blender. Portar procedimientos a pruebas locales en 4.0.2. No ejecutar servidores de terceros. |
| [IfcOpenShell y Bonsai](https://github.com/IfcOpenShell/IfcOpenShell) | Biblioteca IFC LGPL y complemento Bonsai GPL. Se probó la biblioteca Python 0.8.3.post2 de forma aislada. Se mantiene Bonsai fuera del arranque de Blender por dependencias y versión. |
| [ezdxf](https://github.com/mozman/ezdxf) | MIT. La versión 1.4.5 funcionó para DXF en milímetros. Mantener sus dependencias en el Python del panel. |
| [Rust](https://github.com/rust-lang/rust/blob/master/COPYRIGHT) | Herramientas con licencias MIT o Apache-2.0 según componente. Conservar el indexador y las comprobaciones Python existentes. Comparar resultados antes de habilitar aceleración. |
| [meshoptimizer](https://github.com/zeux/meshoptimizer) y [glTF Transform](https://github.com/donmccurdy/glTF-Transform) | MIT. Candidatos para derivados móviles. Medir decodificación y conservación de IDs, UV, tangentes y capas. El GLB de referencia permanece sin compresión dependiente de decodificador. |
| [Sverchok](https://github.com/nortikin/sverchok) y [Geometry Nodes](https://docs.blender.org/manual/en/latest/modeling/geometry_nodes/index.html) | Sverchok GPL-3.0 requiere comprobar la versión y las dependencias. Priorizar nodos integrados en Blender para pruebas de bajo consumo. Ambos quedan fuera de la ruta obligatoria de arranque. |
| [Three.js](https://github.com/mrdoob/three.js) | MIT. R170 probado localmente. Para el recorrido portátil se necesitan el módulo, OrbitControls, GLTFLoader, BufferGeometryUtils y LICENSE dentro de vendor/three. Se incorpora su aviso. |
| Texturas propias y [Poly Haven](https://polyhaven.com/license) | Esta prueba usa color sintético y mapas propios. Para recursos CC0 externos, archivar la ficha individual y las condiciones de descarga antes de incorporarlos. No se redistribuyó una biblioteca de terceros. |

## Criterios de aceptación en el equipo real

- Coinciden identidad de instalación, perfil, proyectos, revisiones y permisos. Un segundo inicio no abre procesos o pestañas extra. El buzón anterior de Windows permanece intacto.
- Dos solicitudes diferentes quedan en cola. Un ID repetido no vuelve a ejecutar el motor. Alterar origen o referencia después de la aprobación bloquea la tarea. Una interrupción no reproduce una operación iniciada.
- Se verifica una revisión del ASUS con el modelo y la referencia reales. El resultado conserva los originales, identifica los archivos y supera las pruebas de geometría, aperturas, materiales y escala. Comparar los ID de BLEND, GLB y representaciones derivadas.
- ChatGPT Web recibe al menos una imagen con proyecto, revisión y SHA-256 correctos. Tras desconectar, recupera la misma evidencia sin nueva captura y la revocación impide leer más imágenes.
- Solo después de esas pruebas marcar el flujo remoto como operativo. Si un control falla, registrar la capa afectada y la última evidencia verificable sin compartir secretos.
