"""Blender background adapter; imports only CAD-produced mesh data."""
import os,json,csv,math,hashlib,re
from pathlib import Path
import bpy
out=Path(os.environ["ECO_FACTORY_OUT"])
cad_bytes=(out/"cad_meshes.json").read_bytes()
data=json.loads(cad_bytes)
cad_digest=hashlib.sha256(cad_bytes).hexdigest()
if data["units"]!="mm" or data["fixture"] not in ("synthetic_not_for_construction","explicit_schedule_unverified"):
    raise ValueError("Unexpected fixture")
for name in ("demo.blend","demo.glb","visual_m.tsv"):
    if (out/name).exists():raise FileExistsError(name)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system="METRIC"
scene.unit_settings.scale_length=1
seen=set()
palette={"structure":(0.45,0.48,0.52,1),"cold_water":(0.035,0.25,0.8,1),"hot_water":(0.9,0.25,0.06,1),"sanitary":(0.32,0.18,0.08,1),"stormwater":(0.12,0.45,0.6,1),"electric":(0.85,0.65,0.03,1),"electric_conduit":(0.8,0.65,0.08,1),"electric_conductor":(0.55,0.24,0.06,1),"fire_water":(0.8,0.035,0.04,1),"fire_alarm":(0.7,0.12,0.3,1),"ventilation":(0.12,0.55,0.45,1),"smoke_extract":(0.45,0.5,0.55,1),"data":(0.45,0.15,0.7,1),"gas":(0.8,0.45,0.04,1),"grounding":(0.12,0.5,0.12,1),"irrigation":(0.25,0.6,0.2,1),"emergency_lighting":(0.95,0.5,0.08,1),"sanitary_vent":(0.35,0.28,0.2,1)}
collections={}
with (out/"visual_m.tsv").open("x",encoding="utf8",newline="") as f:
    writer=csv.writer(f,delimiter="\t",lineterminator="\n")
    for item in data["meshes"]:
        ident=item["id"]
        if ident in seen:raise ValueError("Duplicate ID")
        seen.add(ident)
        pts=[tuple(float(x)/1000 for x in v) for v in item["vertices_mm"]]
        if not pts or any(not math.isfinite(x) for v in pts for x in v):raise ValueError("Invalid vertex")
        mesh=bpy.data.meshes.new(ident)
        mesh.from_pydata(pts,[],item["faces"])
        if mesh.validate():raise ValueError("Invalid mesh topology")
        mesh.update()
        obj=bpy.data.objects.new(ident,mesh)
        system=item.get("system","architecture")
        if system!="architecture" and system not in palette: raise ValueError("Unknown discipline")
        if system not in collections:
            collections[system]=bpy.data.collections.new("Eco_"+system)
            scene.collection.children.link(collections[system])
        collections[system].objects.link(obj)
        obj["eco_cad_id"]=ident
        obj["eco_cad_revision"]=cad_digest
        obj["eco_system"]=system
        obj["eco_geometry_role"]=item.get("component_role","architectural_solid" if system=="architecture" else "route_envelope")
        if item.get("level_id") is not None:
            obj["eco_level_id"]=item["level_id"]
            obj["eco_level_elevation_m"]=float(item["level_elevation_mm"])/1000
        mat=bpy.data.materials.new(ident+"_finish")
        mat.use_nodes=True
        bsdf=mat.node_tree.nodes.get("Principled BSDF")
        color=(0.32,0.24,0.16,1) if ident=="Floor" else (0.78,0.75,0.69,1)
        bsdf.inputs["Base Color"].default_value=palette.get(system,color)
        bsdf.inputs["Roughness"].default_value=0.65
        if item.get("component_role")=="glass_panel":
            bsdf.inputs["Base Color"].default_value=(0.75,0.9,0.95,1)
            bsdf.inputs["Roughness"].default_value=0.08
            bsdf.inputs["Transmission Weight"].default_value=1.0
            bsdf.inputs["IOR"].default_value=1.45
        if item.get("component_role") in ("upvc_sheet","upvc_ridge","upvc_flashing","upvc_hip","upvc_valley","upvc_gutter","upvc_gutter_cap","upvc_gutter_outlet","rainwater_downpipe","rainwater_elbow","rainwater_coupling","rainwater_reducer"):
            bsdf.inputs["Base Color"].default_value=(0.83,0.85,0.82,1)
            bsdf.inputs["Roughness"].default_value=0.38
        if item.get("component_role") in ("upvc_screw","upvc_nut"):
            bsdf.inputs["Base Color"].default_value=(0.52,0.55,0.58,1)
            bsdf.inputs["Metallic"].default_value=0.8
        elif item.get("component_role")=="upvc_seal":
            bsdf.inputs["Base Color"].default_value=(0.035,0.035,0.035,1)
        elif item.get("component_role")=="upvc_cap":
            bsdf.inputs["Base Color"].default_value=(0.83,0.85,0.82,1)
        if item.get("component_role")=="rainwater_bracket":
            bsdf.inputs["Base Color"].default_value=(0.45,0.48,0.52,1)
            bsdf.inputs["Metallic"].default_value=0.8
        if item.get("finish_srgb") is not None:
            value=item["finish_srgb"]
            if not re.fullmatch(r"[0-9A-Fa-f]{6}",value):raise ValueError("Invalid CAD finish color")
            def linear(c):
                return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
            rgba=tuple(linear(int(value[i:i+2],16)/255) for i in (0,2,4))+(1.0,)
            bsdf.inputs["Base Color"].default_value=rgba
            mat.diffuse_color=rgba
            obj["eco_finish_srgb"]=value.upper()
        obj.data.materials.append(mat)
        bpy.context.view_layer.update()
        coords=[obj.matrix_world@v.co for v in mesh.vertices]
        writer.writerow([ident,*[min(p[i] for p in coords) for i in range(3)],*[max(p[i] for p in coords) for i in range(3)]])
bpy.ops.wm.save_as_mainfile(filepath=str(out/"demo.blend"))
bpy.ops.export_scene.gltf(filepath=str(out/"demo.glb"),export_format="GLB",export_extras=True)
# Bind reports to the actual CAD mesh revision and exported GLB bytes.
def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1048576),b""):h.update(chunk)
    return h.hexdigest()
if digest(out/"cad_meshes.json")!=cad_digest:raise ValueError("CAD revision changed during export")
files=["cad_meshes.json","demo.FCStd","demo.glb","mep_host_clashes.json","mep_clearance.json","grid_references.json","stair_geometry.json","stair_coordination.json","stair_headroom.json","tube_profiles.json","open_profiles.json","tube_bends.json","tube_helices.json","glass_panels.json","anchor_plates.json","fasteners.json","upvc_roofs.json","upvc_fixings.json","upvc_ridges.json","upvc_flashings.json","upvc_gutters.json","rainwater_downpipes.json","rainwater_elbows.json","rainwater_fittings.json"]
for index_name,scope,prefix in (
    ("section_previews.json","preliminary_horizontal_sections","section_preview_"),
    ("vertical_sections.json","preliminary_vertical_sections","vertical_section_"),
):
    section_index=out/index_name
    if not section_index.is_file():
        continue
    index=json.loads(section_index.read_text(encoding="utf8"))
    if index.get("cad_revision")!=cad_digest or index.get("scope")!=scope:
        raise ValueError("Section index revision mismatch")
    sheets=index.get("sheets")
    if not isinstance(sheets,list) or not 1<=len(sheets)<=20:
        raise ValueError("Invalid section index")
    names=set()
    for sheet in sheets:
        name=sheet["file"]
        if not re.fullmatch(re.escape(prefix)+r"[0-9]{2}\.svg",name) or name in names:
            raise ValueError("Invalid section filename")
        names.add(name)
        path=out/name
        if path.is_symlink() or not path.is_file() or digest(path)!=sheet.get("sha256"):
            raise ValueError("Section content mismatch")
    files+=[index_name,*sorted(names)]
elevation_index=out/"elevation_previews.json"
if elevation_index.is_file():
    report=json.loads(elevation_index.read_text(encoding="utf8"))
    if report.get("cad_revision")!=cad_digest or report.get("scope")!="preliminary_orthographic_elevations":
        raise ValueError("Elevation revision mismatch")
    allowed={"elevation_Xminus.svg","elevation_Xplus.svg","elevation_Yminus.svg","elevation_Yplus.svg"}
    for sheet in report["sheets"]:
        name=sheet["file"]
        if name not in allowed or (out/name).is_symlink() or digest(out/name)!=sheet["sha256"]:
            raise ValueError("Elevation content mismatch")
        allowed.remove(name)
        files.append(name)
    if report.get("status")=="generated_unverified" and allowed:
        raise ValueError("Incomplete elevation set")
    files.append("elevation_previews.json")
manifest={name:digest(out/name) for name in files if (out/name).is_file()}
(out/"coordination_snapshot.json").write_text(json.dumps({"schema":1,"sha256":manifest,"engineering_verified":False},indent=2),encoding="utf8")
