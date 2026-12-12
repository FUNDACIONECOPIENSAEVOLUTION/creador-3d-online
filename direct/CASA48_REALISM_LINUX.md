# Casa 48 — revisión de realismo v1 (Linux)
Fuente: job-studio-uy64pzow, 8×6 m, 146 mallas observadas en revisión previa. La última prueba local del visor generó review-Q1OilV; todavía no se ha recibido esa imagen por MCP. Preservar fuente y adaptadores. La nueva variante añade fachada, cubierta, vidrio, entrada abierta, paisajismo de densidad reducida, materiales procedurales, luces y cuatro vistas de cámara humana. No afirmar hiperrealismo ni circulación sin inspección de renders y prueba de recorrido. La ubicación de las cámaras es una propuesta a validar. No es plano de construcción. Texturas procedurales Cycles requieren horneado para reproducirse en glTF. No se copia inventario de superficies anterior porque cambió la geometría.
```bash
python3 direct/casa48_realism_linux.py job-studio-uy64pzow
python3 direct/ecoia_companion.py architecture-rules
```
Modo preview de CPU, dos hilos. Conserva original, genera nueva carpeta de catálogo, BLEND, GLB, auditoría y cuatro PNG. El render final es opcional (--quality final). Los tests de sintaxis no validan Blender real ni apariencia. Registrar cada revisión y corregir defectos mediante nueva variante; no sobrescribir. ECOIA accede a las reglas JSON de forma explícita; no es entrenamiento de pesos ni aprendizaje autónomo aún.
