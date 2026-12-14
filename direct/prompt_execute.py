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
