# EcoBlend + ECOAGENT: cuatro perfiles operativos
Regla del operador, 2026-12-12. Conservar ambos repositorios, no duplicar motores ni sustituir instalaciones funcionales.

| Perfil | Repositorio y rama de referencia | Lanzador / configuración |
|---|---|---|
| ecoblend-windows | creador-3d-online / release/windows-v0925 | direct/studio_launcher_portable_v0925.py; almacenamiento storage_portable_v095.py; ejecutables .exe |
| ecoblend-linux | creador-3d-online / feature/direct-engine | direct/studio_launcher_integrated_linux.py; ~/EcoBlendStudio/creador-3d-online; FreeCAD wrapper Flatpak; 2 hilos y 1024 px iniciales |
| ecoagent-windows | ECOAGENT-Open-Source-Browser-Automation / main | D:\ECOAGENT; PowerShell, Chrome y transporte propio |
| ecoagent-linux | ECOAGENT-Open-Source-Browser-Automation / feature/linux-ecoblend | ~/ECOAGENT/ECOAGENT-Open-Source-Browser-Automation; bash, Chromium, Node portátil y transporte propio |

La rama release/windows-v0925 parte exactamente de 299b1c36125007a46344ab4885032bb863b14158, referencia fijada por direct/stable_release.json. Es una referencia de mantenimiento, no una nueva instalación ni un cambio del canal de actualización del equipo Windows. Mantener intactos stable_release.json, archivos fijados y actualizador Windows hasta una revisión explícita y prueba en Windows. main de EcoBlend sigue siendo el editor web común.

## Compartir / aislar
Compartibles: especificaciones tipadas JSON, formatos GLB/BLEND/STEP con compatibilidad de versión, algoritmos de geometría, QA, procedimientos visuales, documentación, fuentes y licencias. Portar mediante PR y verificar con las versiones reales de cada motor.
Aislados: ejecutables, instaladores, rutas de almacenamiento, perfiles de navegador, recursos GPU/CPU, adaptadores FreeCAD, cachés, proyectos privados, permisos, secretos, sesiones y transporte MCP. No sincronizar estos datos por GitHub.
No cambiar el buzón público job.json para misiones privadas ni asumir que está aislado por sistema. La separación de ramas no separa por sí sola el receptor histórico. Usar autorización local y comprobar destino antes de ejecutar; una futura migración de buzones exige pruebas de compatibilidad con Windows.

## Integración
Cada ECOAGENT puede funcionar por separado de EcoBlend. EcoBlend Linux puede iniciarse sin arrancar ECOAGENT mediante --studio-only; el modo integral reutiliza una instancia existente. No cerrar procesos externos. El lanzador Linux rechaza otros sistemas. El lanzador Windows original no se modifica. ChatGPT dirige mediante operaciones autorizadas; revisión iterativa según ITERATIVE_WORKFLOW.md. La devolución de imágenes de ECOAGENT Linux se incorporó en PR 134, commit 88e9d072e59477769f06b1a23fe7a8e9b69b269f; CI aprobada, instalación y recepción remota pendientes. El error 429 es un bloqueo de transporte independiente. No declarar control remoto sin prueba real de identidad y captura.
