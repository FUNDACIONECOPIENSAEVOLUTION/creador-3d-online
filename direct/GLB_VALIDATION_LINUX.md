# Validación de exportaciones GLB — 12 diciembre 2026
Adaptador opcional para KhronosGroup/glTF-Validator, Apache-2.0, npm gltf-validator 2.0.0-dev.3.10. No descarga automática, no envío de modelos, no modificación de originales. Estado: código y prueba de contrato publicados; prueba con paquete real y Casa 48 pendiente.
Fuente: https://github.com/KhronosGroup/glTF-Validator/blob/main/node/README.md
Instalar solo si la revisión de paquete y licencia es satisfactoria, en entorno separado:
```bash
npm install --prefix "$HOME/.local/share/ecoblend/gltf-validator" --ignore-scripts --save-exact gltf-validator@2.0.0-dev.3.10
node --test direct/studio_glb_validate.test.mjs
node direct/studio_glb_validate.mjs projects/job-studio-uy64pzow/demo.glb projects/job-studio-uy64pzow/gltf-validation.json
```
Ajustar ruta al directorio real del proyecto según catálogo, sin regenerar Casa 48. Reporte nuevo, no se sobrescribe. Usar --validate-glb en studio_render_linux.py cuando corresponda a una nueva exportación. Errores bloquean el paso de revisión de esa ejecución opcional, conservando archivos; warnings se registran. No certifica anatomía, realismo, precisión CAD o calidad visual. No cambia el catálogo ni la publicación de modelos. La prueba de contrato usa un sustituto de la API, no valida glTF real. 
