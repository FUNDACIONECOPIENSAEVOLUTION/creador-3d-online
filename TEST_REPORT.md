# Pascal P1 | Evidencia de desarrollo

- Linux, QT_QPA_PLATFORM=offscreen ECOBLEND_TEST_ENGINES=1 python -m unittest discover -v desde el directorio aislado con test_pascal_bridge.py, test_dwg_solid_pipeline.py y test_dxf_solid_pipeline.py. 34 pruebas, 33 aprobadas, omitida la que requiere LibreDWG. FreeCAD y Blender se ejercitaron en regresiones del flujo CAD.
- El puente comprueba escala, retorno de vértices, elevación, ID, entradas inválidas, integridad y rechazo de sobrescritura. El caso de carpeta DWG simula la conversión externa. La escena y el mapa son privados.
- La primera revisión f97d7b8 pasó la carga de la escena sintética con Pascal Core en Ubuntu en https://github.com/FUNDACIONECOPIENSAEVOLUTION/creador-3d-online/actions/runs/51672371257 . Revisar Actions del último SHA por separado.
- Pendientes el navegador, motores nativos Windows y validación privada. Sin evidencia estructural.
