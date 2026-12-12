# EcoBlend Studio Integral Linux — recuperación sin reinstalación

El acceso directo existente ecoblend-integral.desktop sigue apuntando a direct/studio_launcher_integrated_linux.py. No se crea otro icono. Si los tres servicios propios ya están activos, el lanzador comprueba títulos HTTP locales y reabre panel y visor. Si hay servicios parciales o no identificados, no mata procesos ni duplica servidores. El modo --review sigue usando el visor existente cuando los servicios están identificados.

El modo --check-mcp ejecuta la prueba de handshake stdio Linux de ECOAGENT (PR 133, commit f634321), con un hijo temporal. No abre sitios ni inicia túneles. En el ASUS del operador, el 12-12-2026, el usuario mostró 65 herramientas, perfil ecoagent-linux, Linux x64, versión 0.67.0, Chromium; remoteVerified=false. El cliente tunnel-client 0.0.23 está instalado y verificado, pero no vinculado. No se asume que fuera el transporte histórico. La integración original unified.mjs es local; el HTTP 429 de ChatGPT sigue pendiente. No almacenar claves en GitHub, reutilizar identificadores de Windows ni iniciar otro túnel sin configuración autorizada.

Prueba local:
```bash
python3 direct/studio_launcher_integrated_linux.py --check-mcp
python3 -m unittest discover -s direct -p test_integrated_launcher_linux.py
```

Las capturas locales de review_linux.py no equivalen a imágenes recibidas por ChatGPT. Validar recuperación remota por una llamada desde ChatGPT que identifique Linux y por una captura autorizada del modelo real. Mantener separadas las instalaciones Windows y Linux.
