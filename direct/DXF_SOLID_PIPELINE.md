# EcoBlend — DXF a sólidos paramétricos (piloto)
Fecha de implementación: 2026-12-23.

## Auditoría y propósito
- Linux `feature/direct-engine`: `importar_dwg_linux.py` convierte DWG a DXF; `cad_plan_v0928.py` crea primitivas desde JSON y `cad_visual_v0929.py` convierte primitivas en GLB. Faltaba el puente de contornos explícitos de DXF a sólidos.
- Windows: el PR #17 incluye `finca_dxf_reference.py` (referencia alámbrica) y `architecture_candidate.py` (volúmenes conceptuales a partir de JSON, con Part::Feature). Este módulo complementa ambos con selección por handle DXF, croquis + extrusión paramétrica y exportación STEP. No sustituye ni altera el PR #17. La prueba de motores Windows nativos de la revisión previa 3766fd1 fue aprobada con datos sintéticos; comprobar cada revisión nueva. PR #18 preserva el piloto Linux BOB/Sculta.
- Este piloto no reemplaza motores, lanzadores, buzones ni versiones estables. Reutiliza el descubrimiento de ejecutables de `agent_v04.locate` y el contrato de galería `job-*/demo.glb`.

## Uso privado (solo archivos locales)
Instalar/presenciar `ezdxf==1.4.5` en el entorno Python elegido, y tener FreeCAD CLI y Blender instalados. No publicar el DXF, la selección de componentes, los reportes ni los artefactos de una propiedad real. Usar una carpeta Projects fuera del repositorio.

1. Si el original es DWG, convertir una copia a DXF mediante el importador existente o LibreDWG instalado localmente. La ruta DWG no está probada por este piloto.
2. Inventariar candidatos, tipos y capas: `python direct/dxf_solid_pipeline.py ruta/privada/plano.dxf`. La salida contiene información privada; no copiarla a una incidencia pública. El identificador (handle) debe corresponder a un contorno real revisado.
3. Crear un JSON privado de selección. El siguiente ejemplo es ficticio; NO corresponde a una propiedad y los handles son ilustrativos:
```json
{"units":"mm","components":[{"handle":"2F","id":"Wall01","base_mm":0,"height_mm":2500,"color":[0.6,0.3,0.2]},{"handle":"30","id":"Column01","base_mm":0,"height_mm":2500,"color":[0.6,0.6,0.6]}]}
```
Unidades de origen: mm, cm, m, in, ft; deben coincidir con INSUNITS si no es 0. Si el DXF es unitless, la selección explícita constituye una decisión del operador; contrastar al menos dos cotas primero. Base y altura siempre en mm. No se infieren.
4. Previsualizar el plan de datos sin ejecutar motores:
`python direct/dxf_solid_pipeline.py ruta/privada/plano.dxf --spec ruta/privada/seleccion.json`
5. Autorizar generación local:
`python direct/dxf_solid_pipeline.py ruta/privada/plano.dxf --spec ruta/privada/seleccion.json --projects ruta/privada/Projects --apply`
Se puede agregar `--freecad` y `--blender` con rutas absolutas a los ejecutables. En Linux se reconoce el adaptador Flatpak existente cuando es ejecutable; no se instala nada automáticamente.
6. Abrir el resultado `demo.FCStd` (croquis editable + extrusión por componente), `demo.step`, `demo.blend` o `demo.glb`. Cuando la galería local apunte a la misma carpeta Projects, usar el enlace local devuelto. Si falla una etapa, se conserva una carpeta oculta con sus logs y no se publica un trabajo activo.

## Controles y cobertura
- Admite LWPOLYLINE y POLYLINE 2D heredada cerradas, rectas, simples, XY sin elevación, explícitamente seleccionadas por handle. Rechaza POLYLINE 3D, mallas, curvas ajustadas y cualquier espesor DXF no nulo; la altura se especifica por separado. Rechaza bulges, grosores, autocruces y geometría de bloque/papel. Permite contornos cóncavos.
- Conserva referencia de origen XY reversible, unidades, ID, capa y handle. FreeCAD trabaja en mm; Blender exporta a metros. El original no se modifica (SHA-256 antes y después).
- Reabre FCStd y STEP, verifica inventario, volúmenes y límites de sólidos. Reimporta GLB a Blender y verifica IDs, cotas, presencia de materiales, recursos autocontenidos. El GLB aparece en el catálogo local únicamente después de las verificaciones. La prueba completa consulta la galería HTTP existente, verifica el catálogo y que los bytes GLB servidos coinciden con el archivo. No prueba el navegador interactivo.
- Colores PBR simples de previsualización; no representan texturas reales, material físico certificado ni calidad fotorrealista.
- No interpreta huecos (agujeros interiores), puertas/ventanas, bloques INSERT, líneas sueltas, curvas, geometría inclinada, cubierta, cruces de elementos, detalles constructivos ni comportamiento estructural. Seleccionar cada perfil deliberadamente; los perfiles solapados no se fusionan. No usar para construcción sin revisión profesional.
- 512 componentes, 256 vértices por perfil, 20.000 en total, 64 MiB de DXF; proyectos mayores requieren etapas y revisión de origen. El inventario no garantiza que los candidatos sean sólidos válidos.

## Evidencia de esta ejecución
Pruebas sintéticas ejecutadas en entorno Linux de desarrollo:
`QT_QPA_PLATFORM=offscreen ECOBLEND_TEST_ENGINES=1 python -m unittest discover -s direct -p test_dxf_solid_pipeline.py -v`
FreeCAD 1.0.0, Blender 4.3.2, ezdxf 1.4.5. 14 pruebas aprobadas, incluyendo un flujo real con dos sólidos (uno cóncavo), conversión STEP/FCStd y roundtrip GLB con cotas métricas. El área sintética del contorno cóncavo es 8 m² y su volumen 21,6 m³; no son datos de la finca.
La primera CI remota aprobó contratos Linux/Windows (13 pruebas por plataforma y una omitida explícitamente), gate Linux existente y CI web; la instalación de FreeCAD falló en Ubuntu 24.04 por falta de paquete. Se corrigió la CI de motores para usar un contenedor Debian 13; su resultado se verifica por separado. Windows nativo, realidad aumentada, DWG real y el plano real requieren validación posterior. No publicar material privado ni declarar fidelidad de la finca.


## Port independiente Windows
Código y pruebas idénticos al PR #19 (HEAD ffd2f18bdb6521e6719b0f1053d90a612b52545b), cuya CI completa ha pasado: https://github.com/FUNDACIONECOPIENSAEVOLUTION/creador-3d-online/actions/runs/51458089272. El port parte de la rama piloto Windows y conserva sus herramientas previas. Ejecutar con `py -3` y rutas nativas a FreeCADCmd.exe y blender.exe en una carpeta privada; no confundir los contratos Windows con validación nativa de motores.


## Windows native CI — 2026-12-24
Run 51515916322: FreeCAD 1.1.4 and Blender 5.3 installed successfully; CAD/STEP/GLB checks reached the gallery assertion, which failed with an empty catalog. Linux engines and both contract jobs passed. Normalize the temporary fixture root to match the gallery production ROOT contract (resolved absolute path), and assert project resolution explicitly before catalog lookup. The corrected revision 3766fd1 passed all four CI jobs, including the native Windows roundtrip (run 51523517490); a repeat verification also passed. No real property data used.

## Compatibilidad de contornos heredados (2026-12-24)
El inventario identifica el tipo de entidad en `entity_type`; la selección conserva el tipo y handle en cada componente de `plan.json`. Los contornos 2D antiguos (incluido DXF R12 sin INSUNITS, con unidades explícitas y revisión de cotas) comparten exactamente la validación y extrusión de LWPOLYLINE. No se reconstruyen líneas sueltas, curvas, bloques o agujeros. Se comprueba que los contornos modernos y heredados equivalentes producen las mismas coordenadas, áreas y límites, que el archivo original permanece intacto y que se rechazan contornos abiertos, 3D, ajustados, elevados, con curvatura, ancho o espesor. La prueba con motores usa un perfil moderno y otro heredado; 21 pruebas aprobadas con motores reales en entorno Linux de desarrollo, incluidas las respuestas HTTP 200 del catálogo y GLB. La CI remota de la nueva revisión se verifica por separado.

## Puente DWG local con trazabilidad (2026-12-24)

En ambas ramas, `direct/dwg_solid_pipeline.py` reutiliza el contrato DXF sin tocar el importador Linux anterior, el visor ni los lanzadores. Requiere LibreDWG instalado por separado (dwg2dxf local; versión 0.15 fijada y verificada por hash en la CI), ezdxf, FreeCAD CLI y Blender.

1. Crear una carpeta privada fuera del repositorio para revisiones. Convertir únicamente una copia temporal del DWG:

   `python direct/dwg_solid_pipeline.py convert ruta/privada/plano.dwg --review-root ruta/privada/Revisiones --converter ruta/al/dwg2dxf`

   El resultado contiene `folder`, `dwg_sha256`, `dxf_sha256` e inventario de entidades. El directorio `dwg-review-*` contiene review.dxf, manifest.json, inventory.json y conversion.log. La copia de entrada se elimina; el original no se entrega al conversor. Un error mantiene la etapa oculta y no crea un bundle aprobado.
2. Revisar manualmente el DXF derivado y sus cotas, unidades y handles. Preparar el JSON privado de selección con el formato de este documento. El SHA-256 esperado debe ser el de ese DXF revisado (no el del DWG).
3. Previsualizar:

   `python direct/dwg_solid_pipeline.py plan ruta/privada/Revisiones/dwg-review-ID --spec seleccion.json --expect-dxf-sha256 SHA_REVISADO`

4. Solo después de revisar el plan, generar los sólidos:

   `python direct/dwg_solid_pipeline.py build ruta/privada/Revisiones/dwg-review-ID --spec seleccion.json --expect-dxf-sha256 SHA_REVISADO --projects ruta/privada/Projects --freecad ruta/al/FreeCADCmd --blender ruta/al/blender`

El archivo derivado no se reconvierte al construir, para no cambiar los handles. Se verifica la huella antes del plan y dentro de la generación. plan.json y audit.json incluyen las huellas DWG/DXF y del ejecutable, como trazabilidad local (no son una firma criptográfica de autenticidad). No copia el plano al trabajo activo ni lo sube a GitHub; conserva los límites de perfiles y unidades y las comprobaciones del pipeline existente. Un fallo de auditoría DXF requiere reparar una copia y revisar de nuevo; no se ignoran errores.

Pruebas: en desarrollo Linux, 30 pruebas aprobadas con FreeCAD y Blender reales (incluido puente con conversor simulado), una prueba del binario LibreDWG omitida por no estar instalado. La CI incorpora esa prueba real mediante dxf2dwg y dwg2dxf, con un DWG sintético; sus resultados deben verificarse antes de fusionar. No se ha probado el DWG privado de la sede ni el visor interactivo.
