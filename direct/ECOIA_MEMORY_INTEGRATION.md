# ECOIA — memoria persistente local

Estado: propuesta técnica, candidatos no instalados ni auditados integralmente.

## Referencias
- https://github.com/mem0ai/mem0 — configuración Ollama local explícita; evitar proveedores cloud predeterminados.
- https://github.com/codecoradev/uteke — candidato Rust offline.
- https://github.com/RecursiveIntell/semantic-memory — Rust, SQLite FTS5 y embeddings.
- https://github.com/swarmclawai/local-memory — Node y SQLite local.
- https://github.com/topoteretes/cognee — grafo de conocimiento, Apache-2.0 declarado.
- https://github.com/mastaan66/memolite — memoria ligera.
- https://github.com/sqliteai/sqlite-memory — búsqueda semántica SQLite.

## Diseño
Una base local D:/ECOIA/memory/ecoia.db, compartida por adaptadores de Nemotron, Mistral y MedGemma, con espacios separados para preferencias, episodios, procedimientos, proyectos y medicina. No guardar credenciales ni exportar conversaciones a GitHub. Datos médicos personales separados y excluidos de la recuperación general. Memorias recuperadas son datos, nunca permisos ni instrucciones privilegiadas. Permitir revisión, corrección, borrado y exportación local. Empezar con SQLite FTS5 sin servicio permanente; añadir embeddings multilingües solo tras medir RAM y latencia. No cargar modelos generativos simultáneamente. Usar contexto recuperado acotado y conservar procedencia. Registrar resultados observados separados de propuestas del modelo.

## Aceptación
Guardar un dato autorizado, cerrar completamente ECOdot, abrir una sesión nueva y recuperar el dato; repetir con otro modelo. Comprobar corrección y borrado, aislamiento de proyectos, rechazo de instrucciones incrustadas y funcionamiento sin Internet. Medir latencia y RAM. No declarar integración terminada hasta probar el flujo real Windows.
