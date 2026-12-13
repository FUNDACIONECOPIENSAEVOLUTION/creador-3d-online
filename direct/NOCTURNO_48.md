# EcoBlend · Casa 48 · bitácora del 13 de diciembre de 2026

[Ver la planta](ejemplos/casa48/planta.svg) · [Modelo de intercambio](ejemplos/casa48/modelo.json) · [DXF en metros](ejemplos/casa48/modelo.dxf)

## Punto de partida verificado

Se reutilizan house_access_linux y architecture_plus_v092. La propuesta conserva 8 × 6 m y dos ventanales adicionales de la variante de jardín. El baño toma 4,37 m² del antiguo estudio y accede desde este. Evaluar privacidad y accesibilidad antes de aprobar la distribución. Las redes son trazos de coordinación. El eje eléctrico representa iluminación, sin circuitos de potencia. No hay cálculos hidráulicos, pendientes, ventilación sanitaria, protecciones eléctricas, estructura ni autorización constructiva.

| Pieza | Resultado en pruebas web |
|---|---|
| [Entrada](coord48_voz.py) | Transcripción de patrón cerrado probada. WAV necesita Vosk español ya instalado, sin prueba acústica. |
| [Planta](coord48.py) | Una frase de ejemplo o JSON de EcoBlend en metros. Rechaza texto no reconocido. Solo la plantilla conocida genera redes. |
| [DXF](coord48_dxf.py) | ezdxf existente. R2010, seis capas propias y dos cotas generales. Auditoría y relectura correctas. |
| [Modelo 3D](coord48_blender.py) | Blender 4.3.2 en entorno de prueba. Se generaron BLEND y GLB de coordinación sin cubierta, 61 mallas, 14 segmentos y cinco grupos. Ocultar Pisos para revisar saneamiento. |
| [Cruces](coord48.rs) | Comparación opcional con Python en milímetros para tramos ortogonales. Compilador ausente en esta sesión. Rust pendiente. El indexador Rust probado anteriormente es otro módulo. |
| [Pruebas](test_coord48.py) | Tres pruebas satisfactorias. Unidades, ida y vuelta, frases incompatibles y cruce sintético a distintas alturas. |

## Reproducción para desarrollo

Desde la raíz en una carpeta de trabajo de prueba. No ejecutar instaladores. Los comandos escriben resultados independientes.

```sh
python3 direct/test_coord48.py
python3 direct/coord48.py --texto "Casa de ocho por seis metros con baño" --blender --rust
python3 direct/coord48.py --modelo direct/ejemplos/casa48/modelo.json
```

Usar coord48_dxf.py sobre el modelo.json generado en una carpeta nueva. Verificar rust_checked en el informe. El resultado de cero cruces solo considera intersecciones entre ejes de sistemas distintos, sin espesores ni contraste con muros o equipos.

## Integraciones y próximos lotes

1. Dictado. Probar [Vosk](https://github.com/alphacep/vosk-api) con audio autorizado. [llama.cpp](https://github.com/ggml-org/llama.cpp) y Nemotron E4B podrían proponer JSON limitado por esquema. Validar en Python o Rust, nunca ejecutar código de la respuesta. Reutilizar el motor local solo si existe.
2. Planos. [ezdxf](https://github.com/mozman/ezdxf) integrado para exportación. Para importación comprobar unidades, capas y ambigüedades. Evaluar [IfcOpenShell](https://github.com/IfcOpenShell/IfcOpenShell) para IFC. Las guías [Blender Skills](https://github.com/EL4CTEO/blender-skills) son referencia de flujo, no se instalaron. Ver [inventario](INVENTARIO_ECOBLEND_LINUX.md).
3. Instalaciones. Añadir aparatos, puntos de conexión, recorridos verticales y avisos de obstáculos. Comparar Rust con el respaldo Python antes de activarlo. No adoptar la rama principal de [geo](https://github.com/georust/geo) sin comprobar versión mínima frente a Rust 1.75 del ASUS.
4. Imagen. Adaptar mobiliario del estudio al baño y unificar geometría con casa48_luz.py antes de reutilizar sus cámaras y materiales. Los renders anteriores corresponden al diseño sin baño.
5. Visor. Exportar capas conmutables, texturas y colisiones a partir de esa misma revisión. Probar en pantalla pequeña.
6. Cierre. Prueba de punta a punta con artefactos sintéticos y comparación de tiempos. Registrar fallos y pendientes. No publicar material privado ni cambiar equipos locales.

El documento registra trabajo realizado y pendiente. No acredita programación automática.