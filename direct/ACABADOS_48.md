# EcoBlend · Acabados por ambiente · 13 de diciembre de 2026

[Panel HTML de Casa 48](ejemplos/casa48/acabados.html) · [Planta](ejemplos/casa48/planta.svg) · [Inventario previo](INVENTARIO_ECOBLEND_LINUX.md)

En GitHub el HTML se muestra como código. Descargar el archivo original y abrirlo en un navegador que permita JavaScript local. La página no usa red. Los colores se guardan con Guardar colores en acabados.json. Los interruptores solo ocultan o muestran capas en planta. No modifican instalaciones. El adaptador aplica colores base a pisos por ID en una copia del modelo de coordinación. No reproduce el complemento de terceros ni sustituye los materiales físicos de la escena de render.

## Referencias y decisiones

| Fuente | Decisión para el proyecto |
|---|---|
| [Palette Grid](https://savedpixel.com/docs/) | Referencia para paletas y franjas UV. [Activación comercial](https://savedpixel.com/new/). Se creó un selector propio sin incluir el complemento. Próximo ensayo con atlas UV para elementos estilizados. |
| [CodeXr Sidebar v11](https://codexrui.com/components/sidebar-v11) | Licencia propia. Se implementó desde cero un panel adaptable en HTML y CSS con controles de capas, sin copiar React ni activos. |
| [Mixar](https://github.com/Mixar-AI/mixar-app) | Posible correspondencia con el reel, versión 4.1 sin confirmar. Cliente GPL-3.0 basado en Blender 5.3, backend cerrado. Adoptar el concepto de cola de referencias y control de polígonos mediante operaciones validadas. No integrar el backend ni enviar imágenes. |
| [WanGP](https://github.com/deepbeepmeep/WanGP) | [Licencia comunitaria 2.0](https://github.com/deepbeepmeep/WanGP/blob/main/LICENSE.txt) y licencias por modelo. Evaluar por separado en hardware compatible. Usar resultados para presentación, nunca como evidencia de geometría de obra. |
| [Zenith-MedFound](https://github.com/luisagreda-aidev/zenith) | README y LICENSE de master revisados, MIT. Investigación médica. Solo se recomienda adoptar la práctica de pruebas reproducibles y medir coste y precisión. No hay prueba de utilidad como motor de reconstrucción arquitectónica. |

## Verificación

Se probó la generación del HTML y la sintaxis JS, se extrajeron los cuatro valores de color del HTML y se verificó la exportación de 61 mallas y cuatro materiales de piso con Blender 4.3.2. Pendiente la interacción en Firefox móvil y el enlace directo al visor. Una coincidencia de ID no garantiza que sea el mismo proyecto. Usar siempre el JSON de la misma revisión.

Para desarrollo, generar el panel mediante python3 direct/acabados_panel.py RUTA/modelo.json en una nueva carpeta. Aplicar la selección con Blender en segundo plano usando el archivo coordinacion.blend generado por coord48.py, con autoejecución deshabilitada y el script direct/acabados_blender.py seguido de -- y la ruta de acabados.json. La salida va en un directorio nuevo junto al JSON. No requiere instalar complementos.