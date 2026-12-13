"""One viewer template for the loopback gallery and a network-free portable tour."""
from pathlib import Path
import base64
import html
import json
import re

HERE=Path(__file__).resolve().parent


def page(options,manager,token,standalone=False):
    from integral_queue_linux import installation
    view=(HERE/'integral_gallery_linux.html').read_text()
    script=(HERE/'integral_view_linux.js').read_text()
    view=view.replace('INTEGRAL_MODULE',script).replace('REVIEW_TOKEN',token)
    view=view.replace('LINUX_DEVICE','' if standalone else installation())
    return view.replace('MANAGER',manager).replace('OPTIONS',options)


def portable(out,job,rev,scene):
    vendor=HERE.parent/'vendor/three'
    # Bundle only a known local vendor tree, never download modules during a job.
    if not (vendor/'build/three.module.js').is_file() or not (vendor/'LICENSE').is_file():
        return False
    mods={'three':'build/three.module.js','three/addons/controls/OrbitControls.js':'examples/jsm/controls/OrbitControls.js',
          'three/addons/loaders/GLTFLoader.js':'examples/jsm/loaders/GLTFLoader.js',
          'three/addons/utils/BufferGeometryUtils.js':'examples/jsm/utils/BufferGeometryUtils.js'}
    if (vendor/'build/three.core.js').exists():
        mods['three/core']='build/three.core.js'
    imports={}
    for spec,path in mods.items():
        source=(vendor/path).read_text()
        source=source.replace('../utils/BufferGeometryUtils.js','three/addons/utils/BufferGeometryUtils.js').replace('./three.core.js','three/core')
        imports[spec]='data:text/javascript;base64,'+base64.b64encode(source.encode()).decode()
    opts=f'<option data-rev="{rev}" value="/model/{job}/demo.glb">EcoBlend ({job})</option>'
    body=page(opts,'','',True)
    body=body.replace('href="http://127.0.0.1:8787/"','hidden').replace('href="http://127.0.0.1:8789/"','hidden')
    body=body.replace('<a href="/" style="color:#8ee">Actualizar proyectos</a>','')
    body=body.replace('<p>Vista 3D bajo demanda</p>','<p>Recorrido local · Vista de diseño · Doble clic para seleccionar</p>')
    body=body.replace('<label>Corrección solicitada','<label hidden>Corrección solicitada')
    body=body.replace('<button id="prepare"','<button hidden id="prepare"').replace('<button id="copyReview"','<button hidden id="copyReview"').replace('<button id="sendReview"','<button hidden id="sendReview"')
    body=body.replace('Los cambios se guardan como solicitudes locales. Las capturas requieren autorización.','Los acabados de prueba solo afectan esta vista.')
    body=body.replace('<meta charset="utf-8">',"""<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data: blob:; connect-src blob: data:; style-src 'unsafe-inline'; script-src 'unsafe-inline' data:; form-action 'none'; base-uri 'none'">""")
    cameras=json.dumps(scene.get('cameras',{}),ensure_ascii=True).replace('<',r'\u003c')
    data=base64.b64encode((out/'demo.glb').read_bytes()).decode()
    license=html.escape((vendor/'LICENSE').read_text())
    preface=f'<details><summary>Three.js · Licencia MIT</summary><pre>{license}</pre></details>'
    preface+=f'<script type="application/json" id="tourConfig">{cameras}</script><script type="application/octet-stream" id="embeddedModel">{data}</script>'
    mapping='<script type="importmap">'+json.dumps({'imports':imports})+'</script>'
    body=re.sub('<script type="importmap">.*?</script>',lambda _:preface+mapping,body,count=1)
    (out/'recorrido.html').write_text(body,encoding='utf-8')
    return True
