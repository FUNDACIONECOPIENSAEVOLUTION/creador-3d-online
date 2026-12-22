# Integración piloto BOB + Sculta + Rattle
2026-12-22. No cambia los lanzadores, buzones, paneles ni la versión estable. Los nuevos adaptadores se ejecutan manualmente; ninguna descarga automática al iniciar EcoBlend.

## Arquitectura
Una fuente local de datos de arquitectura validada → piezas métricas con ID → BOB/Sculta para intercambio GLB ligero → Blender verifica importación y posición de cada pieza → galería existente. Los originales no se modifican. FreeCAD sigue siendo autoridad del CAD editable/STEP; Blender conserva modelado complejo, PBR de fotos, UV, materiales, mobiliario, animaciones e inspección final. BOB es candidato rápido de geometría y render CPU; Sculta es candidato rápido de geometría/preview y reducción de GLB. Comparar resultados reales y no rendimiento de marketing. Sculta tiene conversores DXF/STEP/GLB según documentación reciente, pero el convertidor de la finca aún no se ha validado.

- Linux: perfil independiente, BOB y Sculta nativos separados de Blender/FreeCAD. Objetivo geometry → BOB; preview → Sculta; photo → BOB (preview experimental).
- Windows: perfil propio; Sculta nativo es primera opción geometry/preview. Blender queda para photo hasta verificar BOB por WSL en ese equipo. BOB no es ejecutable Windows nativo; ruta WSL optativa explícita, pendiente de prueba. Nunca mezclar configuración Linux, binarios, proyectos, claves ni lanzadores.
- Rattle: BOB se compila en Rattle, pero su target release salta las pruebas formales. No implica código verificado. Rattle/AnTT tienen limitaciones conocidas; su autor desaconseja producción. No migrar EcoBlend. Investigación en máquina aislada Linux x86-64 AVX2, bootstrap exige aproximadamente 32 GiB de RAM, 4–6 horas en 12 núcleos y almacenamiento. No construirlo en los PCs modestos. Para investigar tras resolver compatibilidad exacta, desde checkout de BOB v1.1 y checkout Rattle compatible con build/rattle, enlazar third_party/rattle según upstream y ejecutar bazel build //:bob_proved; no se ejecutó esta prueba. Fuentes y revisión registradas en lock, no se afirma que ese commit compile BOB.

## Instalación explícita sin cambios de PATH
Ejecutar `python3 direct/install_light_engines.py` (Windows: `py -3`) para plan. Añadir `--install` solo cuando se autorice instalación. Descarga binarios oficiales fijados por versión y SHA-256, sin ejecutar scripts remotos. Instalación en ~/.ecoblend-light/linux/bin o ~/.ecoblend-light/windows/bin. No se distribuyen binarios GPL/MIT en GitHub ni se incorpora código de esos proyectos: cada herramienta se descarga de su origen, como proceso separado. Revisar licencias y avisos antes de redistribución. Sculta native Windows ZIP verificado por SHA-256 pero ejecutable no probado en Windows. BOB WSL: descargar el binario Linux fijado dentro de la distribución dedicada, comparar SHA-256 lock, chmod +x; ejecutar desde Windows con --wsl-distro y --wsl-bin (ruta absoluta Linux) tras revisar WSL. No instalar WSL automáticamente. Puede indicar un binario local con ECOBLEND_BOB/SCULTA/BLENDER; un override requiere confianza del operador.

## Ejecución de aceptación (únicamente finca)
Preparar la especificación métrica JSON local revisada, derivada de DWG/DXF (por ahora solo subconjunto rectangular compatible con Architecture 0.9.2). Fuera del repositorio crear, con rutas propias del equipo, un manifiesto JSON privado:
```json
{"project":"finca-sede-campestre","dimensions_reviewed":true,"spec_sha256":"SHA256_DEL_JSON_REVISADO","plans":["Plano.dxf"],"photos":["referencia.jpg"],"videos":[]}
```
No marcar cotas revisadas hasta revisar realmente. No copiar planos, fotos, videos ni el manifiesto a GitHub. `--projects` debe indicarse con la carpeta de proyectos propia del equipo.

```bash
python3 direct/light_engine_lab.py --projects /ruta/local/projects --spec /ruta/finca/spec.json --finca-manifest /ruta/finca/referencias.json --engine compare --runs 3 --preview
```

Windows equivalente con `py -3`, rutas locales Windows y `--engine sculta` en primera prueba. BOB en WSL opcional con `--engine bob --wsl-distro NombreDistro --wsl-bin /ruta/bob`; esta ejecución requiere validación en Windows. `--goal geometry|preview|photo` selecciona un candidato por perfil sin modificar motores existentes. `--preview` genera PNG técnico o imagen CPU a baja resolución, no el render definitivo ni una comparación idéntica de iluminación. Las fotos del manifiesto son evidencia de origen, no se aplican todavía. Los GLB van a nuevos directorios job-light-*; un fallo conserva logs en directorio oculto .light-* y no se muestra en galería. Solo el resultado con todas las piezas y escala comprobada se publica localmente. No iniciar servicios ni metadatos remotos. Consultar FINCA_ACCEPTANCE.md.

## Validación y límites
`python3 -m unittest discover -s direct -p test_light_engine_lab.py` (9 pruebas unitarias, no pruebas de la finca). Se usaron BOB 1.1, Sculta 0.4.7 (descargas verificadas) y Blender 4.3.2 en sandbox Linux. Tres exportaciones por motor y por conjunto. Los tres motores conservaron todas las piezas, triángulos y cotas al reimportar en Blender; catálogo local reconoció los tres GLB del ensayo de 60 m². Los tiempos de solo generación+exportación no incluyen validación Blender ni render. RAM RSS de hijo Linux incluye el overhead de fork/exec y no equivale a RAM del equipo; Windows sin métrica validada. Render BOB y Blender 640×360, 16 muestras, 2 hilos, distinto encuadre, materiales y denoising; Sculta 640×640 técnico. No comparar calidad por tiempo. 

### Resultados históricos (anteriores a la regla de la finca)

| Caso | Motor | Mediana export ms | Pico RSS MiB | GLB bytes | Render ms |
|---|---|---:|---:|---:|---:|
| 48 m² (26 piezas) | bob 1.1 | 2.422 | 15.375 | 33668 | 1615.768 |
| 48 m² (26 piezas) | sculta 0.4.7 | 4.708 | 15.375 | 13772 | 7.157 |
| 48 m² (26 piezas) | Blender 4.3.2 | 1912.716 | 248.219 | 43420 | 5042.943 |
| 60 m² (66 piezas) | bob 1.1 | 3.495 | 15.500 | 84168 | 1581.446 |
| 60 m² (66 piezas) | sculta 0.4.7 | 5.594 | 15.625 | 24800 | 10.171 |
| 60 m² (66 piezas) | Blender 4.3.2 | 2268.469 | 249.211 | 110304 | 5818.835 |

Los modelos genéricos fueron generados antes de la decisión de la finca. No son evidencia de fidelidad de la finca ni se usarán como caso funcional en adelante. La vivienda de dos plantas y sus cubiertas complejas requieren adaptar el inventario real de piezas y materiales; no se simulará su terminación.

## Preparación Windows — 22 de diciembre (aditiva)
`py -3 direct/windows_ready.py --selftest` y `py -3 -m unittest discover -s direct -p test_light_engine_lab.py` verifican contratos sin ejecutar la finca. `py -3 direct/windows_ready.py --install-sculta` detecta rutas conocidas, instala solo la CLI nativa de Sculta si falta, comprueba el SHA-256 del ejecutable antes de iniciarlo, y consulta panel/visor/materiales localmente. No cambia la versión estable ni los lanzadores. El informe privado queda en `%LOCALAPPDATA%\EcoBlend\Diagnostics`; opciones `--root`, `--finca`, `--dxf`, `--glb`, `--blender`, `--freecad` permiten seleccionar recursos locales. Verifica inventario ASCII DXF (no dimensiones) y cabecera GLB (no geometría completa). Si hay un único DXF Base en la carpeta de finca, lo inspecciona sin modificarlo; no equivale a aprobación de cotas. Nunca compartir informes automáticamente.

El selector `compare` Windows ejecuta Sculta y Blender de forma secuencial; BOB solo si WSL fue configurado explícitamente. La memoria pico del proceso se intenta consultar mediante GetProcessMemoryInfo y puede quedar nula; no incluye necesariamente procesos descendientes. Métricas Windows y tiempos reales de la finca aún requieren prueba en el PC. No instalar componentes opcionales ni activar WSL automáticamente. Conservar el perfil de dos hilos, vista previa de 1024 px y una tarea a la vez.
