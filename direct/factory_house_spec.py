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
upvc_colors={row[1]:row[2].upper() for row in rows if row[0]=="UPVCCOLOR"}
finish_colors={}
levels={row[1]:int(row[2]) for row in rows if row[0]=="LEVEL"}
assignments={row[1]:row[2] for row in rows if row[0]=="AT"}
grids=[dict(id=row[1],axis=row[2],coordinate_mm=int(row[3])) for row in rows if row[0]=="GRID"]
cuts={row[1]:int(row[2]) for row in rows if row[0]=="CUT"}
vertical_cuts=[dict(id=row[1],axis=row[2],coordinate_mm=int(row[3])) for row in rows if row[0]=="VCUT"]
level_groups={}
for ident,z in levels.items():
    group=doc.addObject("App::DocumentObjectGroup","EcoLevel_"+ident)
    group.Label="Nivel "+ident
    group.addProperty("App::PropertyLength","EcoElevation","EcoBlend")
    group.EcoElevation=z
    level_groups[ident]=group
for row in rows:
    if row[0] in ("BOX","FOUNDATION","COLUMN","BEAM","SLAB","LANDING"):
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
# Hollow profiles: explicit outer dimensions and wall thickness in mm.
# Rectangular sections use ideal sharp corners until catalog corner radii are supplied.
tube_rows=[]
tube_catalog=None
def load_tube_catalogs():
    import hashlib, re
    base=Path(__file__).resolve().parent
    result={}
    for path in sorted(base.glob("tube_catalog_*.json")):
        if path.is_symlink() or path.stat().st_size>5000000:raise ValueError("Invalid catalog file")
        raw=path.read_bytes()
        catalog=json.loads(raw)
        if catalog.get("schema")!=1 or not isinstance(catalog.get("profiles"),list):raise ValueError("Unsupported catalog schema")
        country=catalog.get("country_code","CO" if path.name=="tube_catalog_co.json" else "")
        if not re.fullmatch(r"[A-Z]{2}",country):raise ValueError("Missing catalog country")
        for key in ("manufacturer","edition","standard","source_url"):
            if not isinstance(catalog.get(key),str) or not catalog[key].strip():raise ValueError("Missing catalog provenance")
        if not catalog["source_url"].startswith("https://"):raise ValueError("Invalid catalog source")
        for item in catalog["profiles"]:
            ident=item["id"]
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}",ident) or ident=="Custom" or ident in result:raise ValueError("Duplicate or invalid catalog ID "+ident)
            vals=[item[k] for k in ("outer_width_mm","outer_height_mm","wall_mm","catalog_kg_m","standard_length_mm")]
            if any(type(v) not in (float,int) or not math.isfinite(v) or v<=0 for v in vals):raise ValueError("Invalid catalog measurements")
            w,h,t,m,length=vals
            if item["shape"] not in ("ROUND","SQUARE","RECT") or 2*t>=min(w,h) or (item["shape"]!="RECT" and w!=h):raise ValueError("Invalid catalog section")
            result[ident]=(item,dict(country_code=country,manufacturer=catalog["manufacturer"],edition=catalog["edition"],standard=catalog["standard"],source_url=catalog["source_url"],catalog_sha256=hashlib.sha256(raw).hexdigest(),original_units=catalog.get("original_units","mm"),source_designation=item.get("source_designation"),document_verified=bool(catalog.get("document_verified",False))))
    return result
downpipe_rows=[]
for row in rows:
    if row[0] not in ("TUBE","DOWNPIPE"):continue
    downpipe=row[0]=="DOWNPIPE"
    role="rainwater_downpipe" if downpipe else "tube_profile"
    ident,kind,material=row[1:4]
    x,y,z,ex,ey,ez,w,h,t=map(float,row[4:13])
    reference=row[13]
    catalog_item=None
    if reference!="Custom":
        if tube_catalog is None:
            tube_catalog=load_tube_catalogs()
        if reference not in tube_catalog:raise ValueError("Unknown tube catalog reference "+reference)
        catalog_item,catalog_meta=tube_catalog[reference]
        if kind!=catalog_item["shape"] or material!=catalog_item["material"] or any(abs(v-catalog_item[k])>1e-6 for v,k in ((w,"outer_width_mm"),(h,"outer_height_mm"),(t,"wall_mm"))):
            raise ValueError("Tube dimensions do not match catalog reference "+reference)
    start=App.Vector(x,y,z)
    direction=App.Vector(ex,ey,ez)-start
    length=direction.Length
    if kind=="ROUND":
        outer=Part.makeCylinder(w/2,length)
        inner=Part.makeCylinder(w/2-t,length+2,App.Vector(0,0,-1))
    else:
        outer=Part.makeBox(w,h,length,App.Vector(-w/2,-h/2,0))
        inner=Part.makeBox(w-2*t,h-2*t,length+2,App.Vector(-w/2+t,-h/2+t,-1))
    shape=outer.cut(inner)
    if shape.isNull() or not shape.isValid() or shape.Volume<=0:raise ValueError("Invalid hollow tube "+ident)
    shape.Placement=App.Placement(start,App.Rotation(App.Vector(0,0,1),direction))
    obj=doc.addObject("Part::Feature",ident)
    obj.Shape=shape
    if obj.Name!=ident:raise ValueError("Renamed tube "+ident)
    for prop,value in (("EcoComponentRole",role),("EcoProfileType",kind),("EcoMaterial",material),("EcoCatalogRef",reference)):
        obj.addProperty("App::PropertyString",prop,"EcoBlend")
        setattr(obj,prop,value)
    for prop,value in (("EcoOuterWidth",w),("EcoOuterHeight",h),("EcoWallThickness",t),("EcoLength",length)):
        obj.addProperty("App::PropertyLength",prop,"EcoBlend")
        setattr(obj,prop,value)
    roles[ident]=role
    if downpipe:
        finish_colors[ident]=upvc_colors.get(ident,"E8E8DF")
        obj.addProperty("App::PropertyString","EcoFinishSRGB","EcoBlend");obj.EcoFinishSRGB=finish_colors[ident]
    if ident in assignments:level_groups[assignments[ident]].addObject(obj)
    components.append(obj)
    if downpipe:
        area=math.pi*(w/2-t)**2 if kind=="ROUND" else (w-2*t)*(h-2*t)
        downpipe_rows.append(dict(id=ident,profile=kind,material=material,start_mm=[x,y,z],end_mm=[ex,ey,ez],outer_width_mm=w,outer_height_mm=h,wall_mm=t,length_mm=length,internal_area_mm2=area,volume_mm3=shape.Volume,color_srgb=finish_colors[ident],hydraulic_verified=False,installation_verified=False))
        continue
    tube_rows.append(dict(id=ident,profile=kind,material=material,catalog_ref=reference,outer_width_mm=w,outer_height_mm=h,wall_mm=t,length_mm=length,volume_mm3=shape.Volume,corner_model="circular" if kind=="ROUND" else "ideal_sharp",catalog_verified=catalog_meta["document_verified"] if catalog_item else False,catalog_match=catalog_item is not None,catalog_provenance=catalog_meta if catalog_item else None,catalog_edition=catalog_meta["edition"] if catalog_item else None,catalog_source=catalog_meta["source_url"] if catalog_item else None,catalog_kg_m=catalog_item["catalog_kg_m"] if catalog_item else None,catalog_mass_kg=catalog_item["catalog_kg_m"]*length/1000 if catalog_item else None,stock_verified=False))
if tube_rows:
    (out/"tube_profiles.json").write_text(json.dumps(dict(scope="explicit_hollow_profile_geometry",engineering_verified=False,profiles=tube_rows),indent=2,allow_nan=False),encoding="utf8")
if downpipe_rows:
    (out/"rainwater_downpipes.json").write_text(json.dumps(dict(scope="explicit_hollow_rainwater_downpipes",engineering_verified=False,pipes=downpipe_rows),indent=2,allow_nan=False),encoding="utf8")
# Rainwater fittings: ideal hollow cylinder/frustum, without sockets or seals.
rain_fitting_rows=[]
for row in rows:
    if row[0]!="RAINFITTING":continue
    ident,kind,material=row[1:4]
    x,y,z,ex,ey,ez,d1,d2,t=map(float,row[4:13])
    start=App.Vector(x,y,z)
    direction=App.Vector(ex,ey,ez)-start
    length=direction.Length
    r1,r2=d1/2,d2/2
    a,b=r1-t,r2-t
    if kind=="COUPLING":
        outer=Part.makeCylinder(r1,length)
        inner=Part.makeCylinder(a,length)
    else:
        outer=Part.makeCone(r1,r2,length)
        inner=Part.makeCone(a,b,length)
    shape=outer.cut(inner)
    expected=math.pi*length*(r1*r1+r1*r2+r2*r2-a*a-a*b-b*b)/3
    if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,expected,rel_tol=1e-7,abs_tol=.01):raise ValueError("Invalid rain fitting "+ident)
    shape.Placement=App.Placement(start,App.Rotation(App.Vector(0,0,1),direction))
    obj=doc.addObject("Part::Feature",ident)
    if obj.Name!=ident:raise ValueError("Rain fitting ID collision")
    obj.Shape=shape
    role="rainwater_coupling" if kind=="COUPLING" else "rainwater_reducer"
    roles[ident]=role
    finish_colors[ident]=upvc_colors.get(ident,"E8E8DF")
    for prop,value in (("EcoComponentRole",role),("EcoMaterial",material),("EcoFinishSRGB",finish_colors[ident])):
        obj.addProperty("App::PropertyString",prop,"EcoBlend");setattr(obj,prop,value)
    if ident in assignments:level_groups[assignments[ident]].addObject(obj)
    components.append(obj)
    rain_fitting_rows.append(dict(id=ident,kind=kind,material=material,ports_mm=[[x,y,z],[ex,ey,ez]],outer_diameters_mm=[d1,d2],inner_diameters_mm=[d1-2*t,d2-2*t],length_mm=length,radial_wall_mm=t,volume_mm3=shape.Volume,color_srgb=finish_colors[ident],installation_verified=False,hydraulic_verified=False))
if rain_fitting_rows:
    (out/"rainwater_fittings.json").write_text(json.dumps(dict(scope="ideal_coaxial_rainwater_fittings",engineering_verified=False,fittings=rain_fitting_rows),indent=2,allow_nan=False),encoding="utf8")
# Planar round tube bends: exact toroidal wall, no forming deformation.
bend_rows=[]
rain_elbow_rows=[]
for row in rows:
    if row[0] not in ("BENDTUBE","RAINELBOW"):continue
    elbow=row[0]=="RAINELBOW"
    role="rainwater_elbow" if elbow else "tube_bend"
    ident,material=row[1:3]
    x,y,z,radius,diameter,wall,start,sweep=map(float,row[3:11])
    reference=row[11]
    catalog_item=None
    catalog_meta=None
    if reference!="Custom":
        if tube_catalog is None:tube_catalog=load_tube_catalogs()
        if reference not in tube_catalog:raise ValueError("Unknown tube catalog reference "+reference)
        catalog_item,catalog_meta=tube_catalog[reference]
        if catalog_item["shape"]!="ROUND" or material!=catalog_item["material"] or abs(diameter-catalog_item["outer_width_mm"])>1e-6 or abs(wall-catalog_item["wall_mm"])>1e-6:raise ValueError("Bend stock dimensions do not match reference")
    origin=App.Vector(x,y,z)
    axis=App.Vector(0,0,1)
    outer=Part.makeTorus(radius,diameter/2,origin,axis,-180,180,abs(sweep))
    inner=Part.makeTorus(radius,diameter/2-wall,origin,axis,-180,180,abs(sweep))
    shape=outer.cut(inner)
    shape.rotate(origin,axis,start+min(0,sweep))
    length=radius*abs(math.radians(sweep))
    expected=math.pi*((diameter/2)**2-(diameter/2-wall)**2)*length
    if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,expected,rel_tol=1e-6,abs_tol=.01):raise ValueError("Invalid hollow bend "+ident)
    if elbow:
        az,tilt=map(float,row[12:14])
        # Rotate about circle center: local X tilt, then global Z azimuth.
        rotation=App.Rotation(App.Vector(0,0,1),az).multiply(App.Rotation(App.Vector(1,0,0),tilt))
        shape.rotate(origin,rotation.Axis,rotation.Angle*180/math.pi)
    obj=doc.addObject("Part::Feature",ident)
    obj.Shape=shape
    if obj.Name!=ident:raise ValueError("Renamed bend "+ident)
    for prop,value in (("EcoComponentRole",role),("EcoMaterial",material),("EcoCatalogRef",reference)):
        obj.addProperty("App::PropertyString",prop,"EcoBlend")
        setattr(obj,prop,value)
    for prop,value in (("EcoBendRadius",radius),("EcoOuterDiameter",diameter),("EcoWallThickness",wall),("EcoCenterlineLength",length)):
        obj.addProperty("App::PropertyLength",prop,"EcoBlend")
        setattr(obj,prop,value)
    for prop,value in (("EcoStartDegrees",start),("EcoSweepDegrees",sweep)):
        obj.addProperty("App::PropertyFloat",prop,"EcoBlend")
        setattr(obj,prop,value)
    roles[ident]=role
    if elbow:
        finish_colors[ident]=upvc_colors.get(ident,"E8E8DF")
        obj.addProperty("App::PropertyString","EcoFinishSRGB","EcoBlend");obj.EcoFinishSRGB=finish_colors[ident]
    if ident in assignments:level_groups[assignments[ident]].addObject(obj)
    components.append(obj)
    if elbow:
        def port(angle):
            a=math.radians(angle)
            p=origin+rotation.multVec(App.Vector(radius*math.cos(a),radius*math.sin(a),0))
            return [p.x,p.y,p.z]
        rain_elbow_rows.append(dict(id=ident,material=material,center_mm=[x,y,z],center_radius_mm=radius,outer_diameter_mm=diameter,wall_mm=wall,start_deg=start,sweep_deg=sweep,azimuth_deg=az,tilt_deg=tilt,ports_mm=[port(start),port(start+sweep)],centerline_length_mm=length,volume_mm3=shape.Volume,color_srgb=finish_colors[ident],hydraulic_verified=False,installation_verified=False))
        continue
    bend_rows.append(dict(id=ident,material=material,catalog_ref=reference,catalog_provenance=catalog_meta,center_mm=[x,y,z],center_radius_mm=radius,outer_diameter_mm=diameter,wall_mm=wall,start_deg=start,sweep_deg=sweep,centerline_length_mm=length,volume_mm3=shape.Volume,forming_verified=False))
if bend_rows:
    (out/"tube_bends.json").write_text(json.dumps(dict(scope="ideal_planar_round_tube_bends",engineering_verified=False,profiles=bend_rows),indent=2,allow_nan=False),encoding="utf8")
if rain_elbow_rows:
    (out/"rainwater_elbows.json").write_text(json.dumps(dict(scope="ideal_oriented_rainwater_elbows",engineering_verified=False,elbows=rain_elbow_rows),indent=2,allow_nan=False),encoding="utf8")
# Helical hollow tube using native helix and circular normal-section sweeps.
helix_rows=[]
for row in rows:
    if row[0]!="HELIXTUBE":continue
    ident,material=row[1:3]
    x,y,z,radius,diameter,wall,start,sweep,rise=map(float,row[3:12])
    reference=row[12]
    catalog_meta=None
    if reference!="Custom":
        if tube_catalog is None:tube_catalog=load_tube_catalogs()
        if reference not in tube_catalog:raise ValueError("Unknown helix stock reference")
        item,catalog_meta=tube_catalog[reference]
        if item["shape"]!="ROUND" or item["material"]!=material or abs(item["outer_width_mm"]-diameter)>1e-6 or abs(item["wall_mm"]-wall)>1e-6:raise ValueError("Helix stock mismatch")
    pitch=rise*360/abs(sweep)
    path=Part.makeHelix(pitch,rise,radius,0,sweep<0)
    edge=path.Edges[0]
    point=edge.valueAt(edge.FirstParameter)
    tangent=edge.tangentAt(edge.FirstParameter)
    def sweep_circle(rad):
        section=Part.Wire([Part.makeCircle(rad,point,tangent)])
        return path.makePipeShell([section],True,True)
    shape=sweep_circle(diameter/2).cut(sweep_circle(diameter/2-wall))
    length=math.hypot(radius*math.radians(sweep),rise)
    expected=math.pi*wall*(diameter-wall)*length
    if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,expected,rel_tol=.002,abs_tol=.01):raise ValueError("Invalid helical tube "+ident)
    shape.rotate(App.Vector(0,0,0),App.Vector(0,0,1),start)
    shape.translate(App.Vector(x,y,z))
    obj=doc.addObject("Part::Feature",ident)
    obj.Shape=shape
    if obj.Name!=ident:raise ValueError("Renamed helix "+ident)
    for prop,value in (("EcoComponentRole","tube_helix"),("EcoMaterial",material),("EcoCatalogRef",reference)):
        obj.addProperty("App::PropertyString",prop,"EcoBlend");setattr(obj,prop,value)
    for prop,value in (("EcoBendRadius",radius),("EcoOuterDiameter",diameter),("EcoWallThickness",wall),("EcoRise",rise),("EcoPitch",pitch),("EcoCenterlineLength",length)):
        obj.addProperty("App::PropertyLength",prop,"EcoBlend");setattr(obj,prop,value)
    for prop,value in (("EcoStartDegrees",start),("EcoSweepDegrees",sweep)):
        obj.addProperty("App::PropertyFloat",prop,"EcoBlend");setattr(obj,prop,value)
    roles[ident]="tube_helix"
    if ident in assignments:level_groups[assignments[ident]].addObject(obj)
    components.append(obj)
    helix_rows.append(dict(id=ident,material=material,catalog_ref=reference,catalog_provenance=catalog_meta,center_mm=[x,y,z],center_radius_mm=radius,outer_diameter_mm=diameter,wall_mm=wall,start_deg=start,sweep_deg=sweep,rise_mm=rise,pitch_mm=pitch,centerline_length_mm=length,volume_mm3=shape.Volume,forming_verified=False))
if helix_rows:
    (out/"tube_helices.json").write_text(json.dumps(dict(scope="ideal_round_helical_tubes",engineering_verified=False,profiles=helix_rows),indent=2,allow_nan=False),encoding="utf8")
# Flat glass panels: vertical parallelogram extruded normal to its plane.
glass_rows=[]
for row in rows:
    if row[0]!="GLASSPANEL":continue
    ident=row[1]
    x,y,z,ex,ey,ez,height,thick=map(float,row[2:10])
    span=math.hypot(ex-x,ey-y)
    normal=App.Vector(-(ey-y)/span,(ex-x)/span,0)
    shift=normal*(-thick/2)
    a=App.Vector(x,y,z)+shift
    b=App.Vector(ex,ey,ez)+shift
    up=App.Vector(0,0,height)
    face=Part.Face(Part.makePolygon([a,b,b+up,a+up,a]))
    shape=face.extrude(normal*thick)
    area=span*height
    if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,area*thick,rel_tol=1e-7,abs_tol=.01):raise ValueError("Invalid glass panel "+ident)
    obj=doc.addObject("Part::Feature",ident)
    obj.Shape=shape
    if obj.Name!=ident:raise ValueError("Renamed glass panel "+ident)
    obj.addProperty("App::PropertyString","EcoComponentRole","EcoBlend")
    obj.EcoComponentRole="glass_panel"
    for prop,value in (("EcoGlassThickness",thick),("EcoPanelHeight",height),("EcoHorizontalSpan",span)):
        obj.addProperty("App::PropertyLength",prop,"EcoBlend")
        setattr(obj,prop,value)
    roles[ident]="glass_panel"
    if ident in assignments:level_groups[assignments[ident]].addObject(obj)
    components.append(obj)
    glass_rows.append(dict(id=ident,horizontal_span_mm=span,vertical_height_mm=height,thickness_mm=thick,area_mm2=area,volume_mm3=shape.Volume,glass_grade_verified=False))
if glass_rows:
    (out/"glass_panels.json").write_text(json.dumps(dict(scope="ideal_flat_glass_geometry",engineering_verified=False,panels=glass_rows),indent=2,allow_nan=False),encoding="utf8")
# Horizontal four-hole anchor plates, geometric study only.
plate_rows=[]
for row in rows:
    if row[0]!="ANCHORPLATE":continue
    ident,material=row[1:3]
    x,y,z,w,h,t,d,px,py,roll=map(float,row[3:13])
    shape=Part.makeBox(w,h,t,App.Vector(-w/2,-h/2,0))
    for hx in (-px/2,px/2):
        for hy in (-py/2,py/2):
            shape=shape.cut(Part.makeCylinder(d/2,t+2,App.Vector(hx,hy,-1)))
    expected=(w*h-math.pi*d*d)*t
    if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,expected,rel_tol=1e-7,abs_tol=.01):raise ValueError("Invalid anchor plate "+ident)
    shape.rotate(App.Vector(0,0,0),App.Vector(0,0,1),roll)
    shape.translate(App.Vector(x,y,z))
    obj=doc.addObject("Part::Feature",ident)
    obj.Shape=shape
    if obj.Name!=ident:raise ValueError("Renamed anchor plate "+ident)
    for prop,value in (("EcoComponentRole","anchor_plate"),("EcoMaterial",material)):
        obj.addProperty("App::PropertyString",prop,"EcoBlend");setattr(obj,prop,value)
    for prop,value in (("EcoWidth",w),("EcoDepth",h),("EcoThickness",t),("EcoHoleDiameter",d),("EcoHolePitchX",px),("EcoHolePitchY",py)):
        obj.addProperty("App::PropertyLength",prop,"EcoBlend");setattr(obj,prop,value)
    obj.addProperty("App::PropertyFloat","EcoRollDegrees","EcoBlend");obj.EcoRollDegrees=roll
    roles[ident]="anchor_plate"
    if ident in assignments:level_groups[assignments[ident]].addObject(obj)
    components.append(obj)
    plate_rows.append(dict(id=ident,material=material,center_bottom_mm=[x,y,z],width_mm=w,depth_mm=h,thickness_mm=t,hole_diameter_mm=d,hole_count=4,pitch_x_mm=px,pitch_y_mm=py,roll_deg=roll,volume_mm3=shape.Volume,connection_verified=False))
if plate_rows:
    (out/"anchor_plates.json").write_text(json.dumps(dict(scope="ideal_four_hole_anchor_plates",engineering_verified=False,plates=plate_rows),indent=2,allow_nan=False),encoding="utf8")
# Simplified fastener solids: no helical threads or certified standard dimensions.
fastener_rows=[]
for row in rows:
    if row[0]!="FASTENER":continue
    ident,kind,material=row[1:4]
    x,y,z,d,length,size,height,roll,bore=map(float,row[4:13])
    def hex_prism(across_flats,h,base_z):
        rad=across_flats/math.sqrt(3)
        points=[App.Vector(rad*math.cos(i*math.pi/3),rad*math.sin(i*math.pi/3),base_z) for i in range(6)]
        return Part.Face(Part.makePolygon(points+[points[0]])).extrude(App.Vector(0,0,h))
    if kind=="BOLT":
        shape=Part.makeCylinder(d/2,length).fuse(hex_prism(size,height,length)).removeSplitter()
        expected=math.pi*d*d*length/4+math.sqrt(3)*size*size*height/2
    else:
        blank=hex_prism(size,height,0) if kind=="NUT" else Part.makeCylinder(size/2,height)
        shape=blank.cut(Part.makeCylinder(bore/2,height+2,App.Vector(0,0,-1)))
        expected=((math.sqrt(3)*size*size/2 if kind=="NUT" else math.pi*size*size/4)-math.pi*bore*bore/4)*height
    if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,expected,rel_tol=1e-7,abs_tol=.01):raise ValueError("Invalid fastener "+ident)
    shape.rotate(App.Vector(0,0,0),App.Vector(0,0,1),roll)
    shape.translate(App.Vector(x,y,z))
    obj=doc.addObject("Part::Feature",ident)
    obj.Shape=shape
    if obj.Name!=ident:raise ValueError("Renamed fastener "+ident)
    for prop,value in (("EcoComponentRole","fastener"),("EcoFastenerKind",kind),("EcoMaterial",material)):
        obj.addProperty("App::PropertyString",prop,"EcoBlend");setattr(obj,prop,value)
    for prop,value in (("EcoNominalDiameter",d),("EcoShankLength",length),("EcoOuterSize",size),("EcoHeadHeight",height),("EcoBore",bore)):
        obj.addProperty("App::PropertyLength",prop,"EcoBlend");setattr(obj,prop,value)
    roles[ident]="fastener"
    if ident in assignments:level_groups[assignments[ident]].addObject(obj)
    components.append(obj)
    fastener_rows.append(dict(id=ident,kind=kind,material=material,origin_mm=[x,y,z],diameter_mm=d,shank_length_mm=length,outer_size_mm=size,height_mm=height,bore_mm=bore,roll_deg=roll,volume_mm3=shape.Volume,threads_modeled=False,standard_verified=False))
if fastener_rows:
    (out/"fasteners.json").write_text(json.dumps(dict(scope="simplified_fastener_geometry",engineering_verified=False,components=fastener_rows),indent=2,allow_nan=False),encoding="utf8")
# UPVC fixing kit: visual envelopes, vertical axis, explicit installation location.
# Separate solids preserve material identity; no thread, drilling or sealing simulation.
upvc_fix_rows=[]
for row in rows:
    if row[0]!="UPVCFIX":continue
    ident,kind,material=row[1:4]
    x,y,z,d,l,af,h,wo,wh,co,ch,nh=map(float,row[4:16])
    def hexagon(size,height,base):
        r=size/math.sqrt(3)
        pts=[App.Vector(r*math.cos(i*math.pi/3),r*math.sin(i*math.pi/3),base) for i in range(6)]
        return Part.Face(Part.makePolygon(pts+[pts[0]])).extrude(App.Vector(0,0,height))
    def ring(outer,inner,height,base):
        return Part.makeCylinder(outer/2,height,App.Vector(0,0,base)).cut(Part.makeCylinder(inner/2,height+2,App.Vector(0,0,base-1)))
    # z denotes the underside of the sealing washer. The screw extends down.
    screw=Part.makeCylinder(d/2,l,App.Vector(0,0,wh-l)).fuse(hexagon(af,h,wh)).removeSplitter()
    seal=ring(wo,d,wh,0)
    # Open-bottom protective cap; wall thickness is only a visual approximation.
    cap_wall=min(1.0,(co-max(wo,af*2/math.sqrt(3)))/4,ch/4)
    cap=Part.makeCylinder(co/2,ch+cap_wall,App.Vector(0,0,wh)).cut(Part.makeCylinder(co/2-cap_wall,ch,App.Vector(0,0,wh)))
    parts=[("Screw",screw,"upvc_screw",material),("Seal",seal,"upvc_seal","Elastomer"),("Cap",cap,"upvc_cap","UPVC")]
    if kind=="THROUGH":
        nut=hexagon(af,nh,wh-l).cut(Part.makeCylinder(d/2,nh+2,App.Vector(0,0,wh-l-1)))
        parts.append(("Nut",nut,"upvc_nut",material))
    names=[]
    for suffix,shape,role,mat in parts:
        if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or shape.Volume<=0:raise ValueError("Invalid UPVC fixing component")
        shape.translate(App.Vector(x,y,z))
        name=ident+"_"+suffix
        obj=doc.addObject("Part::Feature",name)
        if obj.Name!=name:raise ValueError("UPVC fixing ID collision")
        obj.Shape=shape
        for prop,value in (("EcoComponentRole",role),("EcoMaterial",mat)):
            obj.addProperty("App::PropertyString",prop,"EcoBlend");setattr(obj,prop,value)
        roles[name]=role
        if role=="upvc_cap":
            finish_colors[name]=upvc_colors.get(ident,"E8E8DF")
            obj.addProperty("App::PropertyString","EcoFinishSRGB","EcoBlend");obj.EcoFinishSRGB=finish_colors[name]
        if ident in assignments:
            assignments[name]=assignments[ident]
            level_groups[assignments[ident]].addObject(obj)
        components.append(obj)
        names.append(name)
    upvc_fix_rows.append(dict(id=ident,kind=kind,origin_mm=[x,y,z],screw_diameter_mm=d,screw_length_mm=l,head_af_mm=af,head_height_mm=h,washer_outer_mm=wo,washer_height_mm=wh,cap_outer_mm=co,cap_height_mm=ch,nut_height_mm=nh,components=names,cap_color_srgb=upvc_colors.get(ident,"E8E8DF"),installation_verified=False))
if upvc_fix_rows:
    (out/"upvc_fixings.json").write_text(json.dumps(dict(scope="visual_roof_fixing_kits",engineering_verified=False,kits=upvc_fix_rows),indent=2,allow_nan=False),encoding="utf8")
# Ridge caps: ideal folded cross section, ridge axis +Y.
ridge_rows=[]
for row in rows:
    if row[0] not in ("UPVCRIDGE","UPVCFOLD"):continue
    ident=row[1]
    if row[0]=="UPVCRIDGE":
        x,y,z,span,length,lap,lr,ld,rr,rd,t=map(float,row[2:13])
        kind="RIDGE";az=90.0;slope=0.0
    else:
        kind=row[2]
        x,y,z,az,slope,span,length,lap,lr,ld,rr,rd,t=map(float,row[3:16])
    sign=1 if kind=="VALLEY" else -1
    # Existing local +Y extrusion; rotate it to requested plan azimuth and pitch.
    rotation=App.Rotation(App.Vector(0,0,1),az-90).multiply(App.Rotation(App.Vector(1,0,0),slope))
    role={"RIDGE":"upvc_ridge","HIP":"upvc_hip","VALLEY":"upvc_valley"}[kind]
    count=1+math.ceil(max(0,span-length)/(length-lap))
    pieces=[]
    for i in range(count):
        start=i*(length-lap)
        cut=min(length,span-start)
        if cut<=0:raise ValueError("Invalid ridge coverage")
        pts=[App.Vector(-lr,0,sign*ld),App.Vector(0,0,0),App.Vector(rr,0,sign*rd)]
        outline=pts+[p+App.Vector(0,0,t) for p in reversed(pts)]
        shape=Part.Face(Part.makePolygon(outline+[outline[0]])).extrude(App.Vector(0,cut,0))
        expected=(lr+rr)*t*cut
        if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,expected,rel_tol=1e-7,abs_tol=.01):raise ValueError("Invalid ridge cap")
        shape.translate(App.Vector(0,start,t*(i%2)))
        shape.Placement=App.Placement(App.Vector(x,y,z),rotation).multiply(shape.Placement)
        name=f"{ident}_R{i:03}"
        obj=doc.addObject("Part::Feature",name)
        if obj.Name!=name:raise ValueError("Ridge ID collision")
        obj.Shape=shape
        obj.addProperty("App::PropertyString","EcoComponentRole","EcoBlend");obj.EcoComponentRole=role
        roles[name]=role
        finish_colors[name]=upvc_colors.get(ident,"E8E8DF")
        obj.addProperty("App::PropertyString","EcoFinishSRGB","EcoBlend");obj.EcoFinishSRGB=finish_colors[name]
        if ident in assignments:
            assignments[name]=assignments[ident]
            level_groups[assignments[ident]].addObject(obj)
        components.append(obj)
        pieces.append(dict(id=name,cut_length_mm=cut,stock_length_mm=length,start_mm=start))
    ridge_rows.append(dict(id=ident,kind=kind,azimuth_deg=az,slope_deg=slope,origin_mm=[x,y,z],span_mm=span,stock_length_mm=length,lap_mm=lap,left_run_mm=lr,left_drop_mm=ld,right_run_mm=rr,right_drop_mm=rd,thickness_mm=t,piece_count=count,purchased_length_mm=count*length,color_srgb=upvc_colors.get(ident,"E8E8DF"),pieces=pieces,installation_verified=False))
if ridge_rows:
    (out/"upvc_ridges.json").write_text(json.dumps(dict(scope="ideal_folded_ridge_caps",engineering_verified=False,ridges=ridge_rows),indent=2,allow_nan=False),encoding="utf8")
# Folded L-section flashing; local X along accessory, Y toward roof.
flashing_rows=[]
for row in rows:
    if row[0]!="UPVCFLASH":continue
    ident,kind=row[1:3]
    x,y,z,az,slope,span,length,lap,w,h,t=map(float,row[3:14])
    count=1+math.ceil(max(0,span-length)/(length-lap))
    rot=App.Rotation(App.Vector(0,0,1),az).multiply(App.Rotation(App.Vector(0,1,0),-slope))
    origin=App.Vector(x,y,z)
    pieces=[]
    for i in range(count):
        start=i*(length-lap)
        cut=min(length,span-start)
        if cut<=0:raise ValueError("Invalid flashing coverage")
        # Two rectangular legs sharing a thickness-square corner.
        floor=Part.makeBox(cut,w,t)
        base=0 if kind=="WALL" else t-h
        lip=Part.makeBox(cut,t,h,App.Vector(0,0,base))
        shape=floor.fuse(lip).removeSplitter()
        expected=cut*t*(w+h-t)
        if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,expected,rel_tol=1e-7,abs_tol=.01):raise ValueError("Invalid UPVC flashing")
        shape.translate(App.Vector(start,0,t*(i%2)))
        shape.Placement=App.Placement(origin,rot).multiply(shape.Placement)
        name=f"{ident}_F{i:03}"
        obj=doc.addObject("Part::Feature",name)
        if obj.Name!=name:raise ValueError("Flashing ID collision")
        obj.Shape=shape
        obj.addProperty("App::PropertyString","EcoComponentRole","EcoBlend");obj.EcoComponentRole="upvc_flashing"
        roles[name]="upvc_flashing"
        finish_colors[name]=upvc_colors.get(ident,"E8E8DF")
        obj.addProperty("App::PropertyString","EcoFinishSRGB","EcoBlend");obj.EcoFinishSRGB=finish_colors[name]
        if ident in assignments:
            assignments[name]=assignments[ident]
            level_groups[assignments[ident]].addObject(obj)
        components.append(obj)
        pieces.append(dict(id=name,start_mm=start,cut_length_mm=cut,stock_length_mm=length))
    flashing_rows.append(dict(id=ident,kind=kind,origin_mm=[x,y,z],azimuth_deg=az,slope_deg=slope,span_mm=span,stock_length_mm=length,lap_mm=lap,flange_mm=w,return_height_mm=h,thickness_mm=t,piece_count=count,purchased_length_mm=count*length,color_srgb=upvc_colors.get(ident,"E8E8DF"),pieces=pieces,installation_verified=False))
if flashing_rows:
    (out/"upvc_flashings.json").write_text(json.dumps(dict(scope="ideal_folded_upvc_flashings",engineering_verified=False,flashings=flashing_rows),indent=2,allow_nan=False),encoding="utf8")
# Open rainwater gutters, ideal cross sections. Local X runs along gutter.
gutter_rows=[]
gutter_caps={(r[1],r[2]):float(r[3]) for r in rows if r[0]=="GUTTERCAP"}
gutter_outlets={}
for r in rows:
    if r[0]=="GUTTEROUTLET":gutter_outlets.setdefault(r[1],[]).append(tuple(map(float,r[2:6])))
for values in gutter_outlets.values():values.sort()
gutter_brackets={}
for r in rows:
    if r[0]=="GUTTERBRACKET":gutter_brackets.setdefault(r[1],[]).append(tuple(map(float,r[2:6])))
for values in gutter_brackets.values():values.sort()
for row in rows:
    if row[0]!="UPVCGUTTER":continue
    ident,kind=row[1:3]
    x,y,z,az,slope,span,length,gap,w,h,t=map(float,row[3:14])
    count=math.ceil((span+gap)/(length+gap))
    rotation=App.Rotation(App.Vector(0,0,1),az).multiply(App.Rotation(App.Vector(0,1,0),-math.degrees(math.atan(slope/100))))
    pieces=[]
    outlets=[]
    for i in range(count):
        start=i*(length+gap)
        cut=min(length,span-start)
        if cut<0.1:raise ValueError("Invalid gutter coverage")
        if kind=="RECT":
            shape=Part.makeBox(cut,w,h,App.Vector(0,-w/2,0)).cut(Part.makeBox(cut+2,w-2*t,h,App.Vector(-1,-w/2+t,t)))
            area=w*h-(w-2*t)*(h-t)
            flow_area=(w-2*t)*(h-t)
        else:
            # Cylindrical shell clipped at the horizontal diameter.
            r=w/2
            axis=App.Vector(1,0,0)
            center=App.Vector(0,0,r)
            shell=Part.makeCylinder(r,cut,center,axis).cut(Part.makeCylinder(r-t,cut+2,App.Vector(-1,0,r),axis))
            shape=shell.common(Part.makeBox(cut,w,r,App.Vector(0,-r,0)))
            area=math.pi*(r*r-(r-t)**2)/2
            flow_area=math.pi*(r-t)**2/2
        if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,area*cut,rel_tol=1e-7,abs_tol=.01):raise ValueError("Invalid gutter solid")
        # Bore through the actual rectangular gutter bottom, not only a visual overlay.
        removed=0.0
        for oi,(station,d,wall,drop) in enumerate(gutter_outlets.get(ident,[])):
            if not start<station<start+cut:continue
            if kind!="RECT":raise ValueError("Outlet requires rectangular gutter")
            bore=d/2-wall
            hole=Part.makeCylinder(bore,t+2,App.Vector(station-start,0,-1))
            shape=shape.cut(hole)
            removed+=math.pi*bore*bore*t
            sleeve=Part.makeCylinder(d/2,drop,App.Vector(station,0,-drop)).cut(Part.makeCylinder(bore,drop+2,App.Vector(station,0,-drop-1)))
            if not sleeve.isValid() or len(sleeve.Solids)!=1:raise ValueError("Invalid outlet sleeve")
            sleeve.Placement=App.Placement(App.Vector(x,y,z),rotation).multiply(sleeve.Placement)
            oname=f"{ident}_Outlet{oi:02}"
            outlet=doc.addObject("Part::Feature",oname)
            if outlet.Name!=oname:raise ValueError("Outlet ID collision")
            outlet.Shape=sleeve
            roles[oname]="upvc_gutter_outlet"
            finish_colors[oname]=upvc_colors.get(ident,"E8E8DF")
            for prop,value in (("EcoComponentRole","upvc_gutter_outlet"),("EcoFinishSRGB",finish_colors[oname])):
                outlet.addProperty("App::PropertyString",prop,"EcoBlend");setattr(outlet,prop,value)
            if ident in assignments:
                assignments[oname]=assignments[ident]
                level_groups[assignments[ident]].addObject(outlet)
            components.append(outlet)
            port=App.Vector(x,y,z)+rotation.multVec(App.Vector(station,0,-drop))
            outlets.append(dict(id=oname,station_mm=station,outer_diameter_mm=d,inner_diameter_mm=2*bore,drop_mm=drop,port_mm=[port.x,port.y,port.z],volume_mm3=sleeve.Volume,installation_verified=False))
        if not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,area*cut-removed,rel_tol=1e-7,abs_tol=.01):raise ValueError("Invalid perforated gutter")
        shape.translate(App.Vector(start,0,0))
        shape.Placement=App.Placement(App.Vector(x,y,z),rotation).multiply(shape.Placement)
        name=f"{ident}_G{i:03}"
        obj=doc.addObject("Part::Feature",name)
        if obj.Name!=name:raise ValueError("Gutter ID collision")
        obj.Shape=shape
        obj.addProperty("App::PropertyString","EcoComponentRole","EcoBlend");obj.EcoComponentRole="upvc_gutter"
        roles[name]="upvc_gutter"
        finish_colors[name]=upvc_colors.get(ident,"E8E8DF")
        obj.addProperty("App::PropertyString","EcoFinishSRGB","EcoBlend");obj.EcoFinishSRGB=finish_colors[name]
        if ident in assignments:
            assignments[name]=assignments[ident]
            level_groups[assignments[ident]].addObject(obj)
        components.append(obj)
        pieces.append(dict(id=name,start_mm=start,cut_length_mm=cut,stock_length_mm=length))
    caps=[]
    for side in ("START","END"):
        if (ident,side) not in gutter_caps:continue
        ct=gutter_caps[(ident,side)]
        if kind=="RECT":
            shape=Part.makeBox(ct,w,h,App.Vector(0,-w/2,0))
            area=w*h
        else:
            r=w/2
            blank=Part.makeCylinder(r,ct,App.Vector(0,0,r),App.Vector(1,0,0))
            shape=blank.common(Part.makeBox(ct,w,r,App.Vector(0,-r,0)))
            area=math.pi*r*r/2
        if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,area*ct,rel_tol=1e-7,abs_tol=.01):raise ValueError("Invalid gutter end cap")
        offset=-ct if side=="START" else span
        shape.translate(App.Vector(offset,0,0))
        shape.Placement=App.Placement(App.Vector(x,y,z),rotation).multiply(shape.Placement)
        name=ident+("_CapStart" if side=="START" else "_CapEnd")
        obj=doc.addObject("Part::Feature",name)
        if obj.Name!=name:raise ValueError("Gutter cap ID collision")
        obj.Shape=shape
        roles[name]="upvc_gutter_cap"
        finish_colors[name]=upvc_colors.get(ident,"E8E8DF")
        for prop,value in (("EcoComponentRole","upvc_gutter_cap"),("EcoFinishSRGB",finish_colors[name])):
            obj.addProperty("App::PropertyString",prop,"EcoBlend");setattr(obj,prop,value)
        if ident in assignments:
            assignments[name]=assignments[ident]
            level_groups[assignments[ident]].addObject(obj)
        components.append(obj)
        caps.append(dict(id=name,side=side,thickness_mm=ct,volume_mm3=shape.Volume,installation_verified=False))
    brackets=[]
    for bi,(station,b,bt,clearance) in enumerate(gutter_brackets.get(ident,[])):
        if kind=="RECT":
            iw=w+2*clearance
            ih=h+clearance
            outer=Part.makeBox(b,iw+2*bt,ih+bt,App.Vector(0,-iw/2-bt,-clearance-bt))
            inner=Part.makeBox(b+2,iw,ih+1,App.Vector(-1,-iw/2,-clearance))
            shape=outer.cut(inner)
            expected=b*((iw+2*bt)*(ih+bt)-iw*ih)
        else:
            r=w/2+clearance
            center=App.Vector(0,0,w/2)
            axis=App.Vector(1,0,0)
            outer=Part.makeCylinder(r+bt,b,center,axis)
            inner=Part.makeCylinder(r,b+2,App.Vector(-1,0,w/2),axis)
            shape=outer.cut(inner).common(Part.makeBox(b,2*(r+bt),r+bt,App.Vector(0,-r-bt,w/2-r-bt)))
            expected=math.pi*((r+bt)**2-r*r)*b/2
        if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,expected,rel_tol=1e-7,abs_tol=.01):raise ValueError("Invalid gutter cradle")
        shape.translate(App.Vector(station-b/2,0,0))
        shape.Placement=App.Placement(App.Vector(x,y,z),rotation).multiply(shape.Placement)
        name=f"{ident}_Bracket{bi:03}"
        obj=doc.addObject("Part::Feature",name)
        if obj.Name!=name:raise ValueError("Gutter bracket ID collision")
        obj.Shape=shape
        roles[name]="rainwater_bracket"
        for prop,value in (("EcoComponentRole","rainwater_bracket"),("EcoMaterial","Steel")):
            obj.addProperty("App::PropertyString",prop,"EcoBlend");setattr(obj,prop,value)
        if ident in assignments:
            assignments[name]=assignments[ident]
            level_groups[assignments[ident]].addObject(obj)
        components.append(obj)
        brackets.append(dict(id=name,station_mm=station,axial_width_mm=b,thickness_mm=bt,clearance_mm=clearance,volume_mm3=shape.Volume,material="Steel",mounting_verified=False))
    gutter_rows.append(dict(id=ident,kind=kind,caps=caps,outlets=outlets,brackets=brackets,origin_mm=[x,y,z],azimuth_deg=az,slope_pct=slope,span_mm=span,stock_length_mm=length,joint_gap_mm=gap,width_mm=w,depth_mm=h,thickness_mm=t,piece_count=count,purchased_length_mm=count*length,geometric_full_section_area_mm2=flow_area,color_srgb=upvc_colors.get(ident,"E8E8DF"),pieces=pieces,hydraulic_verified=False,installation_verified=False))
if gutter_rows:
    (out/"upvc_gutters.json").write_text(json.dumps(dict(scope="ideal_open_rainwater_gutters",engineering_verified=False,gutters=gutter_rows),indent=2,allow_nan=False),encoding="utf8")
# UPVC preliminary sheet layout: one sloping plane, trapezoidal ideal ribs.
roof_rows=[]
for row in rows:
    if row[0]!="UPVCROOF":continue
    ident=row[1]
    x,y,z,run,rise,span,w,l,sl,el,t,min_slope,rh,rp,cw=map(float,row[2:17])
    length=math.hypot(run,rise)
    cols=1+math.ceil(max(0,span-w)/(w-sl))
    courses=1+math.ceil(max(0,length-l)/(l-el))
    # Local X is upslope, Y across the roof; thickness along local Z.
    # Ideal trapezoidal waveform, not a manufacturer's exact mating profile.
    def profile(u):
        phase=(u%rp)/rp
        crest=cw/rp
        if phase<.25:return rh*phase/.25
        if phase<.25+crest:return rh
        if phase<.5+crest:return rh*(.5+crest-phase)/.25
        return 0.0
    rotation=App.Rotation(App.Vector(0,1,0),-math.degrees(math.atan2(rise,run)))
    sheets=[]
    for j in range(cols):
        across=j*(w-sl)
        width=min(w,span-across)
        for i in range(courses):
            along=i*(l-el)
            size=min(l,length-along)
            if min(width,size)<=0:raise ValueError("Invalid sheet coverage")
            breaks={0.0,width}
            for k in range(math.ceil(width/rp)+1):
                for f in (0,.25,.25+cw/rp,.5+cw/rp):
                    u=(k+f)*rp
                    if 0<u<width:breaks.add(u)
            points=[App.Vector(0,u,profile(u)) for u in sorted(breaks)]
            outline=points+[p+App.Vector(0,0,t) for p in reversed(points)]
            shape=Part.Face(Part.makePolygon(outline+[outline[0]])).extrude(App.Vector(size,0,0))
            if not shape.isValid() or len(shape.Solids)!=1:raise ValueError("Invalid UPVC sheet")
            # Offset overlapping sheets visually; physical interlocking not solved.
            shape.translate(App.Vector(along,across,t*((i+j)%2)))
            shape.Placement=App.Placement(App.Vector(x,y,z),rotation).multiply(shape.Placement)
            name=f"{ident}_S{j:03}_{i:03}"
            obj=doc.addObject("Part::Feature",name)
            if obj.Name!=name:raise ValueError("Sheet ID collision "+name)
            obj.Shape=shape
            obj.addProperty("App::PropertyString","EcoComponentRole","EcoBlend");obj.EcoComponentRole="upvc_sheet"
            roles[name]="upvc_sheet"
            finish_colors[name]=upvc_colors.get(ident,"E8E8DF")
            obj.addProperty("App::PropertyString","EcoFinishSRGB","EcoBlend");obj.EcoFinishSRGB=finish_colors[name]
            if ident in assignments:
                level_groups[assignments[ident]].addObject(obj)
                assignments[name]=assignments[ident]
            components.append(obj)
            sheets.append(dict(id=name,cut_width_mm=width,cut_length_mm=size,stock_width_mm=w,stock_length_mm=l))
    roof_rows.append(dict(id=ident,run_mm=run,rise_mm=rise,span_mm=span,slope_pct=100*rise/run,slope_length_mm=length,side_lap_mm=sl,end_lap_mm=el,sheet_count=len(sheets),gross_stock_area_mm2=len(sheets)*w*l,roof_area_mm2=span*length,sheets=sheets,color_srgb=upvc_colors.get(ident,"E8E8DF"),profile_model="ideal_trapezoidal_visual",installation_verified=False))
if roof_rows:
    (out/"upvc_roofs.json").write_text(json.dumps(dict(scope="preliminary_upvc_sheet_layout",engineering_verified=False,roofs=roof_rows),indent=2,allow_nan=False),encoding="utf8")
# Ideal sharp-corner open sections, not certified rolled products.
open_profile_rows=[]
for row in rows:
    if row[0]!="PROFILE":continue
    ident,kind,material=row[1:4]
    x,y,z,ex,ey,ez,w,h,tw,tf,roll=map(float,row[4:15])
    start=App.Vector(x,y,z)
    direction=App.Vector(ex,ey,ez)-start
    length=direction.Length
    # Non-overlapping cross-section rectangles in local XY.
    if kind in ("I","H"):
        rects=[(-w/2,-h/2,w,tf),(-tw/2,-h/2+tf,tw,h-2*tf),(-w/2,h/2-tf,w,tf)]
    elif kind in ("U","C"):
        rects=[(-w/2,-h/2,w,tf),(-w/2,-h/2+tf,tw,h-2*tf),(-w/2,h/2-tf,w,tf)]
    elif kind=="L":
        rects=[(-w/2,-h/2,w,tf),(-w/2,-h/2+tf,tw,h-tf)]
    else:
        rects=[(-w/2,h/2-tf,w,tf),(-tw/2,-h/2,tw,h-tf)]
    solids=[Part.makeBox(dx,dy,length,App.Vector(px,py,0)) for px,py,dx,dy in rects]
    shape=solids[0].multiFuse(solids[1:]).removeSplitter()
    area=sum(dx*dy for px,py,dx,dy in rects)
    if shape.isNull() or not shape.isValid() or len(shape.Solids)!=1 or not math.isclose(shape.Volume,area*length,rel_tol=1e-7,abs_tol=0.01):raise ValueError("Invalid open profile "+ident)
    rotation=App.Rotation(App.Vector(0,0,1),direction).multiply(App.Rotation(App.Vector(0,0,1),roll))
    shape.Placement=App.Placement(start,rotation)
    obj=doc.addObject("Part::Feature",ident)
    obj.Shape=shape
    if obj.Name!=ident:raise ValueError("Renamed profile "+ident)
    for prop,value in (("EcoComponentRole","open_profile"),("EcoProfileType",kind),("EcoMaterial",material)):
        obj.addProperty("App::PropertyString",prop,"EcoBlend")
        setattr(obj,prop,value)
    for prop,value in (("EcoOuterWidth",w),("EcoOuterHeight",h),("EcoWebThickness",tw),("EcoFlangeThickness",tf),("EcoLength",length)):
        obj.addProperty("App::PropertyLength",prop,"EcoBlend")
        setattr(obj,prop,value)
    obj.addProperty("App::PropertyFloat","EcoRollDegrees","EcoBlend")
    obj.EcoRollDegrees=roll
    roles[ident]="open_profile"
    if ident in assignments:level_groups[assignments[ident]].addObject(obj)
    components.append(obj)
    open_profile_rows.append(dict(id=ident,family=kind,material=material,width_mm=w,height_mm=h,web_mm=tw,flange_mm=tf,roll_deg=roll,length_mm=length,section_area_mm2=area,volume_mm3=shape.Volume,corner_model="ideal_sharp",catalog_verified=False))
if open_profile_rows:
    (out/"open_profiles.json").write_text(json.dumps(dict(scope="ideal_open_profile_geometry",engineering_verified=False,profiles=open_profile_rows),indent=2,allow_nan=False),encoding="utf8")
# Straight solid stair envelope from explicitly supplied dimensions.
# This is a geometric study, not a native BIM stair or code-compliant design.
stair_rows=[]
headroom={row[1]:int(row[2]) for row in rows if row[0]=="HEADROOM"}
headroom_boxes=[]
for row in rows:
    if row[0]!="STAIR":continue
    ident=row[1]
    x,y,z=map(int,row[2:5])
    direction=row[5]
    width,tread,rise,count=map(int,row[6:10])
    lower,upper=row[10:12]
    steps=[]
    for i in range(count):
        if direction=="X+":base=App.Vector(x+i*tread,y,z);dx,dy=tread,width
        elif direction=="X-":base=App.Vector(x-(i+1)*tread,y,z);dx,dy=tread,width
        elif direction=="Y+":base=App.Vector(x,y+i*tread,z);dx,dy=width,tread
        else:base=App.Vector(x,y-(i+1)*tread,z);dx,dy=width,tread
        steps.append(Part.makeBox(dx,dy,(i+1)*rise,base))
        if ident in headroom:
            headroom_boxes.append((ident,i+1,Part.makeBox(dx,dy,headroom[ident],App.Vector(base.x,base.y,z+(i+1)*rise))))
    shape=steps[0].multiFuse(steps[1:]).removeSplitter()
    obj=doc.addObject("Part::Feature",ident)
    obj.Shape=shape
    if obj.Name!=ident or shape.isNull() or not shape.isValid() or len(shape.Solids)!=1:raise ValueError("Invalid stair envelope: "+ident)
    obj.addProperty("App::PropertyString","EcoComponentRole","EcoBlend")
    obj.EcoComponentRole="stair_envelope"
    for prop,value in (("EcoLowerLevel",lower),("EcoUpperLevel",upper),("EcoDirection",direction)):
        obj.addProperty("App::PropertyString",prop,"EcoBlend")
        setattr(obj,prop,value)
    for prop,value in (("EcoWidth",width),("EcoTread",tread),("EcoRise",rise)):
        obj.addProperty("App::PropertyLength",prop,"EcoBlend")
        setattr(obj,prop,value)
    obj.addProperty("App::PropertyInteger","EcoStepCount","EcoBlend")
    obj.EcoStepCount=count
    roles[ident]="stair_envelope"
    assignments[ident]=lower
    level_groups[lower].addObject(obj)
    components.append(obj)
    stair_rows.append(dict(id=ident,lower_level=lower,upper_level=upper,width_mm=width,tread_mm=tread,rise_mm=rise,step_count=count,run_mm=tread*count,height_mm=rise*count))
# Curved stair treads: exact cylindrical sector solids, limited to one turn.
# Independent treads preserve open space below; no implied structural support.
for row in rows:
    if row[0]!="CURVEDSTAIR":continue
    ident=row[1]
    x,y,z,inner,outer,start,sweep,rise,count=map(int,row[2:11])
    lower,upper=row[11:13]
    delta=sweep/count
    thickness=rise
    def sector(i,bottom,height):
        origin=App.Vector(x,y,bottom)
        angle=start+i*delta+min(0,delta)
        outer_shape=Part.makeCylinder(outer,height,origin,App.Vector(0,0,1),abs(delta))
        inner_shape=Part.makeCylinder(inner,height,origin,App.Vector(0,0,1),abs(delta))
        result=outer_shape.cut(inner_shape)
        result.rotate(origin,App.Vector(0,0,1),angle)
        if result.isNull() or not result.isValid() or result.Volume<=0:raise ValueError("Invalid curved tread")
        return result
    treads=[]
    for i in range(count):
        top=z+(i+1)*rise
        treads.append(sector(i,top-thickness,thickness))
        if ident in headroom:
            headroom_boxes.append((ident,i+1,sector(i,top,headroom[ident])))
    shape=Part.makeCompound(treads)
    obj=doc.addObject("Part::Feature",ident)
    obj.Shape=shape
    if obj.Name!=ident or not shape.isValid():raise ValueError("Invalid curved stair")
    obj.addProperty("App::PropertyString","EcoComponentRole","EcoBlend")
    obj.EcoComponentRole="stair_envelope"
    for prop,value in (("EcoLowerLevel",lower),("EcoUpperLevel",upper)):
        obj.addProperty("App::PropertyString",prop,"EcoBlend")
        setattr(obj,prop,value)
    for prop,value in (("EcoInnerRadius",inner),("EcoOuterRadius",outer),("EcoRise",rise)):
        obj.addProperty("App::PropertyLength",prop,"EcoBlend")
        setattr(obj,prop,value)
    obj.addProperty("App::PropertyFloat","EcoSweepDegrees","EcoBlend")
    obj.EcoSweepDegrees=sweep
    obj.addProperty("App::PropertyFloat","EcoStartDegrees","EcoBlend")
    obj.EcoStartDegrees=start
    obj.addProperty("App::PropertyInteger","EcoStepCount","EcoBlend")
    obj.EcoStepCount=count
    roles[ident]="stair_envelope"
    assignments[ident]=lower
    level_groups[lower].addObject(obj)
    components.append(obj)
    stair_rows.append(dict(id=ident,kind="curved_sector_treads",lower_level=lower,upper_level=upper,inner_radius_mm=inner,outer_radius_mm=outer,start_deg=start,sweep_deg=sweep,width_mm=outer-inner,rise_mm=rise,step_count=count,height_mm=rise*count,inner_arc_per_tread_mm=inner*abs(math.radians(delta)),outer_arc_per_tread_mm=outer*abs(math.radians(delta)),tread_thickness_mm=thickness))
if stair_rows:
    (out/"stair_geometry.json").write_text(json.dumps(dict(scope="stair_geometry_studies",engineering_verified=False,headroom_verified=False,structural_opening_verified=False,stairs=stair_rows),indent=2),encoding="utf8")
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
if headroom_boxes:
    issues=[]
    checked=0
    failures=0
    for ident,step,probe in headroom_boxes:
        a=probe.BoundBox
        for host in components:
            if host.Name==ident:continue
            b=host.Shape.BoundBox
            if a.XMax<=b.XMin or b.XMax<=a.XMin or a.YMax<=b.YMin or b.YMax<=a.YMin or a.ZMax<=b.ZMin or b.ZMax<=a.ZMin:continue
            checked+=1
            item=dict(stair_id=ident,step=step,host_id=host.Name,required_mm=headroom[ident])
            try:
                common=probe.common(host.Shape)
                if not common.isNull() and not common.isValid():raise ValueError("Invalid intersection")
                volume=0.0 if common.isNull() else float(common.Volume)
                if not math.isfinite(volume) or volume<0:raise ValueError("Invalid volume")
                if volume>0:
                    p=common.CenterOfMass
                    center=[float(p.x),float(p.y),float(p.z)]
                    if not all(math.isfinite(v) for v in center):raise ValueError("Invalid center")
                    issues.append(dict(item,status="required_envelope_obstructed",overlap_mm3=volume,center_mm=center))
            except Exception as exc:
                failures+=1
                issues.append(dict(item,status="intersection_failed",message=str(exc)[:500]))
    (out/"stair_headroom.json").write_text(json.dumps(dict(scope="explicit_vertical_tread_clearance_envelopes",units="mm",engineering_verified=False,reference_verified=False,requirements_mm=headroom,steps_checked=len(headroom_boxes),candidate_pairs=checked,intersection_errors=failures,issue_count=len(issues),status="review_required" if issues else "no_positive_volume_overlap_detected",issues=issues),indent=2,allow_nan=False),encoding="utf8")
if stair_rows:
    # Compare the solid study envelopes against all other modeled components.
    # A positive intersection is a review candidate, not proof of a defect.
    issues=[]
    candidates=0
    failures=0
    seen=set()
    for stair in (o for o in components if roles.get(o.Name)=="stair_envelope"):
        a=stair.Shape.BoundBox
        for host in components:
            if host.Name==stair.Name:continue
            pair=tuple(sorted((stair.Name,host.Name)))
            if pair in seen:continue
            seen.add(pair)
            b=host.Shape.BoundBox
            if a.XMax<=b.XMin or b.XMax<=a.XMin or a.YMax<=b.YMin or b.YMax<=a.YMin or a.ZMax<=b.ZMin or b.ZMax<=a.ZMin:continue
            candidates+=1
            item=dict(stair_id=stair.Name,host_id=host.Name,host_role=roles.get(host.Name,systems.get(host.Name,"unclassified")))
            try:
                common=stair.Shape.common(host.Shape)
                if not common.isNull() and not common.isValid():raise ValueError("Invalid intersection")
                volume=0.0 if common.isNull() else float(common.Volume)
                if not math.isfinite(volume) or volume<0:raise ValueError("Invalid intersection volume")
                if volume>0:
                    p=common.CenterOfMass
                    center=[float(p.x),float(p.y),float(p.z)]
                    if not all(math.isfinite(v) for v in center):raise ValueError("Invalid intersection center")
                    issues.append(dict(item,status="review_required",overlap_mm3=volume,center_mm=center))
            except Exception as exc:
                failures+=1
                issues.append(dict(item,status="intersection_failed",message=str(exc)[:500]))
    (out/"stair_coordination.json").write_text(json.dumps(dict(scope="solid_stair_envelope_vs_modeled_components",units="mm",engineering_verified=False,headroom_verified=False,structural_opening_verified=False,candidate_pairs=candidates,intersection_errors=failures,issue_count=len(issues),status="review_required" if issues else "no_positive_volume_overlap_detected",issues=issues),indent=2,allow_nan=False),encoding="utf8")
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
        writer.writerow([obj.Name,format(obj.Shape.Volume/1e9,".9f"),format(obj.Shape.Area/1e6,".6f"),"route_envelope_not_material" if obj.Name in systems else ("stair_envelope_not_material" if roles.get(obj.Name)=="stair_envelope" else roles.get(obj.Name,"architecture"))])
meshes=[]
with (out/"cad_mm.tsv").open("x",encoding="utf8",newline="") as f:
    writer=csv.writer(f,delimiter="\t",lineterminator="\n")
    for obj in components:
        b=obj.Shape.BoundBox
        writer.writerow([obj.Name,b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax])
        vertices,faces=obj.Shape.tessellate(0.5)
        meshes.append({"id":obj.Name,"system":systems.get(obj.Name,"architecture" if roles.get(obj.Name) in ("architecture","stair_envelope") else "structure"),"component_role":roles.get(obj.Name,"route_envelope"),"level_id":assignments.get(obj.Name),"level_elevation_mm":levels.get(assignments.get(obj.Name)),"finish_srgb":finish_colors.get(obj.Name),"vertices_mm":[list(v) for v in vertices],"faces":[list(t) for t in faces]})
(out/"cad_meshes.json").write_text(json.dumps({"units":"mm","fixture":"explicit_schedule_unverified","meshes":meshes,"levels_mm":levels,"grid_references":grids,"section_cuts_mm":cuts,"vertical_cuts":vertical_cuts},allow_nan=False),encoding="utf8")

# Preliminary horizontal CAD sections, not approved TechDraw sheets.
# A 1000 mm offset above each explicit datum is a preview convention only.
if levels and (grids or cuts):
    import html
    import hashlib
    requested=[(level,z) for level,z in levels.items() if not cuts or level in cuts]
    if len(requested)>20:
        raise ValueError("Preview sheet limit exceeded")
    xs=[g["coordinate_mm"] for g in grids if g["axis"]=="X"]
    ys=[g["coordinate_mm"] for g in grids if g["axis"]=="Y"]
    hosts=[o for o in components if o.Name not in systems]
    xmin=min([o.Shape.BoundBox.XMin for o in hosts]+xs)
    xmax=max([o.Shape.BoundBox.XMax for o in hosts]+xs)
    ymin=min([o.Shape.BoundBox.YMin for o in hosts]+ys)
    ymax=max([o.Shape.BoundBox.YMax for o in hosts]+ys)
    scale=min(720/max(xmax-xmin,1),480/max(ymax-ymin,1))
    def sx(x): return 120+(x-xmin)*scale
    def sy(y): return 130+(ymax-y)*scale
    sheets=[]
    for index,(level,z) in enumerate(sorted(requested,key=lambda item:item[1]),1):
        cut=cuts.get(level,z+1000)
        plane=Part.makePlane(xmax-xmin+2,ymax-ymin+2,App.Vector(xmin-1,ymin-1,cut))
        svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="760" viewBox="0 0 1000 760"><rect width="100%" height="100%" fill="white"/><g font-family="sans-serif" fill="#253746">']
        svg.append(f'<text x="30" y="35" font-size="22">EcoBlend | {html.escape(level)} | Seccion horizontal preliminar</text><text x="30" y="60" font-size="14">Corte Z = {cut} mm; referencia = {z} mm. Escala de pantalla variable.</text>')
        edges=0
        for obj in hosts:
            bb=obj.Shape.BoundBox
            if not bb.ZMin<cut<bb.ZMax: continue
            section=obj.Shape.section(plane)
            for edge in section.Edges:
                pts=edge.discretize(Deflection=0.5)
                if len(pts)<2: continue
                coords=" ".join(f"{sx(p.x):.3f},{sy(p.y):.3f}" for p in pts)
                svg.append(f'<polyline points="{coords}" fill="none" stroke="#243746" stroke-width="1.5"/>')
                edges+=1
        for g in grids:
            c=g["coordinate_mm"]
            label=html.escape(g["id"])
            if g["axis"]=="X":
                x=sx(c)
                svg.append(f'<path d="M{x:.3f} 95 V630" stroke="#238879" stroke-dasharray="5 4"/><text x="{x:.3f}" y="88" text-anchor="middle" font-size="12">{label}</text>')
            else:
                y=sy(c)
                svg.append(f'<path d="M90 {y:.3f} H865" stroke="#238879" stroke-dasharray="5 4"/><text x="80" y="{y:.3f}" text-anchor="end" font-size="12">{label}</text>')
        for axis,coords in (("X",sorted(xs)),("Y",sorted(ys))):
            for lo,hi in zip(coords,coords[1:]):
                if axis=="X":
                    a,b=sx(lo),sx(hi)
                    svg.append(f'<path d="M{a:.3f} 645 H{b:.3f} M{a:.3f} 640 V650 M{b:.3f} 640 V650" stroke="#253746"/><text x="{(a+b)/2:.3f}" y="663" text-anchor="middle" font-size="11">{hi-lo} mm</text>')
                else:
                    a,b=sy(hi),sy(lo)
                    svg.append(f'<path d="M890 {a:.3f} V{b:.3f} M885 {a:.3f} H895 M885 {b:.3f} H895" stroke="#253746"/><text x="900" y="{(a+b)/2:.3f}" font-size="11">{hi-lo} mm</text>')
        svg.append('<text x="30" y="710" font-size="13">PRELIMINAR: solo aristas de corte de solidos CAD; sin MEP, proyecciones superiores ni certificacion.</text></g></svg>')
        name=f"section_preview_{index:02d}.svg"
        with (out/name).open("x",encoding="utf8") as f:f.write("".join(svg))
        sheets.append(dict(file=name,level=level,cut_z_mm=cut,cut_source="explicit" if level in cuts else "preview_default",section_edges=edges,status="section_generated" if edges else "empty_section",sha256=hashlib.sha256((out/name).read_bytes()).hexdigest()))
    (out/"section_previews.json").write_text(json.dumps(dict(scope="preliminary_horizontal_sections",engineering_verified=False,cad_revision=hashlib.sha256((out/"cad_meshes.json").read_bytes()).hexdigest(),sheets=sheets),indent=2),encoding="utf8")

# Vertical section previews use native BRep intersections, not projections.
if vertical_cuts:
    import html, hashlib
    hosts=[o for o in components if o.Name not in systems]
    bounds=[o.Shape.BoundBox for o in hosts]
    zmin=min(b.ZMin for b in bounds)
    zmax=max(b.ZMax for b in bounds)
    sheets=[]
    for index,request in enumerate(vertical_cuts,1):
        axis=request["axis"]
        cut=request["coordinate_mm"]
        # Plane is perpendicular to CAD X or Y. Explicit tangent direction
        # ensures local plane length follows horizontal, width follows Z.
        if axis=="X":
            lo,hi=min(b.YMin for b in bounds),max(b.YMax for b in bounds)
            origin=App.Vector(cut,lo-1,zmin-1)
            normal,tangent=App.Vector(1,0,0),App.Vector(0,1,0)
            horizontal=lambda p:p.y
        else:
            lo,hi=min(b.XMin for b in bounds),max(b.XMax for b in bounds)
            # X cross Z = -Y; choose normal accordingly.
            origin=App.Vector(lo-1,cut,zmin-1)
            normal,tangent=App.Vector(0,-1,0),App.Vector(1,0,0)
            horizontal=lambda p:p.x
        plane=Part.makePlane(hi-lo+2,zmax-zmin+2,origin,normal,tangent)
        scale=min(700/max(hi-lo,1),460/max(zmax-zmin,1))
        def px(v):return 110+(v-lo)*scale
        def py(v):return 110+(zmax-v)*scale
        label=html.escape(request["id"])
        svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="700" viewBox="0 0 1000 700"><rect width="100%" height="100%" fill="white"/><g font-family="sans-serif" fill="#243746">']
        svg.append(f'<text x="30" y="35" font-size="22">EcoBlend | Corte vertical {label}</text><text x="30" y="60" font-size="14">{axis} = {cut} mm. Escala de pantalla variable.</text>')
        edges=0
        for obj in hosts:
            b=obj.Shape.BoundBox
            low,high=(b.XMin,b.XMax) if axis=="X" else (b.YMin,b.YMax)
            if not low<cut<high:continue
            section=obj.Shape.section(plane)
            for edge in section.Edges:
                pts=edge.discretize(Deflection=0.5)
                if len(pts)<2:continue
                coords=" ".join(f"{px(horizontal(p)):.3f},{py(p.z):.3f}" for p in pts)
                svg.append(f'<polyline points="{coords}" fill="none" stroke="#243746" stroke-width="1.5"/>')
                edges+=1
        for level,z in sorted(levels.items(),key=lambda item:item[1]):
            if zmin<=z<=zmax:
                y=py(z)
                svg.append(f'<path d="M90 {y:.3f} H820" stroke="#238879" stroke-dasharray="5 4"/><text x="830" y="{y:.3f}" font-size="11">{html.escape(level)} | {z} mm</text>')
        a,b=py(zmax),py(zmin)
        svg.append(f'<path d="M75 {a:.3f} V{b:.3f} M70 {a:.3f} H80 M70 {b:.3f} H80" stroke="#243746"/><text x="30" y="{(a+b)/2:.3f}" font-size="11">{zmax-zmin:.1f} mm</text>')
        svg.append('<text x="30" y="650" font-size="13">PRELIMINAR: aristas de corte, sin proyecciones de fondo, MEP ni certificacion.</text></g></svg>')
        name=f"vertical_section_{index:02d}.svg"
        with (out/name).open("x",encoding="utf8") as f:f.write("".join(svg))
        sheets.append(dict(file=name,id=request["id"],axis=axis,coordinate_mm=cut,section_edges=edges,status="section_generated" if edges else "empty_section",sha256=hashlib.sha256((out/name).read_bytes()).hexdigest()))
    (out/"vertical_sections.json").write_text(json.dumps(dict(scope="preliminary_vertical_sections",engineering_verified=False,cad_revision=hashlib.sha256((out/"cad_meshes.json").read_bytes()).hexdigest(),sheets=sheets),indent=2),encoding="utf8")

# Native TechDraw orthographic projection; optional capability, never fake HLR.
# Directions are CAD axes, not surveyed compass bearings or approved front.
if levels or grids or vertical_cuts:
    import hashlib
    elevation_report=dict(scope="preliminary_orthographic_elevations",engineering_verified=False,
        cad_revision=hashlib.sha256((out/"cad_meshes.json").read_bytes()).hexdigest(),sheets=[],errors=[])
    try:
        import TechDraw
        if not callable(getattr(TechDraw,"project",None)):
            raise RuntimeError("TechDraw.project unavailable")
        model_shape=Part.makeCompound([o.Shape for o in components if o.Name not in systems])
        for name,direction in (("Yminus",(0,-1,0)),("Yplus",(0,1,0)),("Xminus",(-1,0,0)),("Xplus",(1,0,0))):
            try:
                visible, smooth, hidden, hidden_smooth=TechDraw.project(model_shape,App.Vector(*direction))
                lines=[]
                for group in (visible,smooth):
                    if group is None or group.isNull():continue
                    for edge in group.Edges:
                        pts=edge.discretize(Deflection=0.5)
                        if len(pts)>1:lines.append([(float(p.x),float(p.y)) for p in pts])
                if not lines or any(not math.isfinite(v) for line in lines for pt in line for v in pt):
                    raise ValueError("No finite visible projected edges")
                xs=[x for line in lines for x,y in line];ys=[y for line in lines for x,y in line]
                xmin,xmax,ymin,ymax=min(xs),max(xs),min(ys),max(ys)
                if min(xmax-xmin,ymax-ymin)<=0:raise ValueError("Degenerate projection")
                scale=min(780/(xmax-xmin),470/(ymax-ymin))
                svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="700" viewBox="0 0 1000 700"><rect width="100%" height="100%" fill="white"/>',
                    f'<text x="30" y="35" font-size="22">EcoBlend | Elevacion CAD {name}</text>',
                    '<text x="30" y="60" font-size="14">TechDraw: aristas visibles. Orientacion de eje CAD; escala variable.</text>']
                for line in lines:
                    coords=" ".join(f"{100+(x-xmin)*scale:.3f},{100+(ymax-y)*scale:.3f}" for x,y in line)
                    svg.append(f'<polyline points="{coords}" fill="none" stroke="#243746" stroke-width="1.2"/>')
                svg.append('<text x="30" y="650" font-size="13">PRELIMINAR: orientacion y proyeccion requieren comprobacion local; sin MEP ni certificacion.</text></svg>')
                filename=f"elevation_{name}.svg"
                with (out/filename).open("x",encoding="utf8") as f:f.write("".join(svg))
                elevation_report["sheets"].append(dict(file=filename,direction=list(direction),visible_edges=len(lines),sha256=hashlib.sha256((out/filename).read_bytes()).hexdigest()))
            except Exception as exc:
                elevation_report["errors"].append(dict(view=name,message=str(exc)[:500]))
    except Exception as exc:
        elevation_report["errors"].append(dict(view="all",message=str(exc)[:500]))
    elevation_report["status"]="generated_unverified" if len(elevation_report["sheets"])==4 and not elevation_report["errors"] else "incomplete"
    (out/"elevation_previews.json").write_text(json.dumps(elevation_report,indent=2,allow_nan=False),encoding="utf8")
