# Pascal | Exportación experimental de una planta

Desde direct, con ezdxf 1.4.5, ejecutar en almacenamiento privado:

    python pascal_bridge.py plano.dxf seleccion.json revision.json carpeta_nueva

Para DWG pasar en lugar del DXF el directorio de revisión producido por dwg_solid_pipeline.py convert. Revisar la selección según DXF_SOLID_PIPELINE.md. Solo incluir muros. Usar el hash del DXF ya revisado. Ejemplo ficticio de revision.json:

    {"dxf_sha256":"REEMPLAZAR","base_mm":500,"storey_mm":3000,"site_bounds_mm":[0,0,30000,30000],"walls":{"Demo":{"axis_edge":0,"thickness_mm":200}}}

Los límites rectangulares confirmados son xmin,ymin,xmax,ymax en milímetros absolutos del dibujo. No usar si faltan o el predio es irregular. Cada clave de walls corresponde al ID de selección. axis_edge cuenta desde cero en el orden del perfil, sobre el lado largo. La planta tiene una sola base y altura entre pisos explícita. El eje queda centrado. No se interpretan huecos ni uniones. Verificar las cotas después de cargar en el editor.

scene.pascal.json contiene geometría privada en metros. private-map.json conserva procedencia y origen. No publicar ninguno. Para recuperar XY en mm aplicar (1000*x+ox, oy-1000*z). El color de previsualización CAD no se transfiere. El adaptador no cambia el panel ni sincroniza ediciones con CAD.
