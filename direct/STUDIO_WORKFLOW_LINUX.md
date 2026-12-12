# Casa 48 · flujo de trabajo en Linux

Desde la raíz de feature/direct-engine, ejecutar `python3 direct/studio_render_linux.py --demo --quality preview --review`. Usar dos hilos en CPU. Preview produce 900 px de ancho con 16 muestras, medium 1400 con 40 y final 2400 con 96. La revisión requiere las dependencias locales del visor. Se puede omitir --review.

## Entrega y control

- Conservar el proyecto original. El script crea una base y una variante job-studio independiente. Abrir demo.blend para editar y demo.glb para intercambiar. La vista de render.png recorta dos muros y oculta el techo después de guardar el modelo completo.
- Abrir recorrido.html localmente con WebGL. Elegir Sala, Cocina, Habitación o Estudio. Arrastrar para mirar y usar WASD. Vista 3D permite inspeccionar la cubierta. Este exportador usa colores base y colisiones simplificadas de esta vivienda. No aplicarlo a planos arbitrarios.
- Para fotografías propias, consultar surface_map.svg y surface_inventory.json. En el panel local 8789 seleccionar el proyecto y las referencias de photo_references. Corregir las cuatro esquinas y revisar la escala UV. Usar el visor 8788 para el GLB con imágenes. Ejecutar `python3 direct/studio_render_linux.py --project ID_DE_LA_VARIANTE --quality medium` para renderizar una copia de un proyecto de confianza con demo.blend. Este modo no añade mobiliario ni genera recorrido autónomo.
- Revisar audit.json antes de modificadores y studio.json para la exportación. Verificar huecos, rutas, escala, imágenes incrustadas y rendimiento en destino. No publicar fotos privadas.

## Evidencia del 12 de diciembre de 2026

Blender 4.3.2 en entorno de prueba, dos hilos. Casa de 8 × 6 m, 146 mallas, 23 712 triángulos exportados. Rutas comprobadas en cuadrícula de 5 cm desde la entrada hasta las cuatro posiciones. Prueba independiente del pintor con dos imágenes sintéticas incrustadas en GLB. Falta probar Firefox y Blender 4.0.2 en el ASUS.

## Límites de la integración

Consultar [la auditoría](AUDITORIA_LINUX_20261212.md). Los perfiles de Blender Skills orientados a versiones posteriores requieren adaptación. El catálogo integration_phase1.py no acredita activación. Antes de habilitar complementos de CAD, anatomía o animación, documentar versión, licencia del código y de cada recurso, compatibilidad y prueba reproducible. No importar complementos de terceros automáticamente.
