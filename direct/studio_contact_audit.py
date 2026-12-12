"""Sample a foot bone marker in an existing trusted Blender scene.
No keyframe edits, automatic contact inference or motion correction.
Run in Blender; report a new JSON file only.
"""
import argparse, json, math, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contact_drift import contact_drift

def sample_contact(armature_name,bone_name,start,end,marker="tail"):
    import bpy
    scene=bpy.context.scene
    if type(start) is not int or type(end) is not int or not scene.frame_start<=start<end<=scene.frame_end or end-start>1000:
        raise ValueError("Contact interval outside timeline or sampling limit")
    if marker not in ("head","tail"):
        raise ValueError("Marker must be head or tail")
    armature=scene.objects.get(armature_name)
    if armature is None or armature.type!="ARMATURE" or bone_name not in armature.pose.bones:
        raise ValueError("Armature or bone unavailable")
    if scene.unit_settings.system=="NONE":
        raise ValueError("Set explicit scene length units before measurement")
    scale=scene.unit_settings.scale_length
    fps=scene.render.fps/scene.render.fps_base
    if not math.isfinite(scale) or scale<=0 or not math.isfinite(fps) or fps<=0:
        raise ValueError("Invalid units or FPS")
    original=(scene.frame_current,scene.frame_subframe)
    rows=[]
    try:
        for frame in range(start,end+1):
            scene.frame_set(frame)
            evaluated=armature.evaluated_get(bpy.context.evaluated_depsgraph_get())
            bone=evaluated.pose.bones[bone_name]
            point=evaluated.matrix_world @ getattr(bone,marker)
            rows.append(((frame-start)/fps,*(float(v)*scale for v in point)))
    finally:
        scene.frame_set(original[0],subframe=original[1])
    return dict(armature=armature_name,bone=bone_name,marker=marker,
                start_frame=start,end_frame=end,fps=fps,units="m",
                assumption="explicit contact interval; bone marker proxy, not sole collision",
                metrics=contact_drift(rows))

def self_test():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.unit_settings.system="METRIC"
    scene.unit_settings.scale_length=1
    scene.frame_end=10
    bpy.ops.object.armature_add()
    arm=bpy.context.object
    bone=arm.pose.bones[0].name
    arm.location=(0,0,0)
    arm.keyframe_insert(data_path="location",frame=1)
    arm.location=(.1,0,0)
    arm.keyframe_insert(data_path="location",frame=10)
    scene.frame_set(4,subframe=.25)
    r=sample_contact(arm.name,bone,1,10)
    assert abs(r["metrics"]["horizontal_peak_m"]-.1)<1e-5
    assert scene.frame_current==4 and abs(scene.frame_subframe-.25)<1e-5
    print("ECOBLEND_CONTACT_QA_OK")

def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    if args==["--self-test"]:
        self_test()
        return
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--armature",required=True)
    p.add_argument("--bone",required=True)
    p.add_argument("--start",type=int,required=True)
    p.add_argument("--end",type=int,required=True)
    p.add_argument("--marker",choices=["head","tail"],default="tail")
    p.add_argument("--report",required=True)
    a=p.parse_args(args)
    result=sample_contact(a.armature,a.bone,a.start,a.end,a.marker)
    with open(a.report,"x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,allow_nan=False)
if __name__=="__main__":
    main()
