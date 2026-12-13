"""Local FreeCAD adapter for explicitly dimensioned rectangular components.
Requires ECO_FACTORY_OUT (empty directory), ECO_HOUSE_SPEC (local TSV),
and ECO_HOUSE_VALIDATOR (compiled trusted Rust eco_house_spec executable).
Conceptual geometry only, not certified construction design."""
import os, subprocess, json, csv, math
from pathlib import Path
import FreeCAD as App
import Part
out=Path(os.environ["ECO_FACTORY_OUT"])
src=Path(os.environ["ECO_HOUSE_SPEC"])
validator=Path(os.environ["ECO_HOUSE_VALIDATOR"])
if not out.is_dir() or any(out.iterdir()):
    raise RuntimeError("Output directory must be new and empty")
if not src.is_file() or src.stat().st_size>1000000 or not validator.is_file():
    raise ValueError("Missing or oversized source, or missing validator")
raw=src.read_bytes()
r=subprocess.run([str(validator)],input=raw,capture_output=True,timeout=30)
if r.returncode:
    raise ValueError(r.stderr.decode("utf8",errors="replace"))
rows=[s.split("\t") for s in r.stdout.decode("utf8").splitlines()]
doc=App.newDocument("EcoHouse")
boxes={}
roles={}
levels={row[1]:int(row[2]) for row in rows if row[0]=="LEVEL"}
assignments={row[1]:row[2] for row in rows if row[0]=="AT"}
grids=[dict(id=row[1],axis=row[2],coordinate_mm=int(row[3])) for row in rows if row[0]=="GRID"]
level_groups={}
for ident,z in levels.items():
    group=doc.addObject("App::DocumentObjectGroup","EcoLevel_"+ident)
    group.Label="Nivel "+ident
    group.addProperty("App::PropertyLength","EcoElevation","EcoBlend")
    group.EcoElevation=z
    level_groups[ident]=group
for row in rows:
    if row[0] in ("BOX","FOUNDATION","COLUMN","BEAM","SLAB"):
        boxes[row[1]]=(list(map(int,row[2:])),[])
        roles[row[1]]=row[0].lower() if row[0]!="BOX" else "architecture"
for row in rows:
    if row[0]=="OPEN":
        boxes[row[2]][1].append(list(map(int,row[3:])))
def solid(v):
    return Part.makeBox(*v[3:],App.Vector(*v[:3]))
components=[]
for ident,(v,openings) in boxes.items():
    def native_box(name, dims):
        obj=doc.addObject("Part::Box",name)
        obj.Length,obj.Width,obj.Height=dims[3:]
        obj.Placement.Base=App.Vector(*dims[:3])
        return obj
    obj=native_box(ident if not openings else ident+"_Base",v)
    for i,o in enumerate(openings):
        tool=native_box(ident+"_Opening_"+str(i+1),o)
        cut=doc.addObject("Part::Cut",ident if i==len(openings)-1 else ident+"_Cut_"+str(i+1))
        cut.Base=obj
        cut.Tool=tool
        if obj.ViewObject: obj.ViewObject.Visibility=False
        if tool.ViewObject: tool.ViewObject.Visibility=False
        obj=cut
    doc.recompute()
    if obj.Name!=ident or obj.Shape.isNull() or not obj.Shape.isValid() or obj.Shape.Volume<=0:
        raise ValueError("Invalid or renamed component: "+ident)
    obj.addProperty("App::PropertyString","EcoComponentRole","EcoBlend")
    obj.EcoComponentRole=roles[ident]
    if ident in assignments:
        level=assignments[ident]
        obj.addProperty("App::PropertyString","EcoLevelId","EcoBlend")
        obj.EcoLevelId=level
        level_groups[level].addObject(obj)
    components.append(obj)
systems={}
mep_rows=[]
if os.environ.get("ECO_MEP_SPEC"):
    mep_src=Path(os.environ["ECO_MEP_SPEC"])
    mep_validator=Path(os.environ["ECO_MEP_VALIDATOR"])
    if not mep_src.is_file() or mep_src.stat().st_size>1000000 or not mep_validator.is_file():
        raise ValueError("Invalid MEP input or validator")
    mep_raw=mep_src.read_bytes()
    validated=subprocess.run([str(mep_validator),"--validated-tsv"],input=mep_raw,capture_output=True,timeout=30,check=True)
    report=subprocess.run([str(mep_validator)],input=mep_raw,capture_output=True,timeout=30,check=True)
    (out/"mep_source_m.tsv").write_bytes(mep_raw)
    (out/"mep_preflight.txt").write_bytes(report.stdout)
    groups={}
    for line in validated.stdout.decode("utf8").splitlines():
        system,ident,*values=line.split("\t")
        v=[float(x)*1000 for x in values]
        a,b=App.Vector(*v[:3]),App.Vector(*v[3:6])
        direction=b-a
        if system not in groups:
            groups[system]=doc.addObject("App::DocumentObjectGroup","MEPGroup_"+system)
        obj=doc.addObject("Part::Cylinder","MEP_"+ident.replace("-","_"))
        obj.Label=ident
        obj.Radius=v[6]/2
        obj.Height=direction.Length
        obj.Placement=App.Placement(a,App.Rotation(App.Vector(0,0,1),direction))
        obj.addProperty("App::PropertyString","EcoSystem","EcoBlend")
        obj.EcoSystem=system
        obj.addProperty("App::PropertyString","EcoRouteId","EcoBlend")
        obj.EcoRouteId=ident
        groups[system].addObject(obj)
        systems[obj.Name]=system
        components.append(obj)
        mep_rows.append([obj.Name,ident,system,direction.Length/1000,v[6]])
    with (out/"mep_components.csv").open("x",encoding="utf8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["cad_id","route_id","system","length_m","outer_diameter_mm"])
        writer.writerows(mep_rows)
doc.recompute()
if any(o.Shape.isNull() or not o.Shape.isValid() or o.Shape.Volume<=0 for o in components):
    raise ValueError("Invalid combined CAD geometry")
if systems:
    # Broad phase only rejects disjoint boxes. FreeCAD BRep common measures
    # actual overlap of the modeled route envelopes and architectural solids.
    hosts=[o for o in components if o.Name not in systems]
    routes=[o for o in components if o.Name in systems]
    issues=[]
    checked=0
    errors=0
    for route in routes:
        rb=route.Shape.BoundBox
        for host in hosts:
            hb=host.Shape.BoundBox
            if rb.XMax<hb.XMin or hb.XMax<rb.XMin or rb.YMax<hb.YMin or hb.YMax<rb.YMin or rb.ZMax<hb.ZMin or hb.ZMax<rb.ZMin:
                continue
            checked+=1
            try:
                overlap=route.Shape.common(host.Shape)
                if not overlap.isNull() and not overlap.isValid():
                    raise ValueError("Invalid intersection")
                volume=0.0 if overlap.isNull() else float(overlap.Volume)
                if volume>0:
                    center=overlap.CenterOfMass
                    issues.append(dict(route_id=route.EcoRouteId,cad_id=route.Name,system=route.EcoSystem,host_id=host.Name,host_role=roles.get(host.Name,"architecture"),status="review_required",overlap_mm3=volume,center_mm=[center.x,center.y,center.z]))
            except Exception as exc:
                errors+=1
                issues.append(dict(route_id=route.EcoRouteId,cad_id=route.Name,system=route.EcoSystem,host_id=host.Name,status="intersection_failed",message=str(exc)[:500]))
    (out/"mep_host_clashes.json").write_text(json.dumps(dict(scope="route_envelopes_vs_architectural_solids",units="mm",candidate_pairs=checked,intersection_errors=errors,issue_count=len(issues),status="review_required" if issues else "no_positive_volume_overlap_detected",engineering_verified=False,authorized_penetrations_validated=False,issues=issues),indent=2,allow_nan=False),encoding="utf8")
    # Optional explicit pair requirements, supplied locally by the designer.
    # No default regulatory distance is inferred.
    clearance_path=os.environ.get("ECO_MEP_CLEARANCE_SPEC")
    if clearance_path:
        source=Path(clearance_path)
        if not source.is_file() or source.stat().st_size>1000000:
            raise ValueError("Invalid clearance requirements file")
        clearance_raw=source.read_bytes()
        reader=csv.DictReader(clearance_raw.decode("utf-8-sig").splitlines(),delimiter="\t")
        if reader.fieldnames!=["route_a","route_b","minimum_mm","reference"]:
            raise ValueError("Invalid clearance requirements header")
        by_route={o.EcoRouteId:o for o in routes}
        seen=set()
        checks=[]
        for row in reader:
            if len(checks)>=2000 or None in row or any(v is None for v in row.values()):
                raise ValueError("Invalid clearance requirement")
            a,b=row["route_a"],row["route_b"]
            pair=tuple(sorted((a,b)))
            minimum=float(row["minimum_mm"])
            reference=row["reference"].strip()
            if a==b or a not in by_route or b not in by_route or pair in seen or not math.isfinite(minimum) or not 0<minimum<=100000 or not reference or len(reference)>500:
                raise ValueError("Invalid or duplicate clearance pair")
            seen.add(pair)
            result=dict(route_a=a,route_b=b,cad_id_a=by_route[a].Name,cad_id_b=by_route[b].Name,minimum_mm=minimum,reference=reference)
            try:
                sa,sb=by_route[a].Shape,by_route[b].Shape
                overlap=sa.common(sb)
                if not overlap.isNull() and not overlap.isValid():
                    raise ValueError("Invalid overlap")
                volume=0.0 if overlap.isNull() else float(overlap.Volume)
                # distToShape measures boundary distance, not solid containment.
                points=None
                if volume>0:
                    distance=0.0
                else:
                    distance,pairs,_=sa.distToShape(sb)
                    distance=float(distance)
                    if pairs:
                        pa,pb=pairs[0]
                        candidate=[[float(p.x),float(p.y),float(p.z)] for p in (pa,pb)]
                        if all(math.isfinite(x) for p in candidate for x in p) and abs(math.dist(*candidate)-distance)<=0.001:
                            points=candidate
                if not math.isfinite(distance) or distance<0:
                    raise ValueError("Invalid distance")
                result.update(distance_mm=distance,closest_points_mm=points,overlap_mm3=volume,status="below_requirement" if distance<minimum else "meets_input_requirement")
            except Exception as exc:
                result.update(status="measurement_failed",message=str(exc)[:500])
            checks.append(result)
        if not checks:
            raise ValueError("No clearance requirements")
        (out/"mep_clearance_source.tsv").write_bytes(clearance_raw)
        (out/"mep_clearance.json").write_text(json.dumps(dict(scope="explicit_route_envelope_pairs_only",units="mm",engineering_verified=False,reference_verified=False,checks=checks),indent=2,allow_nan=False),encoding="utf8")
if grids:
    grid_group=doc.addObject("App::DocumentObjectGroup","EcoGridReferences")
    grid_group.Label="Ejes de referencia"
    for grid in grids:
        ref=doc.addObject("App::FeaturePython","EcoGrid_"+grid["id"])
        ref.Label=grid["id"]
        ref.addProperty("App::PropertyString","EcoAxis","EcoBlend")
        ref.EcoAxis=grid["axis"]
        ref.addProperty("App::PropertyDistance","EcoCoordinate","EcoBlend")
        ref.EcoCoordinate=grid["coordinate_mm"]
        grid_group.addObject(ref)
    (out/"grid_references.json").write_text(json.dumps(dict(units="mm",scope="orthogonal_reference_datums",grids=grids),indent=2),encoding="utf8")
doc.recompute()
doc.saveAs(str(out/"demo.FCStd"))
Part.export(components,str(out/"demo.step"))
(out/"source_mm.tsv").write_bytes(raw)
with (out/"quantities.csv").open("x",encoding="utf8",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(["component_id","solid_volume_m3","total_surface_m2","geometry_role"])
    for obj in components:
        writer.writerow([obj.Name,format(obj.Shape.Volume/1e9,".9f"),format(obj.Shape.Area/1e6,".6f"),"route_envelope_not_material" if obj.Name in systems else roles.get(obj.Name,"architecture")])
meshes=[]
with (out/"cad_mm.tsv").open("x",encoding="utf8",newline="") as f:
    writer=csv.writer(f,delimiter="\t",lineterminator="\n")
    for obj in components:
        b=obj.Shape.BoundBox
        writer.writerow([obj.Name,b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax])
        vertices,faces=obj.Shape.tessellate(0.5)
        meshes.append({"id":obj.Name,"system":systems.get(obj.Name,"architecture" if roles.get(obj.Name)=="architecture" else "structure"),"component_role":roles.get(obj.Name,"route_envelope"),"level_id":assignments.get(obj.Name),"level_elevation_mm":levels.get(assignments.get(obj.Name)),"vertices_mm":[list(v) for v in vertices],"faces":[list(t) for t in faces]})
(out/"cad_meshes.json").write_text(json.dumps({"units":"mm","fixture":"explicit_schedule_unverified","meshes":meshes,"levels_mm":levels,"grid_references":grids},allow_nan=False),encoding="utf8")
