"""Convert a catalog skill and explicit user parameters to an existing typed job.
No external prompt text is executed. Local panel approval remains mandatory.
"""
import argparse
import json
import pathlib
import uuid
from prompt_studio import load_catalog, plan

def prepare(skill_id, request, action, spec, engine=None):
    p=plan(request,load_catalog(),skill_id)
    if action not in ("architecture","roof","polygon_frame"):
        raise ValueError("No executable adapter for this action")
    if not isinstance(spec,dict):
        raise ValueError("Explicit geometry specification required")
    chosen=engine or p["engine"]
    if chosen not in ("blender","freecad","both"):
        raise ValueError("Select an installed CAD engine explicitly")
    if action=="polygon_frame" and chosen!="both":
        raise ValueError("Polygon frame requires both engines")
    job={"id":"prompt-"+uuid.uuid4().hex,"action":action,"engine":chosen,"spec":spec}
    from panel_v0925 import validate
    validate(job)
    return job

def prepare_integral(queue, action, project, revision, *, options=None):
    """Prepare a typed revision job; never infer project, action or consent."""
    from integral_queue_linux import PROTOCOL, validate
    from integral_runner_linux import catalog
    allowed={'audit','inspect','render','materials','recolor','plan','bim','blend','glb','dxf','ifc','step','walk','repair','services','integral'}
    if action not in allowed:
        raise ValueError("Operación Integral no admitida")
    options={} if options is None else options
    if not isinstance(options,dict) or set(options)-{'quality','camera','lighting','reference','reference_revision','piece','color'}:
        raise ValueError("Opciones no admitidas")
    job={'protocol':PROTOCOL,'device':queue.device,'id':'ecoia-'+uuid.uuid4().hex,
         'action':action,'project':project,'revision':revision,**options}
    validate(job,queue.device)
    available=set(catalog(queue.root))
    if (project,revision) not in available:
        raise ValueError("Seleccione un proyecto y revisión vigentes")
    if 'reference' in job and (job['reference'],job['reference_revision']) not in available:
        raise ValueError("Referencia PBR no vigente")
    return job

def enqueue_integral(queue, action, project, revision, *, options=None):
    job=prepare_integral(queue,action,project,revision,options=options)
    state=queue.put(job)
    return {'id':job['id'],'state':state,'execution_authorized':False}

def interpret_revision_request(phrase, project, revision):
    """Conservative Spanish command grammar. No free-form execution or guessed dimensions."""
    import re
    from prompt_studio import normalize
    from integral_queue_linux import PROJECT, REV, RENDER_CAMERAS
    if not isinstance(phrase,str) or not 1<=len(phrase)<=300:
        raise ValueError("Indique una instrucción breve")
    if not isinstance(project,str) or not PROJECT.fullmatch(project) or not isinstance(revision,str) or not REV.fullmatch(revision):
        raise ValueError("Identifique proyecto y revisión")
    text=" ".join(normalize(phrase).strip().rstrip(".").split())
    commands={
        'auditar':'audit','audita':'audit','auditar geometria':'audit',
        'inspeccionar':'inspect','inspecciona':'inspect','revisar modelo':'inspect',
        'generar planta':'plan','generar plano':'plan',
        'exportar blend':'blend','exportar glb':'glb','exportar dxf':'dxf',
        'exportar ifc':'ifc','exportar step':'step','generar recorrido':'walk',
    }
    options={}
    if text in commands:
        action=commands[text]
    else:
        match=re.fullmatch(r'(?:renderizar|renderisar|render|renderiza)(?: (?:la |el )?(activa|fachada|jardin|sala|cocina|dormitorio|estudio|bano))?(?: (?:en )?(previsualizacion|previa|intermedia|media|final))?(?: (?:con luz |con iluminacion )(original|diurna|de dia|atardecer|nocturna|interior))?',text)
        if not match:
            raise ValueError("Instrucción no reconocida o ambigua; use una sola operación")
        camera,quality,lighting=match.groups()
        options={'camera':'active' if camera in (None,'activa') else camera,
                 'quality':{'previsualizacion':'preview','previa':'preview','intermedia':'medium','media':'medium','final':'final',None:'preview'}[quality]}
        if lighting:
            options['lighting']={'original':'original','diurna':'day','de dia':'day','atardecer':'sunset','nocturna':'night','interior':'interior'}[lighting]
        action='render'
    return {'action':action,'project':project,'revision':revision,'options':options}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill",required=True)
    parser.add_argument("--request",required=True)
    parser.add_argument("--action",required=True,choices=["architecture","roof","polygon_frame"])
    parser.add_argument("--engine",choices=["blender","freecad","both"])
    parser.add_argument("--spec",required=True,type=pathlib.Path)
    parser.add_argument("--output",required=True,type=pathlib.Path)
    a=parser.parse_args()
    with a.spec.open(encoding="utf-8") as f:
        spec=json.load(f)
    job=prepare(a.skill,a.request,a.action,spec,a.engine)
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(job,f,ensure_ascii=False,indent=2,allow_nan=False)
    print("Encargo validado; requiere aprobación local:",a.output)
if __name__=="__main__":
    main()
