"""Fixed Blender entry point. Local snapshots only, no evaluated job code."""
import bpy as b
import sys
import json
import re
import math
import runpy
from pathlib import Path
from mathutils import Vector,Matrix

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from integral_rules_linux import layer, partitions, circulation, correction_loop
from integral_queue_linux import RENDER_PROFILES, RENDER_CAMERAS, RENDER_LIGHTING
from studio_mesh_audit import audit
from coord48 import brief, networks, segments, conflicts, build

scene=b.context.scene
out=Path(sys.argv[sys.argv.index('--')+1]).resolve()
spec=json.loads((out/'request.json').read_text())
action=spec['action']
full=action in ('integral','repair','services')
material=action in ('integral','materials')
render=action in ('integral','render')
metadata={'units':'m','conceptual':True,'components':[],'cameras':{},'networks':{}}
scene.render.threads_mode='FIXED'
scene.render.threads=2
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.use_denoising=bool(getattr(__import__('_cycles'),'with_openimagedenoise',False))


def save(name,value):
    (out/name).write_text(json.dumps(value,ensure_ascii=False,allow_nan=False),encoding='utf-8')


def apply_lighting(preset):
    # Artistic local-axis lighting, not a geographic solar simulation.
    if preset not in RENDER_LIGHTING:
        raise ValueError('Unsupported lighting profile')
    if preset=='original':
        return
    settings={
        'day':((.65,.78,1),.40,2.5,(1,.94,.84),(.6,-.8,1.4),.35),
        'sunset':((.38,.48,.75),.22,1.8,(1,.58,.28),(.9,-1,.25),.65),
        'night':((.14,.22,.48),.10,.08,(.45,.58,1),(.6,-.8,1),1.0),
        'interior':((.65,.75,1),.18,.35,(1,.88,.72),(.6,-.8,1.4),1.0),
    }
    sky,strength,energy,color,direction,lamp_scale=settings[preset]
    world=b.data.worlds.new('EcoBlend '+preset)
    world.use_nodes=True
    bg=world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(*sky,1)
    bg.inputs['Strength'].default_value=strength
    scene.world=world
    atmosphere='constant'
    if preset in ('day','sunset','interior'):
        # Nishita is supported by the Blender 4.x Cycles CPU target.
        # Disable the procedural solar disk: the existing Sun supplies direct light.
        sky_node=world.node_tree.nodes.new('ShaderNodeTexSky')
        sky_node.sky_type='NISHITA'
        sky_node.sun_disc=False
        v=Vector(direction).normalized()
        sky_node.sun_elevation=math.asin(v.z)
        sky_node.sun_rotation=math.atan2(v.y,v.x)
        sky_node.altitude=0.2
        sky_node.air_density=1.0
        sky_node.dust_density=1.8 if preset=='sunset' else 1.0
        sky_node.ozone_density=1.0
        world.node_tree.links.new(sky_node.outputs['Color'],bg.inputs['Color'])
        bg.inputs['Strength'].default_value={'day':.25,'sunset':.20,'interior':.12}[preset]
        atmosphere='nishita'
    scene.view_settings.view_transform='AgX'
    scene.view_settings.exposure={'day':-.5,'sunset':0.0,'night':0.0,'interior':.5}[preset]
    scene.view_settings.gamma=1.0
    for obj in list(scene.objects):
        if obj.type!='LIGHT':
            continue
        if obj.get('ecoblend_preset_sun'):
            b.data.objects.remove(obj,do_unlink=True)
            continue
        obj.data=obj.data.copy()
        base=float(obj.get('ecoblend_original_energy',obj.data.energy))
        obj['ecoblend_original_energy']=base
        obj.data.energy=0 if obj.data.type=='SUN' else base*lamp_scale
    lamp=b.data.lights.new('EcoBlend preset sun','SUN')
    lamp.energy=energy
    lamp.color=color
    lamp.angle=math.radians(2 if preset=='sunset' else 1)
    sun=b.data.objects.new('EcoBlend preset sun',lamp)
    scene.collection.objects.link(sun)
    sun['ecoblend_preset_sun']=True
    sun.rotation_euler=(-Vector(direction)).to_track_quat('-Z','Y').to_euler()
    return {'atmosphere':atmosphere,'view_transform':scene.view_settings.view_transform,'exposure_ev':scene.view_settings.exposure,'sun_elevation_deg':round(math.degrees(math.asin(Vector(direction).normalized().z)),2),'geographic':False}

def bounds():
    b.context.view_layer.update()
    data={}
    for o in scene.objects:
        if o.type=='MESH':
            pts=[o.matrix_world@Vector(p) for p in o.bound_box]
            data[o.name]=[[round(func(p[k] for p in pts),5) for k in range(3)] for func in (min,max)]
    return data


def palette(name,rgb):
    m=b.data.materials.new(name)
    m.use_nodes=True
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*rgb,1)
    return m


def block(name,lo,size,m):
    b.ops.mesh.primitive_cube_add(size=1,location=Vector(lo)+Vector(size)/2)
    o=b.context.object
    o.name=name
    o.data.transform(Matrix.Diagonal((*size,1)))
    o.data.materials.append(m)
    return o


def refit():
    # Keep the desk centred, move supports with the shorter top, preserve chair assembly.
    for o in list(scene.objects):
        key=o.name.split('.')[0]
        if key=='Escritorio':
            o.dimensions.x=1.80
            o.location.x=2.97
        elif key=='Soporte':
            o.location.x=2.16 if o.location.x<1 else 3.78
        elif key in ('Pantalla','Pie pantalla','Teclado'):
            o.location.x+=1.17
        elif key in ('Silla','Respaldo','Pata') and o.location.y>4 and o.location.x<3:
            o.location.x+=1.05
            o.location.y+=.16
        elif (key=='Maceta' or key=='Hoja') and o.location.y>5 and o.location.x<3:
            o.location.x+=.82
        elif key in ('Biblioteca','Libro'):
            o.matrix_world=Matrix.Translation((3.84,3.125,0)) @ Matrix.Rotation(math.pi/2,4,'Z') @ Matrix.Translation((-.215,-3.26,0)) @ o.matrix_world
        elif key in ('Cuadro','Lámina') and o.location.y>5 and o.location.x<3:
            o.location.x=2.34+.62*round((o.location.x-1.05)/.75)


def house():
    if scene.get('ecoblend_assembled'):
        raise ValueError('Use original for Casa 48 assembly')
    base=bounds()
    if any(k not in base for k in ['Escritorio','F01_1','F04_15','P01','I03-P','Biblioteca']) or base['P01'][1][:2]!=[8,6]:
        raise ValueError('Expected original furnished Casa 48')
    detail=brief('8x6 con baño')
    metadata['rooms']=detail['rooms']
    ivory=palette('Cerámica',(.77,.78,.75))
    wood=palette('Carpintería',(.27,.125,.064))
    for item in build(detail)[0]:
        if item['id'].startswith('M03_'):
            block(item['id'],item['xyz'],item['size'],ivory)
    def inspect():
        return [k for k in partitions(bounds()) if k!='I03-P' and layer(k) not in ('services','landscape')]
    metadata['correction']=correction_loop(inspect,refit)
    b.data.objects.remove(scene.objects['I03-P'],do_unlink=True)
    block('I03-P',(1.95,3.12,0),(2.05,2.68,.005),b.data.materials.get('Pavimento') or ivory)
    block('I04-P',(.20,3.12,0),(1.63,2.68,.005),ivory)
    sys.argv=['blender','--',str(out),'640','8','assembly']
    runpy.run_path(str(HERE/'casa48_garden.py'))
    # Open sliding leaves are parked against their walls. Close in the editable model.
    for key,x,y,span in [('baño',1.77,4.29,.82),('estudio',3.94,4.90,.89),('dormitorio',3.94,2.10,.89)]:
        door=block('Hoja puerta '+key,(x,y,.012),(.04,span,2.05),wood)
        door['travel_m']=span
        door['state']='open'
    block('Ducha',(.24,4.96,.005),(1.42,.79,.035),ivory)
    chrome=palette('Acero',(.25,.27,.3))
    nickel=chrome.node_tree.nodes.get('Principled BSDF')
    nickel.inputs['Metallic'].default_value=.83
    nickel.inputs['Roughness'].default_value=.24
    def cylinder(key,pt,r,h,mat):
        b.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=h,location=pt)
        obj=b.context.object
        obj.name=key
        obj.data.materials.append(mat)
        return obj
    block('Cisterna',(.22,4.09,.01),(.16,.41,.76),ivory)
    cylinder('Pie sanitario',(.51,4.30,.16),.14,.30,ivory)
    cup=cylinder('Taza',(.55,4.30,.33),.20,.16,ivory)
    cup.scale.x=1.22
    b.ops.mesh.primitive_torus_add(major_segments=32,minor_segments=8,major_radius=.173,minor_radius=.023,location=(.55,4.30,.426))
    seat=b.context.object
    seat.name='Asiento baño'
    seat.scale.x=1.22
    seat.data.materials.append(ivory)
    block('Mueble de baño',(.25,3.21,.23),(.56,.41,.54),wood)
    block('Lavamanos',(.24,3.20,.77),(.58,.43,.08),ivory)
    cylinder('Grifo',(.53,3.245,.94),.018,.20,chrome)
    block('Caño',(.512,3.24,1.025),(.036,.155,.028),chrome)
    block('Espejo',(.24,3.127,1.11),(.64,.025,.83),chrome)
    cylinder('Columna ducha',(.38,5.73,1.45),.019,1.47,chrome)
    block('Brazo ducha',(.36,5.39,2.15),(.04,.34,.035),chrome)
    cylinder('Rociador',(.38,5.4,2.115),.126,.047,chrome)
    cylinder('Desagüe',(.42,5.46,.042),.065,.005,chrome)
    block('Revestimiento ducha',(.21,5.768,.04),(1.59,.03,2.48),palette('Verde agua',(.115,.28,.26)))
    # Additional tall side window, split wall instead of overlaying an opaque panel.
    wall=scene.objects['F04_15']
    finish=wall.data.materials[0]
    b.data.objects.remove(wall,do_unlink=True)
    for i,(y,length,z,h) in enumerate([(.2,.48,0,2.8),(.68,3.76,0,.76),(.68,3.76,2.42,.38),(4.44,1.36,0,2.8)]):
        block('F04_'+str(i),(7.8,y,z),(.2,length,h),finish)
    block('Ventana sala',(7.89,.68,.76),(.014,3.76,1.66),b.data.materials['Vidrio'])
    for x,y,power in [(1,4.55,48),(3.05,4.7,56),(5.95,1.15,34)]:
        b.ops.object.light_add(type='AREA',location=(x,y,2.62))
        lamp=b.context.object.data
        lamp.energy=power
        lamp.size=.8
        lamp.color=(1,.86,.68)
    if action in ('integral','services'):
        routes=networks(detail)
        metadata['networks']=routes
        metadata['axis_crossings']=conflicts(routes)
        mats={k:palette('Coordinación '+k,c) for k,c in {'E':(.95,.28,.035),'A':(.025,.35,.95),'S':(.50,.05,.60)}.items()}
        for index,(key,a,z) in enumerate(segments(routes)):
            v=Vector(z)-Vector(a)
            b.ops.mesh.primitive_cylinder_add(vertices=12,radius=.014 if key[0]=='E' else .026,depth=v.length,location=(Vector(a)+Vector(z))/2)
            o=b.context.object
            o.rotation_euler=v.to_track_quat('Z','Y').to_euler()
            o.name='RED_'+key+'_'+str(index)
            o.data.materials.append(mats[key[0]])
    rows=bounds()
    metadata['partition_service_crossings']=[k for k in partitions(rows) if layer(k)=='services']
    metadata['checks']={'bath_clear_m':[1.63,2.68],'bath_door_m':.82,'entrance_step_m':.49,
                        'accessibility':'unverified, stepped access, clearances require review',
                        'privacy':'opaque sliding door open for tour, access via study',
                        'routes':{str(r):circulation(rows,r) for r in (.22,.36)}}
    if not all(metadata['checks']['routes']['0.22'].values()):
        save('blocked.json',metadata)
        raise ValueError('Circulation failed')
    if inspect():
        raise ValueError('Partition overlap after assembly')
    scene['ecoblend_assembled']=True
    views={'fachada':((-2.65,-13.5,1.48),(3.77,.28,1.27),39),
           'jardin':((10.4,-10,1.55),(4,1,1.2),30),
           'sala':((4.73,1.06,1.56),(7,3.15,1.08),22),
           'cocina':((4.86,2.17,1.58),(6.35,5.45,1.27),22),
           'dormitorio':((3.40,2.66,1.58),(1.4,.62,.77),20),
           'estudio':((2.14,3.67,1.58),(3.12,5.44,1.11),19),
           'bano':((1.55,3.49,1.58),(.52,4.94,1.03),17)}
    for name,(pos,target,lens) in views.items():
        b.ops.object.camera_add(location=pos)
        c=b.context.object
        c.name='Vista_'+name
        c.data.lens=lens
        c.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat('-Z','Y').to_euler()
        metadata['cameras'][name]=dict(position=pos,target=target,lens=lens)
    scene.camera=scene.objects['Vista_fachada']


if full:
    house()
elif scene.get('ecoblend_assembled') and scene.get('revision_design'):
    metadata.update(json.loads(scene['revision_design']))

if material:
    from integral_material_linux import bake
    metadata['tile_m']=bake(out/'reference.glb')
if action=='recolor':
    o=scene.objects.get(spec['piece'])
    if not o or o.type!='MESH' or not o.data.materials:
        raise ValueError('Unknown material target')
    o.data=o.data.copy()
    color=bytes.fromhex(spec['color'])
    o.data.materials[0]=palette('Acabado '+o.name,tuple((i/255)**2.2 for i in color))
scene['ecoblend_revision']=spec['output']
for obj in list(scene.objects):
    if obj.type=='FONT' and full:
        b.context.view_layer.objects.active=obj
        obj.select_set(True)
        b.ops.object.convert(target='MESH')
    if obj.type=='MESH':
        obj['component_id']=obj.name
        obj['layer']=layer(obj.name)
        obj['revision_id']=spec['output']
report=audit()
save('audit.json',report)
if action in ('audit','inspect'):
    save('inspection.json',{'interference':partitions(bounds()),'missing_images':report['missing_images'],
                            'nonmanifold':[r['name'] for r in report['meshes'] if r['nonmanifold_edges']]})
else:
    if report['missing_images'] or not report['meshes']:
        raise ValueError('Incomplete scene')
    for row in report['meshes']:
        bounds3=row['evaluated']['world_bounds']
        if bounds3:
            metadata['components'].append(dict(id=row['name'],layer=layer(row['name']),**bounds3))
    if action in ('integral','bim','ifc'):
        data={}
        graph=b.context.evaluated_depsgraph_get()
        for row in metadata['components']:
            if row['layer']=='landscape':
                continue
            obj=scene.objects[row['id']].evaluated_get(graph)
            mesh=obj.to_mesh()
            try:
                mesh.calc_loop_triangles()
                if mesh.loop_triangles:
                    data[row['id']]=[[[round(c,6) for c in obj.matrix_world @ v.co] for v in mesh.vertices],
                                     [[i+1 for i in face.vertices] for face in mesh.loop_triangles]]
            finally:
                obj.to_mesh_clear()
        save('triangles.json',data)
    metadata['revision_id']=spec['output']
    metadata['source']=spec['project']
    metadata['source_revision']=spec['revision']
    if render:
        quality=spec.get('quality','preview')
        camera=spec.get('camera','active')
        if quality not in RENDER_PROFILES or camera not in RENDER_CAMERAS:
            raise ValueError('Unsupported render profile')
        if not full and camera!='active':
            chosen=scene.objects.get('Vista_'+camera)
            if not chosen or chosen.type!='CAMERA': raise ValueError('Camera missing in selected revision')
            scene.camera=chosen
        if not scene.camera: raise ValueError('No active camera')
        lighting=spec.get('lighting','original')
        lighting_details=apply_lighting(lighting)
        metadata['render_profile']={'lighting':lighting,'quality':quality,'camera':camera,'active_camera':scene.camera.name,'width':RENDER_PROFILES[quality][0],'height':RENDER_PROFILES[quality][1],'samples':RENDER_PROFILES[quality][2],'threads':2,'engine':'CYCLES CPU','denoising':scene.cycles.use_denoising}
        if lighting_details is not None:
            metadata['render_profile']['lighting_details']=lighting_details
    save('scene.json',metadata)
    scene['revision_design']=json.dumps({k:v for k,v in metadata.items() if k not in ('components','revision_id','source','source_revision')})
    for obj in scene.objects:
        if obj.name.startswith('RED_'):
            obj.hide_render=True
    width,height,samples,bounces=RENDER_PROFILES[spec.get('quality','preview') if render else 'preview']
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    scene.render.resolution_percentage=100
    scene.cycles.samples=samples
    scene.cycles.max_bounces=bounces
    scene.render.image_settings.file_format='PNG'
    scene.render.filepath='//render.png'
    b.ops.wm.save_as_mainfile(filepath=str(out/'demo.blend'),compress=True)
    for obj in scene.objects:
        if obj.name.startswith('RED_'):
            obj.hide_render=False
    # The GLB exporter cannot translate Noise + ColorRamp. Preserve the material's
    # linear base tint for those channels, then restore the original Cycles graph.
    reconnect=[]
    for mat in b.data.materials:
        if not mat.use_nodes:
            continue
        node=mat.node_tree.nodes.get('Principled BSDF')
        if not node:
            continue
        for name in ('Base Color','Normal'):
            socket=node.inputs[name]
            for link in list(socket.links):
                if link.from_node.type in ('VALTORGB','BUMP'):
                    reconnect.append((mat.node_tree,link.from_socket,socket))
                    mat.node_tree.links.remove(link)
    try:
        b.ops.export_scene.gltf(filepath=str(out/'demo.glb'),export_format='GLB',export_extras=True,
                                export_tangents=True,export_apply=True)
    finally:
        for tree,source,target in reconnect:
            tree.links.new(source,target)
    if render:
        for obj in scene.objects:
            if obj.name.startswith('RED_'):
                obj.hide_render=True
        cameras=list(metadata['cameras']) if full else [None]
        for view in cameras:
            if view:
                scene.camera=scene.objects['Vista_'+view]
            scene.render.filepath=str(out/((view or 'render')+'.png'))
            b.ops.render.render(write_still=True)
