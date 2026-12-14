"""Linux panel controls, local consent and an isolated remote inbox."""
import html
import json
import os
import secrets
import subprocess
import time
from functools import lru_cache
from pathlib import Path
from integral_queue_linux import ACTIONS, PROJECT, PROTOCOL, Queue, installation, validate
from integral_runner_linux import catalog, execute


@lru_cache(maxsize=1)
def queue():
    state=Path.home()/'.local/state/ecoblend'
    root=Path(os.environ.get('ECOBLEND_PROJECTS',Path(__file__).resolve().parent.parent/'projects'))
    return Queue(state,root.resolve(),installation(state))


def import_batch(data):
    if set(data)!={'protocol','jobs'} or data['protocol']!=PROTOCOL or not isinstance(data['jobs'],list) or len(data['jobs'])>20:
        raise ValueError('Lote de Linux inválido')
    q=queue()
    jobs=[validate(j,q.device) for j in data['jobs']]
    for j in jobs:
        q.put(j)
    return jobs[-1]['id'] if jobs else None



def project_labels(q):
    """Private display names; never alter project files or revision identifiers."""
    path=q.path.parent/'project-labels-linux.json'
    try:
        if path.is_symlink() or path.stat().st_size>262144:
            return {}
        data=json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data,dict):
            return {}
        return {k:v for k,v in data.items() if PROJECT.fullmatch(k) and isinstance(v,str) and 0<len(v)<=100}
    except (OSError,ValueError,TypeError):
        return {}


def rename_project(q,project,revision,label):
    import fcntl
    import tempfile
    label=label.strip()
    if not 1<=len(label)<=100 or any(ord(ch)<32 or ord(ch)==127 for ch in label):
        raise ValueError('Nombre inválido')
    path=q.path.parent/'project-labels-linux.json'
    with (q.path.parent/'project-labels.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if (project,revision) not in catalog(q.root):
            raise ValueError('La revisión cambió')
        labels=project_labels(q)
        labels[project]=label
        raw=json.dumps(labels,ensure_ascii=False,indent=2)
        if len(raw.encode('utf-8'))>262144:
            raise ValueError('Catálogo de nombres lleno')
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as temp:
            temp.write(raw)
            temp_path=Path(temp.name)
        try:
            os.replace(temp_path,path)
        finally:
            temp_path.unlink(missing_ok=True)


def project_cards(q,sources,labels,hidden):
    from datetime import datetime
    e=html.escape
    cards=[]
    for key,rev in sources:
        folder=q.root/key
        files=[]
        for name in ('demo.blend','demo.glb','demo.FCStd','demo.step','demo.ifc','planta.dxf','render.png','recorrido.html','manifest.json'):
            p=folder/name
            if not p.is_symlink() and p.is_file():
                files.append(name)
        date=datetime.fromtimestamp(int(rev)//1000000000).strftime('%Y-%m-%d %H:%M')
        url='http://127.0.0.1:8788/?job='+key+'&rev='+rev
        cards.append(f"""<article><b>{e(labels.get(key,key))}</b>
        <p><small>{e(key)} · Modificado {date} · Revisión {rev}</small></p>
        <p>Archivos detectados: {e(', '.join(files))}</p>
        <p><a href="{e(url)}" target="ecoblend_gallery" rel="noopener">Abrir modelo 3D</a> · <a href="http://127.0.0.1:8788/renders/{key}?rev={rev}" target="ecoblend_renders" rel="noopener">Renders verificados</a></p>
        <form method="post">{hidden}<input type="hidden" name="source" value="{key}@{rev}">
        <label>Nombre local <input name="label" maxlength="100" required value="{e(labels.get(key,key),quote=True)}"></label>
        <button name="action" value="integral-rename">Guardar nombre</button></form></article>""")
    return '<details><summary>Catálogo de proyectos · '+str(len(sources))+'</summary>'+''.join(cards)+'</details>'


def submit(get):
    q=queue()
    def selected(value):
        project,sep,rev=value.partition('@')
        if not PROJECT.fullmatch(project) or not sep or not rev.isdigit():
            raise ValueError('Seleccione una revisión válida')
        return project,rev
    action=get('action')
    if action=='integral-rename':
        project,rev=selected(get('source'))
        rename_project(q,project,rev,get('label'))
    elif action in ('integral-approve','integral-reject'):
        q.decide(get('id'),get('digest'),action=='integral-approve')
    elif action=='integral-ecoia':
        from prompt_execute import interpret_revision_request, enqueue_integral
        project,rev=selected(get('source'))
        proposal=interpret_revision_request(get('phrase'),project,rev)
        enqueue_integral(q,**proposal)
    elif action=='integral-new':
        op=get('operation')
        job={'protocol':PROTOCOL,'action':op,'id':'local-'+secrets.token_hex(10),'device':q.device}
        job['project'],job['revision']=('catalog','0') if op=='projects' else selected(get('source'))
        if op in ('integral','materials'):
            job['reference'],job['reference_revision']=selected(get('reference'))
        if op=='render':
            job.update(quality=get('quality') or 'preview',camera=get('camera') or 'active',lighting=get('lighting') or 'original')
        if op=='recolor':
            job.update(piece=get('piece'),color=get('color').removeprefix('#'))
        q.put(job)
    elif action in ('integral-grant','integral-revoke'):
        # Existing ECOAGENT grant store, limits, expiry and revocation remain authoritative.
        home=Path.home()
        node=home/'.local/ecoagent-node/bin/node'
        script=home/'ECOAGENT/ECOAGENT-Open-Source-Browser-Automation/connector/ecoblend-live-review-linux.mjs'
        args=['revoke']
        if action=='integral-grant':
            pair=selected(get('source'))
            if pair not in catalog(q.root):
                raise ValueError('Proyecto o revisión inexistente')
            args=['grant',pair[0],pair[1]]
        subprocess.run([str(node),str(script),*args],check=True,capture_output=True,timeout=8)
    else:
        raise ValueError('Acción no reconocida')


def section(hidden):
    q=queue()
    e=html.escape
    sources=catalog(q.root)
    labels=project_labels(q)
    cards=project_cards(q,sources,labels,hidden)
    def select(name):
        return '<select name="'+name+'"><option value="">Elegir proyecto</option>'+''.join(
            f'<option value="{k}@{r}">{e(labels.get(k,k))} · {k} · {r}</option>' for k,r in sources)+'</select>'
    options=''.join(f'<option value="{op}">{label}</option>' for op,label in ACTIONS.items())
    items=[]
    for row in q.rows():
        j=json.loads(row['payload'])
        result=json.loads(row['receipt'] or '{}')
        action=''
        if row['state']=='pending':
            action=f"""<form method="post">{hidden}<input type="hidden" name="id" value="{e(row['id'])}">
            <input type="hidden" name="digest" value="{row['digest']}">
            <button name="action" value="integral-approve">Autorizar una vez</button>
            <button name="action" value="integral-reject">Descartar</button></form>"""
        if result.get('viewer') and PROJECT.fullmatch(result.get('job','')):
            action=f'<a href="{e(result["viewer"])}" target="ecoblend_gallery">Abrir revisión</a>'
        items.append(f"""<article><b>{e(j['action'])} · {e(j['project'])} · {e(row['state'])}</b>
          <pre>{e(json.dumps(j,ensure_ascii=False))}</pre>{action}
          <small>{e(str(result.get('detail','')))}</small>
          <details><summary>Evidencia local</summary><pre>{e(json.dumps(result,ensure_ascii=False,indent=2))}</pre></details></article>""")
    return f"""<section id="integral"><h2>Integral · Linux</h2>
    <p><a href="http://127.0.0.1:8788/compare" target="ecoblend_compare" rel="noopener">EcoRender Compare · comparar revisiones</a></p>
    <p>Equipo <code>{q.device}</code><br>Protocolo <code>{PROTOCOL}</code> · Cola privada</p>
    <details open><summary>ECOIA · instrucciones en español</summary>
    <p>Seleccione una revisión y escriba una sola operación. Se agrega como pendiente; no inicia el motor.</p>
    <form method="post">{hidden}<label>Proyecto {select('source')}</label>
    <p><label>Instrucción <input name="phrase" required maxlength="300" style="width:90%" placeholder="Renderizar fachada en previa"></label></p>
    <button name="action" value="integral-ecoia">Preparar para revisión</button></form>
    <p><small>Ejemplos: auditar geometría, revisar modelo, renderizar jardín en media, exportar GLB, generar recorrido.</small></p>
    </details>
    <form method="post">{hidden}<label>Operación <select name="operation">{options}</select></label>
    <p>Origen {select('source')}</p><p>Referencia de materiales {select('reference')}</p>
    <p>Solo para Render: <label>Calidad <select name="quality"><option value="preview">Previsualización</option><option value="medium">Intermedio</option><option value="final">Final</option></select></label> <label>Cámara <select name="camera"><option value="active">Activa</option><option value="fachada">Fachada</option><option value="jardin">Jardín</option><option value="sala">Sala</option><option value="cocina">Cocina</option><option value="dormitorio">Dormitorio</option><option value="estudio">Estudio</option><option value="bano">Baño</option></select></label></p>
    <p>Iluminación de render <select name="lighting"><option value="original">Original</option><option value="day">Diurna</option><option value="sunset">Atardecer</option><option value="night">Nocturna</option><option value="interior">Interior</option></select></p>
    <label>Acabado por pieza <input name="piece" maxlength="100" placeholder="ID del componente"></label>
    <input type="color" name="color" value="#8aaea2">
    <button name="action" value="integral-new">Agregar para revisión</button></form>
    <details><summary>Permiso local para imágenes</summary>
    <p>Autoriza un proyecto durante 20 minutos, hasta tres capturas. Cambiar el permiso invalida el anterior.</p>
    <form method="post">{hidden}{select('source')}
    <button name="action" value="integral-grant">Autorizar capturas</button>
    <button name="action" value="integral-revoke">Revocar</button></form></details>
    {cards}<h3>Solicitudes y resultados</h3><a href="/#integral">Actualizar estado</a>
    {''.join(items) or '<p>Sin solicitudes.</p>'}</section>"""


def worker(lock,state):
    import fcntl
    q=queue()
    with (q.path.parent/'worker.lock').open('a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        q.recover()
        while True:
            time.sleep(1)
            with lock:
                if state['status']=='Ejecutando' or not q.ready():
                    continue
                state['status']='Ejecutando'
            try:
                q.process(execute)
            finally:
                with lock:
                    state.update(status='Listo',output='Consulte la evidencia en Integral')
