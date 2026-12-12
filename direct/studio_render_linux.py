"""EcoBlend Linux. Demo 8x6 amueblada o render de un proyecto local de confianza."""
import argparse, os, json, pathlib, subprocess, sys, tempfile, re, shutil, struct
from pathlib import Path

HERE=Path(__file__).resolve().parent

def run():
    from house_access_linux import alternative, ROOT
    from agent_v04 import locate
    parser=argparse.ArgumentParser(description=__doc__)
    choice=parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--demo",action="store_true")
    choice.add_argument("--project")
    parser.add_argument("--quality",choices=["preview","medium","final"],default="preview")
    parser.add_argument("--review",action="store_true")
    parser.add_argument("--validate-glb",action="store_true",help="Validación opcional Khronos local; requiere dependencia fijada")
    args=parser.parse_args()
    env=dict(os.environ,ECOBLEND_THREADS="2")
    blender=locate("blender")
    if not blender: raise SystemExit("Falta Blender")
    if args.demo:
        with tempfile.TemporaryDirectory() as tmp:
            spec=Path(tmp)/"spec.json"
            spec.write_text(json.dumps(alternative()))
            r=subprocess.run([sys.executable,str(HERE/"architecture_plus_v092.py"),"--engine","blender","--spec",str(spec)],env=env,capture_output=True,text=True)
            if r.returncode: raise SystemExit("Falló la vivienda base. Consulte blender.log")
            src=Path(json.loads(r.stdout.strip().splitlines()[-1])["folder"])
    else:
        if not re.fullmatch("job-[a-zA-Z0-9_-]+",args.project): parser.error("ID inválido")
        src=ROOT/args.project
    if src.resolve().parent!=ROOT.resolve() or src.is_symlink(): parser.error("Ruta inválida")
    blend=src/"demo.blend"
    if blend.is_symlink() or not blend.is_file(): parser.error("Se necesita demo.blend local")
    out=Path(tempfile.mkdtemp(prefix="job-studio-",dir=ROOT)).resolve()
    print("Proyecto",out,flush=True)
    for name in ("surface_inventory.json","surface_map.svg","interior_plan.svg","reality_report.json"):
        p=src/name
        if p.is_file() and not p.is_symlink(): shutil.copyfile(p,out/name)
    with (out/"studio.log").open("w") as log:
        rc=subprocess.call([blender,"--background","--factory-startup","--disable-autoexec","--threads","2","--python-exit-code","1","--python",str(Path(__file__).resolve()),"--",str(blend.resolve()),str(out),args.quality,"demo" if args.demo else "existing"],stdout=log,stderr=subprocess.STDOUT,env=env)
    if rc: raise SystemExit("Revisar "+str(out/"studio.log"))
    data=json.loads((out/"audit.json").read_text())
    glb=out/"demo.glb"
    with glb.open("rb") as f:
        magic,v,total,n,kind=struct.unpack("<4sIII4s",f.read(20))
        if magic!=b"glTF" or v!=2 or total!=glb.stat().st_size or kind!=b"JSON": raise SystemExit("GLB inválido")
        doc=json.loads(f.read(n))
    data.update(parent=src.name,bytes=total,glb_meshes=len(doc.get("meshes",[])),embedded_images=len(doc.get("images",[])))
    if not data["glb_meshes"] or any("bufferView" not in i for i in doc.get("images",[])): raise SystemExit("Verificar geometría o imágenes externas")
    (out/"studio.json").write_text(json.dumps(data,indent=2))
    if args.validate_glb:
        node=shutil.which("node")
        if not node: raise SystemExit("Validación GLB pendiente: falta Node en PATH; modelo conservado")
        rc=subprocess.call([node,str(HERE/"studio_glb_validate.mjs"),str(glb),str(out/"gltf-validation.json")],env=env,timeout=120)
        if rc: raise SystemExit("Validación GLB no aprobada; modelo conservado en "+str(out))
    print("Mallas",data["glb_meshes"],"Triángulos base",data["triangles"],"Imágenes ausentes",len(data["missing_images"]))
    print("Render",out/"render.png")
    if args.demo: print("Recorrido",out/"recorrido.html")
    print("Visor con EcoBlend activo http://127.0.0.1:8788/?job="+out.name,flush=True)
    if args.review:
        env["ECOBLEND_REVIEW_JOB"]=out.name
        return subprocess.call([sys.executable,str(HERE/"review_linux.py")],env=env)
    return 0

def render():
    import bpy, math
    from mathutils import Vector
    sys.path.insert(0,str(HERE))
    from studio_mesh_audit import audit
    source,folder,quality,mode=sys.argv[sys.argv.index("--")+1:]
    out=Path(folder)
    bpy.ops.wm.open_mainfile(filepath=source,use_scripts=False)
    scene=bpy.context.scene
    def material(name,c,rough=.6):
        m=bpy.data.materials.new(name)
        m.use_nodes=True
        m.diffuse_color=(*c,1)
        p=m.node_tree.nodes.get("Principled BSDF")
        p.inputs["Base Color"].default_value=(*c,1)
        p.inputs["Roughness"].default_value=rough
        return m
    def box(name,xyz,size,mat,edge=.012):
        bpy.ops.mesh.primitive_cube_add(size=1,location=xyz)
        o=bpy.context.object
        o.name=name
        o.dimensions=size
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        o.data.materials.append(mat)
        if edge:
            b=o.modifiers.new("Bordes","BEVEL")
            b.segments=3
            b.width=min(edge,min(size)*.42)
        return o
    def cyl(name,x,y,z,r,h,mat):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=h,location=(x,y,z))
        o=bpy.context.object
        o.name=name
        o.data.materials.append(mat)
        b=o.modifiers.new("Bordes","BEVEL")
        b.width=min(.009,h*.25,r*.25)
        b.segments=2
    if mode=="demo":
        oak=material("Roble",(.49,.25,.105))
        dark=material("Grafito",(.033,.057,.06))
        white=material("Lino",(.89,.82,.68))
        sage=material("Salvia",(.075,.25,.205))
        clay=material("Arcilla",(.67,.19,.085))
        rug=material("Alfombra",(.56,.42,.27))
        floor=material("Pavimento",(.68,.55,.4))
        for o in list(scene.objects):
            if o.name.endswith("-P"): o.data.materials[0]=floor
        for x in (.32,1.56,2.80):
            box("Cabecero",(x+.65,.25,.62), (1.23,.09,1.22),oak)
        box("Base cama",(1.57,1.34,.21),(1.85,2.08,.4),oak)
        box("Colchón",(1.57,1.34,.50),(1.8,2.04,.23),white,.075)
        box("Edredón",(1.57,1.62,.65),(1.87,1.52,.13),sage,.06)
        box("Manta",(1.57,2.09,.73),(1.89,.37,.05),clay)
        for x in (1.12,2.02): box("Almohada",(x,.62,.70),(.76,.42,.18),white,.08)
        box("Mesita",(2.84,.56,.26),(.48,.52,.51),oak)
        cyl("Lámpara",2.84,.56,.71,.13,.34,white)
        box("Escritorio",(1.8,5.34,.76),(2.55,.72,.07),oak)
        for x in (.62,2.98): box("Soporte",(x,5.34,.38),(.07,.63,.76),dark)
        box("Pantalla",(1.8,5.53,1.12),(.91,.07,.51),dark)
        box("Pie pantalla",(1.8,5.53,.86),(.1,.07,.13),dark)
        box("Silla",(1.8,4.62,.47),(.55,.51,.11),sage,.04)
        box("Respaldo",(1.8,4.38,.76),(.55,.09,.58),sage,.04)
        for x in (1.59,2.01):
            for y in (4.46,4.78): cyl("Pata",x,y,.22,.021,.44,dark)
        box("Biblioteca",(.41,3.95,.80),(.39,1.38,1.58),oak)
        for i in range(6):
            box("Cajón",(4.49+i*.58,5.47,.46),(.57,.62,.9),sage)
            box("Tirador",(4.49+i*.58,5.15,.78),(.24,.03,.025),dark)
        box("Encimera",(5.94,5.46,.935),(3.55,.68,.06),white)
        box("Placa",(6.89,5.45,.972),(.69,.49,.017),dark)
        for x in (6.73,7.05):
            for y in (5.34,5.56): cyl("Zona",x,y,.984,.092,.006,rug)
        box("Alfombra",(6.23,2.65,.021),(2.4,2.5,.026),rug)
        box("Sofá",(7.23,2.6,.23),(.94,2.42,.43),sage,.075)
        box("Respaldo",(7.59,2.6,.66),(.23,2.42,.65),sage,.09)
        for y in (1.48,3.72):box("Brazo",(7.2,y,.5),(.94,.22,.56),sage,.07)
        for y in (1.94,2.6,3.26):
            box("Asiento",(7.11,y,.51),(.73,.63,.18),sage,.07)
            box("Cojín",(7.36,y,.79),(.2,.48,.44),clay if y==2.6 else white,.08)
        cyl("Mesa",5.99,2.61,.43,.47,.075,oak)
        cyl("Pedestal",5.99,2.61,.21,.22,.42,dark)
        cyl("Jarrón",5.99,2.61,.56,.09,.21,clay)
        for x in (5.39,6.41):box("Marco entrada",(x,.10,1.06),(.07,.25,2.12),dark)
        box("Dintel entrada",(5.9,.10,2.11),(1.09,.25,.07),dark)
        for y in (.91,1.6,2.29):box("Marco ventana",(.10,y,1.55),(.12,.045,1.10),dark)
        for z in (1.02,2.08):box("Marco ventana",(.10,1.60,z),(.12,1.4,.04),dark)
        for i in range(9):
            box("Libro",(.41,3.43+i*.105,1.66),(.28,.09,.14),[sage,white,clay][i%3])
        box("Teclado",(1.8,5.17,.81),(.62,.19,.03),dark)
        for i in range(4):
            box("Puerta mueble",(4.31,2.80+i*.22,.48),(.31,.21,.93),oak)
        for x,y,z,r in [(3.48,2.45,0,.18),(7.31,4.76,0,.19),(2.76,5.36,.80,.093)]:
            cyl("Maceta",x,y,z+r,r,2*r,clay)
            for j in range(10):
                a=j*2.4
                bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,location=(x+math.cos(a)*r*.63,y+math.sin(a)*r*.63,z+r*(2.8+j%3*.36)))
                leaf=bpy.context.object
                leaf.name="Hoja"
                leaf.scale=(r*.37,r*.14,r*1.32)
                leaf.rotation_euler=(0,.45+.17*(j%3),a)
                leaf.data.materials.append(sage)
        for i in range(3):
            box("Cuadro",(1.05+i*.75,5.783,1.98),(.54,.031,.7),oak)
            box("Lámina",(1.05+i*.75,5.762,1.98),(.48,.012,.64),[clay,sage,white][i])
        for i in range(3):
            box("Frente alto",(4.85+i*1.06,5.6,2.15),(1.04,.39,.68),oak)
        box("Salpicadero",(5.94,5.79,1.36),(3.55,.018,.82),sage)
    bpy.context.view_layer.update()
    meshes=[o for o in scene.objects if o.type=="MESH"]
    pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
    lo,hi=[Vector([func(p[i] for p in pts) for i in range(3)]) for func in (min,max)]
    center=(lo+hi)/2
    span=max((hi-lo).length,.01)
    scene.world=bpy.data.worlds.new("Luz ambiente")
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value=(.69,.80,1,1)
    bg.inputs[1].default_value= .4
    def aim(o):o.rotation_euler=(center-o.location).to_track_quat("-Z","Y").to_euler()
    for direction,power,tint in [((-.45,-.38,.9),53,(1,.85,.65)),((.5,.3,.7),22,(.69,.85,1))]:
        bpy.ops.object.light_add(type="AREA",location=center+Vector(direction)*span)
        o=bpy.context.object
        o.data.energy=power*span**2
        o.data.size=span*.6
        o.data.color=tint
        aim(o)
    bpy.ops.object.camera_add(location=center+Vector((.60,-1,1.68))*span)
    cam=scene.camera=bpy.context.object
    aim(cam)
    cam.data.type="ORTHO"
    cam.data.clip_start=span*.001
    cam.data.clip_end=span*10
    bpy.context.view_layer.update()
    cp=[cam.matrix_world.inverted()@p for p in pts]
    cam.data.ortho_scale=2.16*max(max(abs(p.x),abs(p.y)*1.25) for p in cp)
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples={"preview":16,"medium":40,"final":96}[quality]
    scene.cycles.max_bounces=5
    scene.cycles.use_denoising=False
    scene.render.resolution_x={"preview":900,"medium":1400,"final":2400}[quality]
    scene.render.resolution_y=scene.render.resolution_x*4//5
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.filepath=str(out/"render.png")
    scene.view_settings.view_transform="AgX"
    scene.view_settings.exposure=-1.05
    scene.render.use_compositing=False
    scene.render.use_sequencer=False
    bpy.ops.object.select_all(action="DESELECT")
    (out/"audit.json").write_text(json.dumps(audit(),indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"demo.blend"))
    bpy.ops.export_scene.gltf(filepath=str(out/"demo.glb"),export_format="GLB",export_extras=True,export_apply=True)
    if mode=="demo":
        from studio_walk_export import export
        export(out)
    roof=scene.objects.get("C01")
    if roof and (out/"surface_inventory.json").is_file():roof.hide_render=True
    if mode=="demo":
        for o in meshes:
            if o.name.startswith(("F01_","F04_","Marco entrada","Cabecero")):
                bottom=o.location.z-o.dimensions.z/2
                if bottom>=.42: o.hide_render=True
                else:
                    height=min(.42-bottom,o.dimensions.z)
                    o.dimensions.z=height
                    o.location.z=bottom+height/2
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    if "bpy" in sys.modules:render()
    else:sys.exit(run())
